"""楽天の売れ筋を毎晩取って notes/ranking.md に書く（夜の回が商品を選ぶ前に読む）。

10/26 オーナー「レビュー高いけど人気ないとか考えないと1円も生まれない」。
ランキングAPIが使えないときは、同じジャンルをレビュー件数の多い順で取る（代わり）。
"""
import json
import os
import sys
import time
import urllib.parse

sys.path.insert(0, os.path.dirname(__file__))
import lib  # noqa: E402

# 主婦さんが買う物のジャンル（楽天のジャンル番号）
GENRES = [
    ("総合", ""),
    ("日用品雑貨", "215783"),
    ("食品", "100227"),
    ("水・ソフトドリンク", "100316"),
    ("キッチン用品", "558944"),
    ("インテリア・寝具・収納", "100804"),
    ("家電", "562637"),
    ("美容・コスメ", "100939"),
    ("ダイエット・健康", "100938"),
    ("キッズ・ベビー", "100533"),
    ("ペット", "101213"),
    # 12/3 月：ROOM の台本が23件（新しい0件）。ランキング1,884件のうち938件はもう載せ済み・残りは条件外で、出せる物が22件しかなかった
    # → ジャンルを足し、ページを10（300位）まで取る（owner「何とかしてね」12/2 22:08）
    ("スイーツ・お菓子", "551167"),
    ("花・ガーデン・DIY", "100005"),
    ("スポーツ・アウトドア", "101070"),
    ("バッグ・小物", "216131"),
]
RANKING_URLS = [
    "https://openapi.rakuten.co.jp/ichibaranking/api/IchibaItem/Ranking/20220601",
    "https://openapi.rakuten.co.jp/ichibams/api/IchibaItem/Ranking/20220601",
]
TOP = 30


def call(url, params):
    env = lib.rakuten_env()
    base = {"format": "json", "formatVersion": 2, "applicationId": env["RAKUTEN_APP_ID"],
            "accessKey": env["RAKUTEN_ACCESS_KEY"], "affiliateId": env["RAKUTEN_AFFILIATE_ID"]}
    base.update({k: v for k, v in params.items() if v != ""})
    origin = os.environ.get("RAKUTEN_ORIGIN") or "https://github.com"
    r = lib.http("GET", url + "?" + urllib.parse.urlencode(base),
                 headers={"Origin": origin, "Referer": origin + "/"})
    if not r or r[0] != 200:
        return None, f"{r[0] if r else 0}: {(r[1] if r else '')[:120]}"
    try:  # 12/10 楽天が200で空の返事を返すと止まっていた→その回はとばす
        items = json.loads(r[1]).get("Items") or []
    except ValueError:
        return None, f"200 だが JSON でない: {r[1][:80]!r}"
    return [it.get("Item", it) for it in items], ""


def fetch(genre):
    errs = []
    for u in RANKING_URLS:
        items, err = call(u, {"genreId": genre})
        if items:
            return items, "ランキング", ""
        errs.append(err)
    # 代わり：レビュー件数の多い順（ジャンルが要る）
    items, err = call(lib.RAKUTEN_ITEM_URL, {"genreId": genre or "0", "sort": "-reviewCount", "hits": TOP,
                                              "availability": 1})
    if items:
        return items, "レビュー件数順（ランキングAPIが使えなかった）", " / ".join(errs)
    return [], "", " / ".join(errs + [err])


def plain(it):
    """アフィリエイトの形（hb.afl…?pc=商品ページ）から、楽天の商品ページURLだけを取り出す。"""
    u = it.get("itemUrl") or ""
    q = urllib.parse.parse_qs(urllib.parse.urlparse(u).query)
    if q.get("pc"):
        u = q["pc"][0]
    u = u.split("?")[0]
    return u if u.endswith("/") else u + "/"


def mark(it):
    rc, ra, p = int(it.get("reviewCount") or 0), float(it.get("reviewAverage") or 0), int(it.get("itemPrice") or 0)
    ok = rc >= 1000 and ra >= 4.0
    if ok and 1000 <= p <= 5000:
        return "◎"
    return "○" if ok else "×"


def main():
    now = lib.now_jst()
    out = ["# 楽天の売れ筋（毎晩 scripts/ranking.py が作る）", "",
           f"取った時刻：{now:%Y-%m-%d %H:%M}（日本時間）",
           "夜の回はPR・HP・ROOMの商品をまずここの◎（レビュー1,000件以上・★4.0以上・1,000〜5,000円）から選ぶ。"
           "○は条件を満たすが値段帯の外。×は使わない。順位が高い＝いま人が買っている。", ""]
    seen = set()
    rows = []  # 11/16 ROOM の台本が毎日新しい商品を取れるように、同じ物を data/room-rank.json にも書く（scripts/room_auto.py が読む）
    for name, gid in GENRES:
        items, src, err = fetch(gid)
        out.append(f"## {name}（{src or '取れなかった'}）")
        if err and not items:
            out.append(f"取れなかった理由：{err}")
        out.append("")
        if items:
            out.append("順位｜印｜商品名｜税込｜レビュー｜★｜URL")
        items = sorted(items, key=lambda it: int(it.get("rank") or 999))
        for n, it in enumerate(items[:TOP], 1):
            url = plain(it)
            code = it.get("itemCode", url)
            dup = "（上と同じ）" if code in seen else ""
            seen.add(code)
            if src == "ランキング" and not dup:
                rows.append({"genre": name, "rank": int(it.get("rank") or n), "name": (it.get("itemName") or "").replace("\n", " ")[:120],
                             "price": int(it.get("itemPrice") or 0), "rc": int(it.get("reviewCount") or 0), "av": float(it.get("reviewAverage") or 0),
                             "url": url, "shop": it.get("shopName") or ""})
            nm = (it.get("itemName") or "").replace("｜", " ").replace("\n", " ")[:45]
            out.append(f"{it.get('rank') or n}｜{mark(it)}｜{nm}{dup}｜{int(it.get('itemPrice') or 0):,}円｜"
                       f"{int(it.get('reviewCount') or 0):,}｜{float(it.get('reviewAverage') or 0):.2f}｜{url}")
        out.append("")
        # 11/17 ROOM の台本が1日80件の予定なのに53件（新しいランキング物 10件）しか作れなかった：1ページ30件×11ジャンルを
        # 前14日で出し切った。ROOM 用だけ 2〜4ページ目（31〜120位）も取る（notes/ranking.md はそのまま上位30）。
        if src == "ランキング":
            for pg in range(2, 11):  # 12/3 31〜300位まで（12/2 は180位まで＝出せる物が22件まで減った）
                more = []
                time.sleep(1)  # 楽天APIは1秒1回まで
                for u in RANKING_URLS:
                    more, _ = call(u, {"genreId": gid, "page": pg})
                    if more:
                        break
                for n, it in enumerate(more or [], (pg - 1) * 30 + 1):
                    code = it.get("itemCode") or plain(it)
                    if code in seen:
                        continue
                    seen.add(code)
                    rows.append({"genre": name, "rank": int(it.get("rank") or n), "name": (it.get("itemName") or "").replace("\n", " ")[:120],
                                 "price": int(it.get("itemPrice") or 0), "rc": int(it.get("reviewCount") or 0), "av": float(it.get("reviewAverage") or 0),
                                 "url": plain(it), "shop": it.get("shopName") or ""})
    p = lib.path("notes", "ranking.md")
    with open(p, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    if rows:
        json.dump({"day": f"{now:%Y-%m-%d}", "about": "楽天ランキング（scripts/ranking.py が毎晩）。room_auto.py が ROOM の台本の新しい商品に使う", "items": rows},
                  open(lib.path("data", "room-rank.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print("\n".join(out[:40]))


if __name__ == "__main__":
    main()

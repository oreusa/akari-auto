"""HPの在庫（おでかけ・お店・商品）の見張り。毎朝、数字係のあとに動き、notes/stock.md に書く。

10/26 オーナー「中途半端ならダメ」「漏らさず」：数が足りない欄、終わった物、開けないリンクを機械が数えて×を出す。
集め係（docs/collector-prompt.md）は最初にこれを読み、×の欄から埋める。
終わって31日たった催し（それまではHPの「終わったおでかけ」に1行で残る）と開店から31日たったお店は、data/page-spots.json から自動で消す。
"""
import json
import os
import re
import sys
import urllib.request
from collections import Counter
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import JST, load_json, now_jst, path  # noqa: E402
import page  # noqa: E402

# 欄ごとの最低の数（都県ごと。上限ではない＝多い分には何件でもよい、10/30 オーナー）。投稿した物と合わせて数える（10/26 オーナー「関東おでかけリスト」「月の見て、綺麗に分けてる」）
NEED = {"now": 8, "up": 4, "soon": 2, "new": 2}  # 欄の名前の並びに使う
# 10/27 オーナー「おでかけリストも全部入れていこう」：関東で約130件を目ざす（集め係の回数は増やさず、GPTの写しで埋める）
NEED_PREF = {"東京": {"now": 25, "up": 10}, "神奈川": {"now": 12, "up": 5}, "埼玉": {"now": 12, "up": 5}, "千葉": {"now": 12, "up": 5},
             "茨城": {"now": 10, "up": 5}, "栃木": {"now": 10, "up": 5}, "群馬": {"now": 10, "up": 5}}  # 最低限（上限なし）。10/30 オーナー「北関東は最低限の数を上げて」
NEED_SHOP = 20  # 新しい施設（もうすぐ＋できた）は関東全体で
TAB = {"now": "開催中", "up": "これから", "soon": "もうすぐ（開店前のお店）", "new": "できた（開いたお店）"}
NEED_GOODS_TOTAL = 60  # 10/26 オーナー「アフェリエイト商品が目的。ちゃんと増やしていく」
NEED_GOODS_CAT = 10
PREFS = tuple(NEED_PREF)


def prune(now, fp=None):
    """終わった物を page-spots.json から消す。消した題を返す。"""
    fp = fp or path("data", "page-spots.json")
    data = load_json(fp, {}) or {}
    keep, gone = [], []
    for it in data.get("items", []):
        end = page._dt(it.get("ends"))
        od = page._dt(it.get("open")) if it.get("kind") == "shop" else None
        if (end and end < now - timedelta(days=31)) or (od and od < now - timedelta(days=31)):
            gone.append(it.get("title", ""))
            continue
        keep.append(it)
    if gone:
        data["items"] = keep
        with open(fp, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)
            fh.write("\n")
    return gone


def _open_day(e, now):
    d = page._dt(e.get("open"))
    if d:
        return d.date()
    m = re.search(r"(\d{1,2})/(\d{1,2})(?:（.）)?\s*(?:に)?開店", (e.get("name") or "") + e.get("title", ""))
    try:
        return datetime(now.year - (int(m[1]) - now.month > 6), int(m[1]), int(m[2]), tzinfo=JST).date() if m else None
    except ValueError:
        return None


def tabs(now):
    """HPと同じ分け方で、地域ごと・欄ごとの物を返す。"""
    items, _ = page.collect(now, light=True)
    page._NOW[:] = [now]
    out = {r: {k: [] for k in NEED} for r in PREFS}
    for e in page.all_spots(items, now):
        r = page._pref(e)
        if r not in out:
            continue
        if e.get("kind") == "shop":
            od = _open_day(e, now)
            k = "soon" if od and od > now.date() else "new"
        else:
            st = page._dt(e.get("start"))
            k = "up" if st and st > now else "now"
        out[r][k].append(e)
    return out


def goods(now):
    """商品の置き場の数を、買い物の項目ごとに（楽天には聞かない。売り切れはHPを作る時に外れる）。"""
    cs = page.cats(now)
    keys = []
    for k, _, name, *_ in cs:  # 時期の項目と同じ key（food など）は1つにまとめる
        if k not in ("stay", "book", "sale") and k not in dict(keys):
            keys.append((k, name))
    cnt = Counter()
    for it in page.goods_store(now):
        line = (it.get("comment") or "").split("\n")[0]
        k = it.get("cat") if it.get("cat") in dict(keys) else page._cat(" ".join([it.get("expect", ""), line]), cs)
        cnt[k] += 1
    return keys, cnt


def dead_links(now, timeout=8, deadline=300):
    """page-spots.json の公式ページを開いてみる。開けない物（404など）を返す。商品はHPを作る時に楽天で確かめている。
    12/14：499件を1件ずつ12秒待つと metrics.yml の10分を超えて毎晩止まっていた → 16本並べて全体300秒で打ち切る。"""
    import concurrent.futures as cf, time
    urls = [(it.get("title", ""), it.get("url", "")) for it in (load_json(path("data", "page-spots.json"), {}) or {}).get("items", [])]
    bad = [(n, u, "https でない") for n, u in urls if not u.startswith("https://")]

    def one(nu):
        name, u = nu
        req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (akari-auto link check)"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                code = r.status
        except urllib.error.HTTPError as e:
            code = e.code
        except Exception as e:  # つながらない
            code = type(e).__name__
        # 403・429・503 は「機械お断り」のサイトが多いので×にしない（人が開けば見られる）
        return (name, u, str(code)) if code in (404, 410) or isinstance(code, str) else None

    t0 = time.time()
    ex = cf.ThreadPoolExecutor(16)
    futs = [ex.submit(one, nu) for nu in urls if nu[1].startswith("https://")]
    try:
        for f in cf.as_completed(futs, timeout=max(1, deadline - (time.time() - t0))):
            r = f.result()
            if r:
                bad.append(r)
    except cf.TimeoutError:
        pass
    ex.shutdown(wait=False, cancel_futures=True)
    return bad


def dupes():
    seen, out = {}, []
    for it in (load_json(path("data", "page-spots.json"), {}) or {}).get("items", []):
        # 12/30 頭の14文字だけで見ていたので、会場を移る催し（川崎ロフト→渋谷ロフト）を「二重」と出し、集め係が題を変えて
        # ページの住所まで変わった → 会場もおなじ時だけ二重とする
        k = (re.sub(r"\W", "", it.get("title", "")).lower()[:14], re.sub(r"\W", "", it.get("place", ""))[:4])
        if k in seen:
            out.append(it.get("title", ""))
        seen[k] = 1
    return out


def report(now, check_links=True):
    gone = prune(now)
    t = tabs(now)
    keys, gc = goods(now)
    bad = dead_links(now) if check_links else []
    dup = dupes()
    short = []
    lines = [f"# HPの在庫（{now:%m/%d %H:%M} 機械が数えた）", "",
             "集め係・夜の回は、×の欄から埋める。数は投稿した物とHPだけの物を合わせた、今HPに並んでいる数。", "",
             "## おでかけ（都県ごと）", "", "| 都県 | 開催中 | これから | 最低限（上限なし） |", "|---|---|---|---|"]
    for r, need in NEED_PREF.items():
        row = []
        for k in ("now", "up"):
            n = len(t[r][k])
            row.append(f"{n} {'○' if n >= need[k] else '×'}")
            if n < need[k]:
                short.append(f"{r}の{TAB[k]}があと{need[k] - n}件")
        lines.append(f"| {r} | {row[0]} | {row[1]} | 開催中{need['now']}以上・これから{need['up']}以上 |")
    ns, nn = sum(len(t[r]["soon"]) for r in PREFS), sum(len(t[r]["new"]) for r in PREFS)
    lines.append(f"| 新しい施設（関東全体） | もうすぐ{ns}・できた{nn} | {'○' if ns + nn >= NEED_SHOP else '×'} | 合わせて{NEED_SHOP} |")
    if ns + nn < NEED_SHOP:
        short.append(f"新しい施設（もうすぐ・できた）が関東であと{NEED_SHOP - ns - nn}件")
    # 11/11 月：商品の置き場（data/page-goods.json）は数えない。11/6 に /okaimono を「機械が毎日楽天から作る比べ」に作り替えてから、
    # 手で選んだ商品はどのページにも出ていなかった（本番で確かめた：/okaimono・/otoku・/odekake に0件）。足す仕事をやめる。
    lines += ["", "## 商品", "", "- おかいもの（/okaimono）は機械が毎日 data/tanka.json から作る。手で商品を足す仕事は無い（11/11）。"]
    # 11/16 オーナー「お買い物は？仕組みできてる？」→ 種類は 21 のまま増えていなかった（夜の回の「聞かれた物を足す」が動いていない）。
    # 30日で聞かれて無かった言葉のうち、まだ種類に無い物を×にする（夜の回が scripts/tanka.py の CATS に足すと消える）。
    try:
        import tanka
        names = " ".join(f"{c[1]} {c[2]}" for c in tanka.CATS)
        ps = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data/page-stats.json"), encoding="utf-8"))
        ask = Counter()
        for d, v in ps.get("days", {}).items():
            if d >= (now - timedelta(days=30)).strftime("%Y-%m-%d"):
                for src in v.get("click", {}).values():
                    for k, n in src.items():
                        if k.startswith("okai-ask|無｜"):
                            ask[k.split("｜", 1)[1]] += n
        miss = [w for w, n in ask.most_common() if "test" not in w and not any(x and x in names for x in re.split(r"[\s・　]+", re.sub(r"\d+円以下|以下|の", " ", w)) if len(x) >= 2)]
        lines += [f"- 聞かれたのに種類に無い言葉（30日）：{'・'.join(miss[:10]) or 'なし'}"]
        if miss:
            short.append(f"おかいものの種類：聞かれたのに無い言葉{len(miss)}つ（{'・'.join(miss[:3])}）→ 夜の回が tanka.py の CATS に1晩1〜2つ足す")
    except Exception as e:  # 数えられない日は止めない
        lines += [f"- 聞かれた言葉：数えられない（{type(e).__name__}）"]
    # これから終わる物（3日以内）：代わりを先に探す
    soon_end = sorted({e["title"] for r in PREFS for e in t[r]["now"]
                       if page._dt(e.get("ends")) and page._dt(e["ends"]) < now + timedelta(days=3)})
    lines += ["", "## 足りない物", ""] + ([f"- × {s}" for s in short] or ["- なし（全部○）"])
    lines += ["", "## 3日以内に終わる（代わりを先に探す）", ""] + ([f"- {x}" for x in soon_end] or ["- なし"])
    lines += ["", "## 開けないリンク（直すか消す）", ""] + ([f"- {n}：{u}（{c}）" for n, u, c in bad] or ["- なし"])
    lines += ["", "## 同じ物が2つ（1つ消す）", ""] + ([f"- {x}" for x in dup] or ["- なし"])
    lines += ["", "## 今朝、終わったので消した物", ""] + ([f"- {x}" for x in gone] or ["- なし"])
    ok = not short and not bad and not dup
    lines.insert(2, f"判定：{'○ 全部そろっています' if ok else '× ' + '、'.join((short + [f'開けないリンク{len(bad)}件'] * bool(bad) + [f'重なり{len(dup)}件'] * bool(dup))[:6])}")
    lines.insert(3, "")
    return "\n".join(lines) + "\n", ok


def main(argv):
    now = now_jst()
    if "--now" in argv:
        now = datetime.fromisoformat(argv[argv.index("--now") + 1]).replace(tzinfo=JST)
    text, ok = report(now, check_links="--no-links" not in argv)
    with open(path("notes", "stock.md"), "w", encoding="utf-8") as fh:
        fh.write(text)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

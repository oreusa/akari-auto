"""12/5 owner「10も」：クリスマスプレゼントを年齢で選ぶページ（/present）の中身。
12月のROOMで売れたのは赤ちゃんの物とペットの物 → 年齢ごとに、楽天市場でレビューが多く評価の高い物を集める。
data/present.json に書く（関西は raw で読む）。楽天のキーが無い時は何もしない（前の json のまま）。"""
import json, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import _rakuten_search, _plain_url, _item_image, now_jst

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATS = [  # key, 見出し, 検索の言葉, 値段の下限・上限
    ("b0", "0歳（はじめてのクリスマス）", "0歳 クリスマスプレゼント 知育", 1500, 15000),
    ("b1", "1歳", "1歳 クリスマスプレゼント おもちゃ", 1500, 15000),
    ("b2", "2〜3歳", "2歳 3歳 クリスマスプレゼント おもちゃ", 1500, 20000),
    ("b4", "4〜6歳", "4歳 5歳 6歳 クリスマスプレゼント", 1500, 20000),
    ("e1", "小学生", "小学生 クリスマスプレゼント", 1500, 20000),
    ("pet", "ペット（犬・猫）", "犬 猫 クリスマス プレゼント", 800, 8000),
    ("tm", "妻・彼女へ", "クリスマスプレゼント 妻 彼女", 2000, 20000),
    ("th", "夫・彼氏へ", "クリスマスプレゼント 夫 彼氏", 2000, 20000),
]
NG = re.compile(r"中古|訳あり|福袋|まとめ買い|業務用|卸|アダルト|ポイント\d+倍.*ポイント")


def score(it):
    rc, av = it.get("reviewCount") or 0, it.get("reviewAverage") or 0
    return (av >= 4.3, min(rc, 3000) * (av - 3.5))


def main():
    out = {"at": now_jst().strftime("%Y-%m-%d %H:%M"), "cats": []}
    for key, title, kw, lo, hi in CATS:
        items, err = _rakuten_search({"keyword": kw, "minPrice": lo, "maxPrice": hi, "sort": "-reviewCount", "hits": 30, "availability": 1})
        time.sleep(1.1)
        if not items:
            print("present:", title, err or "0件"); continue
        seen, top = set(), []
        for it in sorted(items, key=score, reverse=True):
            nm = it.get("itemName", "")
            if NG.search(nm) or (it.get("reviewCount") or 0) < 20 or (it.get("reviewAverage") or 0) < 4.0: continue
            if it.get("shopCode") in seen: continue
            if not (it.get("affiliateUrl") or "").startswith("https://hb.afl.rakuten.co.jp/"): continue
            seen.add(it.get("shopCode"))
            top.append({"name": re.sub(r"\s+", " ", re.sub(r"【[^】]{0,30}】|［[^］]{0,30}］|\[[^\]]{0,30}\]", "", nm)).strip()[:70],
                        "price": it.get("itemPrice"), "rc": it.get("reviewCount"), "av": it.get("reviewAverage"),
                        "shop": it.get("shopName", ""), "url": it["affiliateUrl"], "plain": _plain_url(it), "img": _item_image(it)})
            if len(top) >= 8: break
        if len(top) >= 3:
            top.sort(key=lambda x: x["price"])
            out["cats"].append({"key": key, "title": title, "items": top})
        print("present:", title, len(top))
    if len(out["cats"]) >= 4:
        json.dump(out, open(os.path.join(R, "data", "present.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("present.json", sum(len(c["items"]) for c in out["cats"]), "品")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("present: 作れなかった", repr(e))

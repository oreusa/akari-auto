"""12/5 owner「10も」：クリスマスプレゼントを年齢で選ぶページ（/present）の中身。
12月のROOMで売れたのは赤ちゃんの物とペットの物 → 年齢ごとに、楽天市場でレビューが多く評価の高い物を集める。
data/present.json に書く（関西は raw で読む）。楽天のキーが無い時は何もしない（前の json のまま）。"""
import json, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import _rakuten_search, _plain_url, _item_image, now_jst

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KIDS_NG = r"腕時計|スマートウォッチ|ブラシ|ヘア|コスメ|美容|ピアス|ネックレス|名刺|財布|定期入れ|パスケース|エプロン|タンブラー"
XMAS = "10-15" <= now_jst().strftime("%m-%d") <= "12-25"  # 1/1 ほかの時期は「誕生日」で探す（nenmatsu.py の xmas() と同じ日）
AKA_NG = KIDS_NG + r"|3D|実験|工作|小学生|中学生|[6-9]歳|1[0-2]歳|ピアノ|カメラ|ドローン"  # 1/1 0歳に3Dペン（小学生向け）と実験セットが出ていた
TOSHI = {"b0": r"0歳|赤ちゃん|ベビー|[3-9]\s*[ヶかカケヵ]?月", "b1": r"1歳|一歳", "b2": r"[23]歳", "b4": r"[4-6]歳", "e1": r"小学生|[7-9]歳|1[0-2]歳"}  # 商品の名前にその年の言葉がある物だけ
CATS = [  # key, 見出し, 検索の言葉, 値段の下限・上限, 名前に要る言葉, 名前にあってはいけない言葉（12/5 見直し：ペットに名刺入れ・0歳に腕時計が入っていた）
    ("b0", "0歳（はじめてのクリスマス）" if XMAS else "0歳", "0歳 クリスマスプレゼント 知育 おもちゃ", 1500, 15000, r"おもちゃ|玩具|積み木|つみき|ラトル|歯固め|絵本|ぬいぐるみ|ボード|メリー", AKA_NG),
    ("b1", "1歳", "1歳 クリスマスプレゼント おもちゃ", 1500, 15000, r"おもちゃ|玩具|積み木|つみき|絵本|ままごと|ボード|乗用|ぬいぐるみ|楽器|パズル", AKA_NG),
    ("b2", "2〜3歳", "2歳 3歳 クリスマスプレゼント おもちゃ", 1500, 20000, r"おもちゃ|玩具|つみき|積み木|絵本|ままごと|パズル|ブロック|カメラ|English|乗用|ぬいぐるみ", KIDS_NG),
    ("b4", "4〜6歳", "4歳 5歳 6歳 クリスマスプレゼント おもちゃ", 1500, 20000, r"おもちゃ|玩具|ゲーム|キット|カメラ|ブロック|パズル|図鑑|English|知育", KIDS_NG),
    ("e1", "小学生", "小学生 クリスマスプレゼント おもちゃ", 1500, 20000, r"おもちゃ|玩具|ゲーム|キット|カメラ|ブロック|パズル|図鑑|実験|科学|プログラミング|ペンケース|文具", KIDS_NG),
    ("pet", "ペット（犬・猫）", "犬 猫 クリスマス プレゼント おもちゃ おやつ", 800, 8000, r"犬|猫|ペット|ドッグ|キャット|わんちゃん|ねこ", r"名刺|スマホ|ケース|財布|キーホルダー|Tシャツ|マグ"),
    ("tm", "妻・彼女へ", "クリスマスプレゼント 妻 彼女", 2000, 20000, r".", r"高校生|子供|キッズ"),
    ("th", "夫・彼氏へ", "クリスマスプレゼント 夫 彼氏 メンズ", 2000, 20000, r".", r"高校生|子供|キッズ|レディース"),
]
NG = re.compile(r"中古|訳あり|福袋|まとめ買い|業務用|卸|アダルト|ポイント\d+倍.*ポイント")


def score(it):
    rc, av = it.get("reviewCount") or 0, it.get("reviewAverage") or 0
    return (av >= 4.3, min(rc, 3000) * (av - 3.5))


def main():
    out = {"at": now_jst().strftime("%Y-%m-%d %H:%M"), "cats": []}
    used = set()  # 同じ商品は1つの年齢にだけ
    for key, title, kw, lo, hi, must, ng in CATS:
        if not XMAS: kw = re.sub("クリスマス ?プレゼント", "誕生日プレゼント", kw)
        items, err = [], ""
        for pg in (1, 2, 3):  # 絞るので3ページ（90件）から選ぶ
            got, err = _rakuten_search({"keyword": kw, "minPrice": lo, "maxPrice": hi, "sort": "-reviewCount", "hits": 30, "page": pg, "availability": 1})
            time.sleep(1.1)
            items += got or []
        if not items:
            print("present:", title, err or "0件"); continue
        seen, top = set(), []
        for it in sorted(items, key=score, reverse=True):
            nm = it.get("itemName", "")
            if NG.search(nm) or not re.search(must, nm) or not re.search(TOSHI.get(key, "."), nm) or re.search(ng, nm) or it.get("itemCode") in used or (it.get("reviewCount") or 0) < 20 or (it.get("reviewAverage") or 0) < 4.0: continue
            if it.get("shopCode") in seen: continue
            if not (it.get("affiliateUrl") or "").startswith("https://hb.afl.rakuten.co.jp/"): continue
            seen.add(it.get("shopCode")); used.add(it.get("itemCode"))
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

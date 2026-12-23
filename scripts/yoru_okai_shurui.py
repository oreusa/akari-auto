"""夜の【夜 おかいもの 種類】の行を、おかいものの種類の表（data/okai_cats_extra.json）に入れる（12/4）。
12/4 オーナー「お買い物21種類？少なすぎない？」「徹底的に仕組みかえろ」→ 目標100種類に足りない分を夜が候補に出し、毎時の回でこれを回す。
使い方: python3 scripts/yoru_okai_shurui.py 報告の文.txt
行の形: 【夜 おかいもの 種類】日時｜関西か関東｜種類名｜よく買う量｜楽天の売れ筋上位3件のURL（空白か、で区切る）
- 関西・関東どちらの行でも同じ表に入れる（おかいものは関西・関東で同じ表。燈の okai-shin.json を両方が読む）
- もうある種類（名前が同じ・ほぼ同じ）は入れない。量の単位が読めない行も入れない（数字をまちがえない）
- 入れた種類は次の tanka.py の回で楽天に聞き、量が読めた物だけページに出る（0件なら出ない）
"""
import hashlib
import json
import os
import re
import sys

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(R, "data", "okai_cats_extra.json")
TAG = "【夜 おかいもの 種類】"
NG_ALL = ("ふるさと", "定期", "お試し", "サンプル")


def kind_of(amt):
    """よく買う量 → (読み方, 単位, 検索に足す言葉)。読めなければ None。"""
    t = amt.translate(str.maketrans("０１２３４５６７８９．ｍｌＬｇｋ", "0123456789.mlLgk"))
    if re.search(r"\d\s*(ml|mL|L|ℓ|リットル)", t):
        return "vol", "1L・1kg", re.search(r"\d+(?:\.\d+)?\s*(?:ml|mL|L|ℓ|リットル)", t).group(0)
    if re.search(r"\d\s*(g|kg|キロ|グラム)", t):
        return "wt", "1kg", re.search(r"\d+(?:\.\d+)?\s*(?:g|kg|キロ|グラム)", t).group(0)
    for w, k, u in (("枚", "pcs", "1枚"), ("本", "hon", "1本"), ("個", "ko", "1個")):
        if re.search(r"\d\s*" + w, t):
            return k, u, w
    if re.search(r"\d\s*m(?![lL])", t):
        return "len", "100m", "m"
    return None


def norm(s):
    return re.sub(r"[\s・（）()「」/／]", "", str(s)).lower()


def main(path):
    sys.path.insert(0, os.path.join(R, "scripts"))
    import tanka  # noqa: E402
    try:
        cur = json.load(open(P, encoding="utf-8"))
    except Exception:
        cur = {"cats": []}
    have = {norm(c[1]) for c in tanka.CATS} | {norm(c["t"]) for c in cur["cats"]}
    have |= {norm(re.sub(r"（.*?）", "", c[1])) for c in tanka.CATS}
    add, skip = [], []
    for line in open(path, encoding="utf-8").read().splitlines():
        line = line.strip()
        if not line.startswith(TAG):
            continue
        f = [x.strip() for x in line[len(TAG):].split("｜")]
        if len(f) < 4:
            skip.append((line[:40], "欄が足りない")); continue
        name, amt = f[2], f[3]
        urls = re.findall(r"https?://item\.rakuten\.co\.jp/\S+?(?=[\s、,]|$)", f[4] if len(f) > 4 else "")
        if not name or norm(name) in have:
            skip.append((name, "もうある")); continue
        k = kind_of(amt)
        if not k:
            skip.append((name, f"量が読めない（{amt}）")); continue
        core = re.sub(r"（.*?）|\(.*?\)", "", name).strip()
        key = "x" + hashlib.sha1(core.encode("utf-8")).hexdigest()[:6]
        if any(c["k"] == key for c in cur["cats"]): continue  # 12/23 月が題を直した種類（フック→マグネットフック）を、元の題でもう一度足していた
        cur["cats"].append({"k": key, "t": name, "nm": core[:12], "q": f"{core} {k[2]} まとめ買い".replace("  ", " "), "u": k[1], "kind": k[0],
                            "must": [core.split()[0]], "ng": list(NG_ALL), "day": f[0][:16], "from": f[1], "amt": amt, "urls": urls[:3], "on": True})
        have.add(norm(name))
        add.append(name)
    json.dump(cur, open(P, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("おかいもの 種類を足した", len(add), add, "入れなかった", skip)


if __name__ == "__main__":
    main(sys.argv[1])

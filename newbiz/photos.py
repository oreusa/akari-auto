# 11/30 owner「改善点ないんか？最高のUI/UXか？」→ 新しいHPにも TOWN と同じ写真（ウィキメディア・コモンズの使ってよい写真・撮影者を書く）。
# 京都・奈良・大阪の寺社（Japan Open Today）と、推し活の会場の建物（マルイ・ロフトなど）を、TOWN と同じ選び方（scripts/photo_best.py）で探す。
# 結果＝ newbiz/ph/<名前>.webp（大）・ph/s・ph/t と newbiz/data/photos.json {名前: {im, cr, cu, th}}。試した物は30日は試さない。
# GitHub の機械（newbiz.yml）で動かす（このコンテナからは外に出られない）。
import csv, datetime, hashlib, io, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))
os.environ.setdefault("PW", "1200")
import photo_best as B

PH = os.path.join(HERE, "ph")
PJ = os.path.join(HERE, "data", "photos.json")
T = datetime.date.today()
P = json.load(open(PJ, encoding="utf-8")) if os.path.exists(PJ) else {}
TRIED = P.setdefault("_tried", {})
LIM = int(os.environ.get("NEWBIZ_PH", "400"))
if P.get("_v") != 3:  # 11/30 探し方を変えた（候補を何通りも試す）→ 前の「試した」を消す
    TRIED.clear(); P["_v"] = 3


def rows(name):
    p = os.path.join(HERE, "data", name + ".tsv")
    return [r for r in csv.reader(open(p, encoding="utf-8"), delimiter="\t") if r and not r[0].startswith("#")]


def pick(q, theme):
    e = B.entity(q)
    lab = (e or {}).get("label", "")
    k = lambda s: re.sub(r"\s+", "", s or "")
    if not e or not lab or not (k(q) in k(lab) or k(lab) in k(q)):
        return None
    c = None
    if e.get("cat"):
        try:
            _, cs = B.best(q, theme)
            if cs and cs[0]["score"] >= 60:
                c = cs[0]
        except Exception as ex:
            print("ERR best", q, ex)
    if not c and e.get("p18"):
        t = "File:" + e["p18"]
        ii = (B.info([t]).get(t) or {}).get("ii") or {}
        md = ii.get("extmetadata", {})
        lic = md.get("LicenseShortName", {}).get("value", "")
        if any(lic.startswith(x) for x in B.OK) and ii.get("width", 0) >= 800:
            c = {"thumb": ii.get("thumburl"), "page": ii.get("descriptionurl"), "license": lic, "artist": re.sub(r"<[^>]+>", "", md.get("Artist", {}).get("value", "")).strip(), "title": t}
    return c


def csearch(q):
    # ウィキデータに無い会場：コモンズの写真をファイル名で探す（名前がファイル名に入っている物だけ・使ってよい許可・横800以上）
    import urllib.parse
    k = lambda x: re.sub(r"[\s_・]+", "", x or "").lower()
    try:
        hs = B.js(B.API + urllib.parse.urlencode({"action": "query", "format": "json", "list": "search", "srnamespace": 6, "srlimit": 20, "srsearch": q})).get("query", {}).get("search", [])
    except Exception as ex:
        print("ERR search", q, ex); return None
    ts = [h["title"] for h in hs if re.search(r"\.(jpe?g|png|webp)$", h["title"], re.I) and k(q) in k(h["title"])]
    if not ts:
        return None
    inf = B.info(ts[:10])
    for t in ts[:10]:
        ii = (inf.get(t) or {}).get("ii") or {}
        md = ii.get("extmetadata", {})
        lic = md.get("LicenseShortName", {}).get("value", "")
        if any(lic.startswith(x) for x in B.OK) and ii.get("width", 0) >= 800 and ii.get("width", 0) >= ii.get("height", 1) * 0.6:
            return {"thumb": ii.get("thumburl"), "page": ii.get("descriptionurl"), "license": lic, "artist": re.sub(r"<[^>]+>", "", md.get("Artist", {}).get("value", "")).strip(), "title": t}
    return None


def city_of(venue):
    m = re.search(r"(?:北海道|東京都|京都府|大阪府|[^\s・]{2,3}県)\s*([^\s・]+?[市区町村])", venue)
    return m.group(1) if m else ""


def save(url, key):
    from PIL import Image
    im = Image.open(io.BytesIO(B.get(url))).convert("RGB")
    f = hashlib.md5(key.encode()).hexdigest()[:8] + ".webp"
    for d in ("", "s", "t"):
        os.makedirs(os.path.join(PH, d), exist_ok=True)
    im.thumbnail((1200, 1200)); im.save(os.path.join(PH, f), "WEBP", quality=80)
    s = im.copy(); s.thumbnail((480, 480)); s.save(os.path.join(PH, "s", f), "WEBP", quality=76)
    w, h = im.size; s0 = min(w, h)
    im.crop(((w - s0) // 2, (h - s0) // 2, (w - s0) // 2 + s0, (h - s0) // 2 + s0)).resize((200, 200)).save(os.path.join(PH, "t", f), "WEBP", quality=74)
    return f


def venue_q(venue):
    # 「スイーツパラダイス 東京都 台東区・上野マルイ店」→「上野マルイ」 「札幌市・モユク札幌ロフト」→「モユク札幌」
    v = re.sub(r"(北海道|東京都|京都府|大阪府|[^\s・]{2,3}県)", " ", venue)
    v = v.split("・")[-1].strip()
    v = re.sub(r"\s*\d+F.*$|\s*[0-9０-９]+階.*$", "", v)
    v = re.sub(r"(店|本館|別館)$", "", v).strip()
    return v


MALL = r"[^\s・]*?(マルイ|ロフト|パルコ|PARCO|OPA|オーパ|ビブレ|モディ|KITTE [A-Z]+|KITTE大阪|KITTE博多|ミオ|ルミネ|LUMINE|大丸|高島屋|髙島屋|阪急|阪神|そごう|西武|東急|イオンモール[^\s・]*|アミュプラザ[^\s・]*|ヨドバシ[^\s・]*|サンシャインシティ|渋谷ヒカリエ|グランフロント大阪|ルクア[^\s・]*)"


def cands(q, ja=False):
    c = [q]
    if ja:
        c += [re.split(r"[\s（(]", q)[0], re.sub(r"（.+?）|\(.+?\)", "", q).strip()]
    else:
        b = re.sub(r"\s*(ロフト|LOFT|Loft)$", "", q)
        if len(b) >= 3 and b != q:
            c.append(b)
        m = re.search(MALL, q)
        if m:
            c.append(m.group(0))
    return [x for x in dict.fromkeys(c) if len(x) >= 2]


qs = []
for r in rows("en"):
    enq = re.sub(r",\s*\w+$|\s*\(.*?\)", "", r[1]).strip()
    qs.append((r[0], tuple(cands(r[0], True)) + (enq, re.sub(r"\s+(Temple|Shrine|Garden|Park|Castle)\b.*$", "", enq)), "night" if re.search(r"Illumination|Light|ライトアップ|イルミ", r[1] + r[0]) else ""))
for r in rows("oshi"):
    if len(r) > 2:
        q = venue_q(r[2])
        if len(q) >= 3:
            qs.append((q, tuple(cands(q)), ""))
        ct = city_of(r[2])
        if ct:  # 会場の写真が無い時のための街の写真（「写真（新宿区の街）」と書いて出す）
            pf = re.match(r"(北海道|東京都|京都府|大阪府|[^\s・]{2,3}県)", r[2])
            qs.append(("街:" + ct, (ct, (pf.group(1) if pf else "") + ct), ""))
n = got = 0
for key, q, th in dict.fromkeys(qs):
    if key in P or n >= LIM:
        continue
    if key in TRIED and (T - datetime.date.fromisoformat(TRIED[key])).days < 30:
        continue
    n += 1
    TRIED[key] = T.isoformat()
    try:
        c = None
        for q1 in q:
            c = pick(q1, th or B.theme_of(q1))
            if c:
                break
        if not c and not key.startswith("街:"):
            for q1 in q:
                c = csearch(q1)
                if c:
                    break
        if not c:
            print("写真なし", q)
            continue
        f = save(c["thumb"], key)
        P[key] = {"im": f, "cr": f'{(c.get("artist") or "撮影者")[:40]}（{c["license"]}・Wikimedia Commons）', "cu": c["page"], "d": T.isoformat()}
        got += 1
        print("写真", key, "←", c["title"][:60])
    except Exception as ex:
        print("ERR", q, ex)
json.dump(P, open(PJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"試した {n}・写真 {got}")

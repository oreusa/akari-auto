"""関東おでかけリストのおでかけ1件ごとのページ（/o/xxxxxxxx）と、都県ごとのページ（/odekake-tokyo など）を作る。
11/4 オーナー（月のスレッド）「LIFEもそうだけど、色んな記事ある中で検索なんでも引っかかって欲しい」→ 月の /o/ と同じ形。
中身はリストのカードに書いてある事実だけ（日程・都県・無料・公式リンク・地図・近くの宿）。page.yml で lifenote.py のあとに毎回作り直す。
python3 scripts/spot_pages.py"""
import os, re, json, html, hashlib, glob, datetime, urllib.parse, sys

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = os.path.join(R, "site")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sakuhin
import kyukan as KY  # 11/24 休館日（関西と同じ決まり）
import spot_map  # 11/4 場所の地図（LIFE NOTE の地図と同じ絵）
BASE = os.environ.get("LIFE_BASE") or "https://usagi-life-notes.pages.dev"
# 共通の部品の番号は lifenote.py と同じ物を使う
VER = {"menu.js": 13, "v2sub.js": 8, "night.js": 13}
_m = re.search(r"VER = (\{[^}]*\})", open(os.path.join(R, "scripts", "lifenote.py"), encoding="utf-8").read())
if _m: VER.update(json.loads(_m.group(1)))
FU = {"東京": "東京都", "神奈川": "神奈川県", "埼玉": "埼玉県", "千葉": "千葉県", "茨城": "茨城県", "栃木": "栃木県", "群馬": "群馬県"}
SLUG = {"東京": "tokyo", "神奈川": "kanagawa", "埼玉": "saitama", "千葉": "chiba", "茨城": "ibaraki", "栃木": "tochigi", "群馬": "gunma"}
W = "月火水木金土日"
JST = datetime.timezone(datetime.timedelta(hours=9))
D0 = datetime.datetime.now(JST).date()
TODAY = D0.isoformat()
UPD = f"{D0.year}年{D0.month}月{D0.day}日"
CSS = open(os.path.join(R, "scripts", "spot_base.css"), encoding="utf-8").read()
CSS += """.act{display:grid;gap:8px;margin:22px 0 0}.act a{display:block;text-align:center;text-decoration:none;padding:13px;font-size:14px;font-weight:700;border-radius:12px}
.act .o{background:#3A2F28;color:#fff}.act .g{border:1px solid #D5D8DD;color:#2B2622;background:#fff}
.lead{font-size:14px;line-height:2;color:#3A3330;margin:22px 0 0}
.yl{list-style:none;margin:0;padding:0}.yl li{border-bottom:1px solid #ECECEC}.yl a{display:flex;justify-content:space-between;gap:10px;padding:12px 2px;text-decoration:none;color:#2B2622;font-size:13.5px;font-weight:700}
.yl a span{font-size:11.5px;color:#8C7B6E;font-weight:500;white-space:nowrap}.wrap{padding-bottom:120px}
.pn{display:flex;flex-wrap:wrap;gap:8px;justify-content:center;margin:28px 0 0}.pn a{font-size:13px;padding:6px 12px;border:1px solid #DCDFE4;border-radius:99px;color:#3a3330;text-decoration:none;background:#fff}
.pn a[aria-current]{background:#2B2622;color:#fff;border-color:#2B2622}
.tmap{margin:14px 0 0;border-radius:18px;overflow:hidden;box-shadow:0 1px 2px rgba(43,38,34,.05),0 6px 18px rgba(43,38,34,.06);background:#fff}
.tmap svg{display:block;width:100%;height:auto}.tmap p{margin:0;padding:10px 14px 12px;text-align:center;font-size:11.5px;letter-spacing:.06em;color:#8C7B6E}
.nx1{margin:26px 0 0}""" + spot_map.night_css()


# 11/20 関西の1件ページと同じに：時間・料金・駐車場の行。中身は data/page-spots.json の note（集め係と夜の回が公式ページで確かめて書いた文）だけ。
# note を「。」と「、」で切り、時刻のある所＝時間、円・無料＝料金、駐車場＝駐車場、休み・予約など＝メモ。終わった日だけの話（11/3は無料 など）と「公式で確認」は出さない
_TM = re.compile(r"\d{1,2}:\d\d|\d{1,2}時(?!間)|日没|終日|24時間")
_YEN = re.compile(r"\d[\d,]*円")
_PR = re.compile(r"\d[\d,]*円|無料")
_NT = re.compile(r"休み|休館|休園|休室|予約|日時指定|先着|要ります|変わります|中止|整理券|駅から|歩いて|撮影|入れません")
# 12/5 夜の行のメモには書き手向けの決まり（「〜と書かない」「断定しない」等）が混ざる→その文はお客さんに出さない
_MEMO_NG = re.compile(r"(と|とは)書かない|断定しない|追記候補|個別URL|既報|と区別|記事への|要確認|固定ではない|公式には.{0,3}まで")
# 1/1 検索で来る人は「名前＋屋台・福男・交通規制・整理券」で探すのに、題は「時間・料金・日程・場所」だけだった → よくある質問に答えがある言葉だけ、題に足す（2つまで）
def _dai_kotoba():
    try: rows = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "yoru_tsuika.json"), encoding="utf-8"))["rows"]
    except Exception: return {}
    o = {}
    for r in rows:
        qs = " ".join(q[0] for q in (r.get("faq") or []) if isinstance(q, (list, tuple)) and q)
        w = [k for k in ("屋台", "福男選び", "交通規制", "整理券") if k in qs]
        if w: o[re.sub(r"\s+", "", r["name"])] = w[:2]
    return o


DAI_KOTOBA = _dai_kotoba()


def iu(k, v):
    """12/24 時間・料金を文にする。「時間は6:30から入場できますです」「料金はお参りは無料です」のような二重の言い方を作らない（関西・関東で同じ）"""
    v = v.strip().rstrip("。")
    v = re.sub(r"^(参加|入場|拝観|観覧|見学|入館|入園|来場|鑑賞|参拝)無料(?=$|[、。（])", r"\1は無料", v) if k else v   # 1/3 「料金は参加無料です」
    v = re.sub(r"(公式)(?:ページ|サイト)?(?:で確認|案内参照|の公式告知参照)$", r"公式ページで確かめてください", v)
    v = re.sub(r"^公式(?:ページ|サイト)?で確認(（[^）]*）)$", r"公式ページで確かめてください\1", v)
    v = re.sub(r"(変わ|違|異な|ちが)(る|う)(（[^）]*）)?$", lambda m: m[1] + ("ります" if m[2] == "る" else "います") + (m[3] or ""), v)   # 12/27「時期により変わるです」
    m_ = re.search(r"る(（[^）]*）)?$", v)   # 12/27 「別に入園料が要るです」「料金だけで見られるです」→ ます の形に
    if m_:
        a, z = v[:m_.start()], m_[1] or ""
        v = (a[:-1] + "します" if a.endswith("す") else a + "ます" if re.search(r"[えけせてねべめれきみじでげい]$", a) else a + "ります") + z
    v = re.sub(r"(?<=[^\s、。（）])(も|は|が)?(あり|なし)$", lambda m: (m[1] or ("が" if m[2] == "あり" else "は")) + ("あります" if m[2] == "あり" else "ありません"), v)   # 1/2 「期間中は休みなしです」「夜の催しもありです」
    owari = "" if re.search(r"(?:ます|です|ません|ください)(?:（[^）]*）)?$", v) else "です"
    if k and re.match(r"公式ページ", v): return f"{k}は、{v}{owari}。"
    atama = "" if not k or re.match(r"[^、。（(0-9]{1,14}は", v) else f"{k}は"
    return f"{atama}{v}{owari}。"
def midashi(k, v):
    """12/26 検索に出る説明の「時間は時間は寺社によってちがう」の二重を作らない（iu と同じ見分け）"""
    v = re.sub(r"^(参加|入場|拝観|観覧|見学|入館|入園|来場|鑑賞|参拝)無料(?=$|[、。（])", r"\1は無料", v)
    return v if re.match(r"[^、。（(0-9]{1,14}は", v) else f"{k}は{v}"
def jikan_ok(v):
    """12/26 「時間は公開公園です」「時間は駐車場が無料です」「時間は月曜休みです」＝時間でない物は時間の欄に出さない（関西・関東で同じ）"""
    return bool(re.search(r"\d|終日|日没|日の入|夕|朝|昼|夜|開館|開園|開いて|常時|営業|拝観|いつでも|ちがう|違う|異な|ごと|毎|案内|各店|公式", v or ""))


def _memo_clean(s):
    return "".join(t for t in re.split(r"(?<=。)", s or "") if t and not _MEMO_NG.search(t))

def _chunks(t):
    out, cur, d = [], "", 0
    for ch in t:
        if ch in "（(": d += 1
        if ch in "）)": d -= 1
        if ch == "、" and d == 0: out.append(cur); cur = ""
        else: cur += ch
    out.append(cur)
    return [c.strip() for c in out if c.strip()]
def more_of(note):
    T, P, K, N = [], [], [], []
    for sg in [x.strip() for x in (note or "").split("。") if x.strip()]:
        sg = re.sub(r"^[^｜]{1,14}｜", "", sg)
        for c in _chunks(sg):
            if re.match(r"^\d{1,2}/\d{1,2}[・\d]*は", c) or "公式で確認" in c or ("点灯式" in c and "〜" not in c): continue
            if c.startswith("駐車場"): K.append(c.replace("駐車場は", "", 1)); continue
            if _NT.search(c) and not _PR.search(c): N.append(c)
            elif _YEN.search(c) and not re.search(r"\d:\d\d〜", c): P.append(c)
            elif _TM.search(c): T.append(c)
            elif _PR.search(c): P.append(c)
    mo = {}
    if T: mo["time"] = "、".join(T)
    if P: mo["price"] = "、".join(P)
    if K: mo["park"] = "、".join(K)
    if N: mo["note"] = "。".join(N) + "。"
    return mo
FUYOU = re.compile(r"(?:予約|事前申込|申し?込み?)(?:み)?(?:・申し?込み?)?は?(?:不要|要りません|いりません)")  # 12/26 関西 odekake_spot.py と同じ：料金の案内が無い催しに、分かっている「申し込みは不要」を出す
MORE = {}
try:
    for _it in json.load(open(os.path.join(R, "data", "page-spots.json"), encoding="utf-8")).get("items", []):
        _m = more_of(_it.get("note", ""))
        if _m: MORE[re.sub(r"\s+", "", _it.get("title", ""))] = _m
except Exception as _x:
    print("page-spots の note を読めなかった", _x)


# 12/5 owner「対策できることは全てやれ」：検索に載らない（薄い）→ 公式ページの紹介文を短く引用して「どんな催し？」に（出典つき・関西と同じ）。
# 集めるのは scripts/kaiten_ogp.py（KAITEN_OGP=data/odekake_ogp.json）。ここは前の回に集めた物を使い、次の回の URL の表を書く。
import unicodedata as _ud
try: _OGP = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data/odekake_ogp.json"), encoding="utf-8"))
except Exception: _OGP = {}
def _sn(t):  # 12/5 出典の名前：【公式】・[公式サイト]・「 - 」の後ろ・年を外す
    _kire = len(t or "") == 30 and not re.search(r"\s[-–]\s|｜|\|", t or "")
    t = re.sub(r"【[^】]*】|\[[^\]]*\]|[≪［]公式[≫］]|（公式[^）]*）|公式(ウェブサイト|サイト|ホームページ|HP)", "", t or "")
    t = re.split(r"\s+[-–]|｜|\|", t)[0]
    t = re.sub(r"20\d\d", "", t).strip(" 　-–:：")
    if not re.fullmatch(r"[\w.\-]+\.[a-z]{2,}", t, re.A) and _kire:
        # 12/26 変さがし：「WORLD OF ERIC CARLE’S VE」と言葉の途中で切れていた（元の表が30字で切れている）→ 区切りまで戻す。区切りが無ければ「…」
        k = re.sub(r"[\s　・、/／:：～〜~]+[^\s　・、/／:：～〜~]*$", "", t); k = re.sub(r"(?:\s+(?:of|in|the|by|and|for|at|×))+$", "", k, flags=re.I)
        t = k if len(k) >= 6 else t + "…"
    t = re.sub(r"[（(「『［][^）)」』］]*$", "", t).rstrip(" 　+・、-–│")   # 12/25 変さがし：「Gunma Flower Park +（ぐんまフ」＝切った所でかっこが片割れ
    return t or "公式ページ"

def _hi_chigau(t, st, en):
    """12/23 公式ページの紹介に、別の会場・去年の日が書いてあった（水戸の展覧会に「3/26(水)より松屋銀座」・てんしばに「2025年11月28日〜」）
    → 紹介の中に日付があるのに、この催しの期間に1つも入らない時は、紹介を出さない。"""
    if not re.fullmatch(r"\d{4}-\d\d-\d\d", st or ""): return False
    if not re.fullmatch(r"\d{4}-\d\d-\d\d", en or ""): en = st
    hi = []
    for y, m, d in re.findall(r"(?:(20\d\d)\s*[年/.]\s*)?(?<![\d/])(\d{1,2})\s*[月/]\s*(\d{1,2})(?=\s*(?:日|[(（]|[〜～~\-]))", t):
        if y and int(y) < 2024: continue
        if not (1 <= int(m) <= 12 and 1 <= int(d) <= 31): continue
        for yy in ([y] if y else [st[:4], en[:4]]):
            hi.append(f"{yy}-{int(m):02d}-{int(d):02d}")
    return bool(hi) and not any(st <= h <= en for h in hi)


def _og_intro(d, nm):
    d = re.sub(r"【[^】]{0,40}】|\[[^\]]{0,200}\]", "", _ud.normalize("NFKC", re.sub(r"<[^>]+>", "", html.unescape(d or "")))).strip()
    # 12/5 見直し：サイト全体の決まり文句（「〜の情報サイト」「掲載しています」）・別の年の回・※の注意書きは使わない
    _J = re.compile(r"ページです|ページになり|こちら|[!！]{2}|[■□★●◆◎▼※|]|・・・|ids=|ご愛顧|いただき|PDF|当社|当館|好評|昨年|[^,]{2,},[^,0-9]{2,},[^,0-9]{2,},|サイト|ウェブ|WEB|Web|掲載|お知らせ|情報をお届け|情報を紹介|発信|クリック|☟|当園は|問合せ|問い合わせ|記者|\d{2,4}-\d{2,4}-\d{4}|ご覧ください|ご確認ください|ご注意ください|変更する場合|ご案内|ご紹介|ホームページ|満載|最新情報|お申し込み|一覧で|^\s*●|特集|ガイド|スポット情報|ご利用ください|チェック")
    d = "".join(z for z in re.split(r"(?<=[。！!])", d) if z.strip() and not z.lstrip().startswith("※") and not _J.search(z))
    _yr = datetime.date.today().year
    _ok = (_yr, _yr + 1) + ((_yr - 1,) if datetime.date.today().month <= 3 and not re.search(rf"{_yr - 1}\s*[年/.]\s*0?[1-9](?!\d)", d) else ())  # 1/1 年明けに「2026年12月〜」の冬の催しの説明が全部消えていた
    if any(int(y) not in _ok for y in re.findall(r"(20\d\d)(?!\d)", d)): return ""
    d = re.sub("[\u2600-\u27BF\uFE0F\U0001F300-\U0001FAFF]+ *", "", d)  # 12/23 絵文字のまま引いていた（「⛄️❄️ 冬まつり」）
    d = re.sub(r"^.{0,80}?のプレスリリース[（(][^）)]{0,40}[）)]\s*", "", d)
    d = re.sub(r"^.{0,40}?のプレスリリース[:：]\s*", "", d)
    if len(re.findall(r"[A-Za-z]", d)) > len(d) * .3: return ""
    if len(d) < 30 or re.search(r"公式(サイト|ホームページ|ウェブサイト)です。?$|へようこそ|Official|オフィシャルサイト|ページが見つかりません|404|cookie|Cookie|JavaScript", d) and len(d) < 80: return ""
    out = ""
    for z in re.split(r"(?<=[。！!])", d):
        if not re.search(r"[。！!]$", z.strip()): break  # 12/14 夜の UI/UX 調べ（ムーミン谷「は、20」で切れた）：途中で切れた文は引かない
        if len(out) + len(z) > 120: break
        out += z
    out = out.strip()
    if len(out) < 30: return ""  # 文の途中を「…」で切った引用は出さない（出典リンクだけにする）
    return out.replace("「", "『").replace("」", "』")

def e(x): return html.escape(x, quote=True)
def txt(x): return html.unescape(re.sub("<[^>]+>", "", x)).strip()
def dai_hi(sp, ds, today, yure):
    """1/1 夜：検索で来る人は「名前＋いつ」で探すのに、題は「日程」の2文字だけだった → 日付が決まっている催しは、題に日付を出す（関西・関東で同じ）。
    あいまいな日・とびとびの日・終わった催しは「日程」のまま"""
    s, n = sp.get("st") or "", sp.get("en") or ""
    if yure or not re.fullmatch(r"\d{4}-\d\d-\d\d", s) or re.search(r"予定|ごろ|頃|例年|未定|発表前", sp.get("dline") or ""): return "日程"
    md = lambda d: f"{int(d[5:7])}/{int(d[8:10])}"
    w = lambda d: "月火水木金土日"[datetime.date.fromisoformat(d).weekday()]
    nokori = [d for d in ds if d >= today]
    if len(ds) > 1 and not nokori: return "日程"
    if len(ds) > 1 and len(nokori) == 1: return f"{md(nokori[0])}（{w(nokori[0])}）"
    if len(ds) > 1 and len(nokori) <= 3: return "・".join(md(d) for d in nokori)
    if len(ds) > 3 and (datetime.date.fromisoformat(ds[-1]) - datetime.date.fromisoformat(ds[0])).days + 1 != len(ds): return "日程"
    if not n or n == s: return f"{md(s)}（{w(s)}）" if s >= today else "日程"
    if n < today: return "日程"
    if (datetime.date.fromisoformat(n) - datetime.date.fromisoformat(s)).days <= 31: return f"{md(s)}〜{md(n)}"
    return f"{md(n)}まで" if s <= today else f"{md(s)}から"


def jd(d):
    d = datetime.date.fromisoformat(d); return f"{d.month}月{d.day}日（{W[d.weekday()]}）"


src = open(os.path.join(S, "odekake.html"), encoding="utf-8").read()
yp = os.path.join(S, "kanto-yado-all.json")  # 11/21 街なかの宿も入れた版（1件ページだけ）
if not os.path.exists(yp): yp = os.path.join(S, "kanto-yado.json")
if not os.path.exists(yp): yp = os.path.join(R, "data", "kanto-yado.json")
Y = {}
if os.path.exists(yp):
    for k, v in json.load(open(yp, encoding="utf-8")).items():
        Y[re.sub(r"\s+", "", k)] = v.get("h", []) if isinstance(v, dict) else v

try: KAISAI = {re.sub(r"\s+", "", k): v for k, v in json.load(open(os.path.join(R, "data", "kaisaibi.json"), encoding="utf-8")).items() if isinstance(v, dict)}
except Exception: KAISAI = {}
PSD = {re.sub(r"\s+", "", x.get("title") or ""): x for x in json.load(open(os.path.join(R, "data", "page-spots.json"), encoding="utf-8"))["items"]}
spots, seen = [], set()
for m in re.finditer(r'<div class="card it"([^>]*)>(.*?)<svg class="arw"', src, re.S):
    a = {k: html.unescape(v) for k, v in re.findall(r'(data-[\w-]+)="([^"]*)"', m.group(1))}
    b = m.group(2); p = a.get("data-pref", "")
    if p not in FU: continue
    g = re.search(r'<a class="go" href="([^"]+)"[^>]*>(.*?)</a>', b, re.S)
    if not g: continue
    name = txt(g.group(2).replace("</span><span", "</span> <span")); key = re.sub(r"\s+", "", name)
    name = (PSD.get(key) or {}).get("title") or name   # 12/26 一覧の改行の区切りが半角の空きになっていた（「横浜人形の 家」）→ 元の題を使う
    st, en = a.get("data-s", ""), a.get("data-e", "")
    if en and en < TODAY or key in seen: continue
    seen.add(key)
    w = re.search(r'class="when">(.*?)</span>', b, re.S)
    mp = re.search(r'class="mp" href="([^"]+)"', b)
    q = urllib.parse.unquote(html.unescape(mp.group(1)).split("query=", 1)[1]) if mp else ""
    place = re.sub(r"\s*(東京|神奈川|埼玉|千葉|茨城|栃木|群馬)(都|県)?$", "", q).strip()
    _on = re.search(r"（([^（）]*のみ開館)）", txt(w.group(1)) if w else "")  # 11/9 夜#155：休館の曜日（例：木〜日・祝のみ開館）を1件ページと都県ページにも
    spots.append(dict(name=name, key=key, pref=p, st=st, en=en, url=html.unescape(g.group(1)), when=txt(w.group(1)) if w else "", opn=_on.group(1) if _on else "",
                      free="無料" in b[:600], q=q, place=place, id=hashlib.md5(key.encode()).hexdigest()[:8],
                      pc=re.search(r"--pc:(#[0-9A-Fa-f]{6})", m.group(1)).group(1) if "--pc:" in m.group(1) else "#A07E66"))


def head(title, desc, canon, ld, pc):
    return f"""<!doctype html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><meta name="description" content="{e(desc)}"><link rel="canonical" href="{canon}">
<meta property="og:type" content="article"><meta property="og:url" content="{canon}"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">
<meta name="twitter:card" content="summary"><link rel="apple-touch-icon" href="/assets/icon-180.png"><link rel="manifest" href="/manifest.webmanifest"><meta name="theme-color" content="#FFFFFF">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link href="https://fonts.googleapis.com/css2?family=Jost:wght@300..600&family=Shippori+Mincho:wght@500;600;700&family=Zen+Kaku+Gothic+New:wght@500;700&display=swap" rel="stylesheet">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False).replace("</", "<\\/")}</script><style>{CSS}</style>
<script src="/assets/night.js?v={VER['night.js']}"></script><script src="/assets/menu.js?v={VER['menu.js']}" defer></script><script src="/assets/v2sub.js?v={VER['v2sub.js']}" defer></script></head>
<body style="--pc:{pc}"><div class="wrap">"""


def card(o):
    d = (jd(o["st"]) + ("〜" + jd(o["en"]) if o["en"] and o["en"] != o["st"] else "")) if o["st"] else o["when"]
    if o.get("opn") and o["opn"] not in d: d += f"（{o['opn']}）"
    return f'<a class="fc" href="/o/{o["id"]}" style="border-left-color:{o["pc"]}"><small>{e(o["pref"])}{"｜" + e(o["place"]) if o["place"] else ""}{"｜無料" if o["free"] else ""}</small><b>{e(o["name"])}</b><span>{e(d)}</span></a>'


def prefnav(cur=""):
    return '<nav class="pn" aria-label="都県ごとに見る"><a href="/odekake">関東すべて</a>' + "".join(
        f'<a href="/odekake-{SLUG[q]}"{" aria-current=page" if q == cur else ""}>{q}</a>' for q in FU if any(o["pref"] == q for o in spots)) + "</nav>"


# 11/25 関西と同じ：イルミ（data/illumi.json）と紅葉（data/koyo.json）にも1件ページを作る。/illumination・/koyo・都県別のカードから1件ページへ行ける（shin_kanto.py の enrich が o を付ける）
for _f, _pc in (("illumi.json", "#B7862A"), ("koyo.json", "#C0532B")):
    try: _items = json.load(open(os.path.join(R, "data", _f), encoding="utf-8")).get("items", [])
    except Exception: _items = []
    for _x in _items:
        _nm = (_x.get("name") or "").strip(); _k = re.sub(r"\s+", "", _nm); _p = _x.get("pref")
        _st, _en = (_x.get("start") or "")[:10], (_x.get("end") or _x.get("start") or "")[:10]
        if not _nm or _p not in FU or not _st or not _en or _en < TODAY or _k in seen: continue
        seen.add(_k)
        _q = " ".join(v for v in (_x.get("venue") or "", _x.get("city") or "") if v).strip()
        spots.append(dict(name=_nm, key=_k, pref=_p, st=_st, en=_en, url=_x.get("url") or "", when="", opn="", free=bool(_x.get("free")) or (_x.get("fee") or "").startswith("無料"),
                          q=_q, place=_q, id=hashlib.md5(_k.encode()).hexdigest()[:8], pc=_pc))
        _mo = {k: v for k, v in (("time", _x.get("hours")), ("price", _x.get("fee"))) if v}
        if _mo and _k not in MORE: MORE[_k] = _mo
# 紅葉の名所（data/meisho.json・見ごろの時期だけの所）も1件ページに。日程は「見ごろは例年◯月◯旬〜◯旬」、終わりは見ごろの終わり
def _peak_end(t):
    mm = re.findall(r"(\d+)月(上旬|初旬|中旬|下旬|末)?", t or "")
    if not mm: return ""
    mo, k = int(mm[-1][0]), mm[-1][1]; y = D0.year + (1 if mo < 6 <= D0.month else -1 if mo >= 6 > D0.month else 0)  # 1/1 年が変わると、終わった秋の見頃が次の秋（2027-11）の予定に化けた → 1〜5月は、秋は去年の事
    if k in ("下旬", "末", ""): return (datetime.date(y + mo // 12, mo % 12 + 1, 1) - datetime.timedelta(days=1)).isoformat()
    return datetime.date(y, mo, 10 if k in ("上旬", "初旬") else 20).isoformat()
try: _ms = json.load(open(os.path.join(R, "data", "meisho.json"), encoding="utf-8")).get("items", [])
except Exception: _ms = []
for _x in _ms:
    _nm = (_x.get("name") or "").strip(); _k = re.sub(r"\s+", "", _nm); _p = _x.get("pref"); _en = _peak_end(_x.get("peak"))
    if not _nm or _p not in FU or not _en or _en < TODAY or _k in seen or not _x.get("url"): continue
    seen.add(_k)
    _q = " ".join(v for v in (_nm, _x.get("city") or "") if v)
    spots.append(dict(name=_nm, key=_k, pref=_p, st="", en=_en, url=_x["url"], when=f"見ごろは例年{_x['peak']}", opn="", free=(_x.get("fee") or "").startswith("無料"),
                      q=_q, place=_q, id=hashlib.md5(_k.encode()).hexdigest()[:8], pc="#C0532B"))
    _mo = {k: v for k, v in (("price", _x.get("fee")), ("note", (_x.get("note") or "").rstrip("。") + "。" if _x.get("note") else "")) if v}
    if _mo and _k not in MORE: MORE[_k] = _mo
_MMEMO = re.compile(r"未確認|要確認|未照合|不明|確認中|発表なし|未発表|情報なし|案内なし|記載なし|明記なし")   # 12/12 穴さがし：夜のメモ（「休み：個別休止日の発表なし」）は文ごと落とす
def _mmc(v):
    if not isinstance(v, str) or not _MMEMO.search(v): return v
    return "".join(s for s in re.split(r"(?<=。)", v) if s.strip() and not _MMEMO.search(s)).strip()
# 11/27 夜が公式で確かめた時間・料金・駐車場・注意（data/odekake_more.json・scripts/yoru_more.py で【夜 1件の中身】の関東の行から作る）を一番上に
try:
    for _nm, _r in json.load(open(os.path.join(R, "data", "odekake_more.json"), encoding="utf-8")).get("rows", {}).items():
        _k = re.sub(r"\s+", "", _nm); _m = dict(MORE.get(_k, {}))
        _m.update({k: _mmc(_r[k]) for k in ("time", "price", "park", "note", "links", "cal") if _r.get(k) and _mmc(_r[k])}); MORE[_k] = _m
except FileNotFoundError: pass
except Exception as _x: print("odekake_more.json を読めなかった", _x)
# 12/7 次の一歩（owner が貼った「買うまでの道」）：1件ページの最後に、その街を「わたしの街」にするボタンを1つ。トップの「わたしの街」と同じ tn_mine に入れる（関西と同じ）
try: _MINE = {t[0]: t[1] for t in json.load(open(os.path.join(S, "shin", "mine.json"), encoding="utf-8"))["tw"]}
except Exception: _MINE = {}
def nx1(*names):
    tw = next((n for n in names if n and n in _MINE), "")
    if not tw: return ""
    t, pf = e(tw), e(_MINE[tw])
    return (f'<section class="nx1"><h2>次の一歩</h2><a class="fc" href="/?f=nx1" data-n="{t}" data-p="{pf}" onclick="try{{localStorage.setItem(\'tn_mine\',JSON.stringify([this.dataset.n,this.dataset.p]));navigator.sendBeacon(\'/c\',JSON.stringify({{k:\'次の一歩：わたしの街\'}}))}}catch(x){{}}">'
            f'<small>わたしの街</small><b>{t}を「わたしの街」にする</b><span>トップに{t}の新しいお店・閉まるお店・おでかけが毎日出ます。</span></a></section>')
os.makedirs(os.path.join(S, "o"), exist_ok=True)
# 12/5 同じ紹介文（県の観光サイトのまとめページ等）が何枚にも出ると同じ文の量産になる→2か所以上で同じ文は使わない
from collections import Counter as _Cn
_OGN = _Cn(((_OGP.get(_s["url"]) or {}).get("desc") or "")[:60] for _s in spots)
json.dump([{"u": sp["url"]} for sp in spots if (sp.get("url") or "").startswith("http")], open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data/odekake_urls.json"), "w", encoding="utf-8"), ensure_ascii=False)
# 11/25 夜（関西と同じ）：終わった催しの1件ページを消すと、保存や検索から来た人が説明なしに一覧へ飛ばされていた
# → 終わった物は「終わりました」の札を付けて90日残す（検索には出さない noindex）。開催中の物はこのあと作り直す
_live = {sp["id"] for sp in spots}
_byid = {sp["id"]: sp for sp in spots}


def _fresh(t):
    """11/27 関西と同じ：残した「終わりました」のページの「ほかのおでかけ」を、毎回いまの日程に書き直す（一覧に無い物は外す）"""
    if 'data-ended=' in t: t = re.sub(r'<a [^>]*href="https://calendar\.google\.com/[^"]*"[^>]*>[^<]*</a>', '', t)  # 12/26 終わった催しに「12/25までをカレンダーに入れる」が残っていた
    t = re.sub(r"駐車場はなしです", "駐車場はありません", re.sub(r"駐車場は(?:駐車場)?ありです", "駐車場があります", t))  # 12/26 作り直さない終わったページに前の言い方が残っていた
    return re.sub(r'<a class="fc" href="/o/([0-9a-f]+)"[^>]*>(?:(?!</a>).)*</a>', lambda m: card(_byid[m.group(1)]) if m.group(1) in _byid else "", t, flags=re.S)
# 12/22 夜の見回り：一覧から外した催し（延期・申込み終了）のページが作り直されず、「あと14日ではじまります」のまま残っていた（ノルンみなかみ）
# → 終わりの日がまだ先でも、一覧に無い物は「いまの一覧から外れています」と出し、日数の数え下げと検索用の Event を消す。理由が分かる物は data/hazure.json に {"id": "文"}。一覧に戻れば作り直されて消える
try: _HZW = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data/hazure.json"), encoding="utf-8"))
except Exception: _HZW = {}


def _hazure(t, i, en):
    w = _HZW.get(i) or "日程の変更や申込みの終わりなどで外れることがあります。行く前に、公式ページで日程を確かめてください。"
    bn = f'<p class="lead" data-hazure="{TODAY}" data-hz-end="{en}"><b>{"このページは前の案内です。" if w[0] == "→" else "このおでかけは、いまの一覧から外れています。"}</b>{w.lstrip("→")}</p>'
    if 'data-hazure="' in t:
        t = re.sub(r'<p class="lead" data-hazure="([^"]*)"[^>]*>.*?</p>', lambda m: bn.replace(f'data-hazure="{TODAY}"', f'data-hazure="{m.group(1)}"'), t, count=1, flags=re.S)
        return _fresh(t)
    if '<div class="big">' not in t: return t
    t = t.replace('<div class="big">', bn + '<div class="big">', 1)
    t = re.sub(r'(<span>)いまは(</span><b[^>]*>)[^<]*(</b>)', r'\1いま\2公式ページで確認\3', t, count=1)
    t = t.replace("まで開かれます。", "までの予定と案内されていました。").replace("に開かれます。", "の予定と案内されていました。")
    t = re.sub(r'<script type="application/ld\+json">.*?</script>', '', t, flags=re.S)
    if 'name="robots"' not in t: t = t.replace('</title>', '</title><meta name="robots" content="noindex,follow">', 1)
    return _fresh(t)
def _hz_new(f):
    t = open(f, encoding="utf-8", errors="ignore").read(); m = re.search(r'"endDate": "([0-9-]{10})"', t)
    return bool(m and m.group(1) >= TODAY and 'data-ended="' not in t and 'data-hazure="' not in t)
# 一度に60枚を超えたら、催しの表の読み込みが欠けた回とみて付けない（全部のページに札が付くのを防ぐ）
_HZ_OK = sum(_hz_new(f) for f in glob.glob(os.path.join(S, "o", "*.html")) if os.path.basename(f)[:-5] not in _live) <= 60
if not _HZ_OK: print("!! 一覧から外れたページが60枚超 → 札を付けない（催しの表が欠けていないか見る）")
for f in glob.glob(os.path.join(S, "o", "*.html")):
    _id = os.path.basename(f)[:-5]
    if _id in _live: os.remove(f); continue
    try: _t = open(f, encoding="utf-8").read()
    except Exception: os.remove(f); continue
    # 12/22 新しい形に直した後のページは、shin_kanto.py が site/kyu/o/ の前の形から作り直す＝ここで付けた札（終わりました・外れています）が消えていた → 前の形に付けて置く
    _kf = os.path.join(S, "kyu", "o", _id + ".html")
    if ("/shin/shin.css" in _t or '<div class="big">' not in _t) and os.path.exists(_kf):
        _t = open(_kf, encoding="utf-8").read(); open(f, "w", encoding="utf-8").write(_t)
    _m = re.search(r'data-ended="(\d{4}-\d\d-\d\d)"', _t)
    if _m:
        if (D0 - datetime.date.fromisoformat(_m.group(1))).days > 90: os.remove(f); continue
        _t2 = _fresh(_t)
        if _t2 != _t: open(f, "w", encoding="utf-8").write(_t2)
        continue
    # 12/3 夜の見回り：橿原神宮 初詣（12/31〜1/7）が一覧から外れた日に「終わりました」になっていた → 日程の終わりがまだ先なら札を付けない
    _ed = re.search(r'"endDate": "(\d{4}-\d\d-\d\d)"', _t) or re.search(r'data-hz-end="(\d{4}-\d\d-\d\d)"', _t)
    if _ed and _ed.group(1) >= TODAY:
        if not _HZ_OK: continue
        _t2 = _hazure(_t, _id, _ed.group(1))
        if _t2 != _t: open(f, "w", encoding="utf-8").write(_t2)
        continue
    _t = re.sub(r'<p class="lead" data-hazure="[^"]*"[^>]*>.*?</p>', "", _t, count=1, flags=re.S)
    _span = re.search(r'<span>日程</span><b>(.*?)</b>', _t)
    _back = re.search(r'<a [^>]*href="(/odekake-[a-z]+)"[^>]*>([^<]*おでかけリスト)へ?</a>', _t)
    _bn = (f'<p class="lead" data-ended="{TODAY}"><b>このおでかけは終わりました。</b>' + (f'（日程は {_span.group(1)}）' if _span else '') +
           (f'いま行けるおでかけは <a href="{_back.group(1)}">{_back.group(2)}</a> から。' if _back else 'いま行けるおでかけは <a href="/odekake">関東おでかけリスト</a> から。') + '</p>')
    if '<div class="big">' not in _t: os.remove(f); continue
    _t = _t.replace('<div class="big">', _bn + '<div class="big">', 1)
    _t = re.sub(r'(<span>いまは</span><b[^>]*>)[^<]*(</b>)', r'\1終わりました\2', _t, count=1)
    _t = re.sub(r'<a class="g" href="[^"]*" target="_blank" rel="(?:nofollow )?noopener sponsored">[^<]*</a>', '', _t)
    _t = _t.replace("まで開かれます。", "まで開かれました。").replace("に開かれます。", "に開かれました。")
    _t = re.sub(r'<script type="application/ld\+json">.*?</script>', '', _t, flags=re.S)
    if 'name="robots"' not in _t: _t = _t.replace('</title>', '</title><meta name="robots" content="noindex,follow">', 1)
    open(f, "w", encoding="utf-8").write(_fresh(_t))
# 12/4 1件ページを「その催しだけの中身」に（Google 11月のコアアップデートで、同じ型の薄いページが検索からほぼ消えた）。
# 足すのはデータにある事実だけ：集めた時の紹介の文（data/page-spots.json の note・時間や料金でない所）・駅やバスの案内・同じ市区町村で同じ時期のおでかけ・街のページ・よくある質問。無い欄は出さない。
_NGW = []
try: _NGW = [re.compile(a) for a, _ in json.load(open(os.path.join(R, "scripts", "ngwords.json"), encoding="utf-8"))["words"]]
except Exception: pass
def ng_ok(t): return not any(r.search(t) for r in _NGW)
_ACC = re.compile(r"(駅|バス停|インター|IC(?![A-Za-z])).{0,14}(徒歩|歩いて|\d+分|直結|下車|すぐ)|シャトルバス|無料バス|臨時バス|送迎バス|路線バス")
_MEMO = re.compile(r"しない|混同|分ける|一律|ではない|別企画|確認|と異なる|要注意|注意|扱い|書かない|載せない|入れない|判断|不明|未定|だけ見")
def _segs(note):
    for sg in [x.strip() for x in (note or "").split("。") if x.strip()]:
        sg = re.sub(r"^[^｜]{1,14}｜", "", sg)
        for c in _chunks(sg): yield c
def intro_of(sp):
    """紹介の文：時間・料金・休み・駐車場・行き方でない、催しの中身を書いた所だけ"""
    note = (PSD.get(sp["key"]) or {}).get("note", "")
    out = []
    for c in _segs(note):
        if c.count("（") + c.count("(") != c.count("）") + c.count(")") or re.search(r"\d{1,2}/\d{1,2}|休|営業|日別|予約", c): continue
        if len(c) < 8 or _MEMO.search(c) or _TM.search(c) or _PR.search(c) or _NT.search(c) or _ACC.search(c) or c.startswith("駐車場") or "公式" in c or re.match(r"^\d{1,2}/\d{1,2}", c): continue
        if c in sp["name"] or c in (sp["place"] or "") or (sp["place"] and sp["place"].split(" ")[0] in c and len(c) < len(sp["place"]) + 4): continue
        if c not in out: out.append(c)
    t = "。".join(out[:3]).strip("、。 ")
    return t + "。" if len(t) >= 12 and ng_ok(t) else ""
_KIRE = re.compile(r"(が|は|を|に|の|と|で|も|から|ので|出発を)$")
def _segs_bun(note):
    """_segs と同じ切り方で、切った所と元の文を組で返す"""
    return [(c, sg) for sg in (re.sub(r"^[^｜]{1,14}｜", "", x.strip()) for x in (note or "").split("。") if x.strip()) for c in _chunks(sg)]
def access_of(sp, mo):
    """行き方：駅・バス・シャトルの案内（集めた時の文と、公式で確かめた文から）"""
    out = []
    for c, sg in _segs_bun((PSD.get(sp["key"]) or {}).get("note", "")) + _segs_bun(mo.get("note", "")):
        c = re.sub(r"^休み：", "", c)
        if _KIRE.search(c):   # 12/26 「駅から歩いて5分ほどで。」と文の途中で切れていた → その文を丸ごと使う。長い・料金や予約が混じる文は出さない
            if not _ACC.search(c) or c == sg or _KIRE.search(sg) or len(sg) > 120 or re.search(r"予約|乗車駅|発車", sg) or _MEMO.search(sg) or _YEN.search(sg): continue
            if sg not in out: out.append(sg)
            continue
        if _ACC.search(c) and not re.search(r"予約|乗車駅|発車", c) and not _MEMO.search(c) and not _YEN.search(c) and len(c) <= 60 and c not in out: out.append(c)
    out = [c for i, c in enumerate(out) if not any(c != d and c in d for d in out)]
    t = "。".join(out[:3]).strip("、。 ")
    return t + "。" if t and ng_ok(t) else ""
_MACHI = None
MNUM = {}
def machi_of(city):
    global _MACHI
    if _MACHI is None:
        _MACHI = {}
        for f in glob.glob(os.path.join(S, "machi", "*.html")):
            try:
                h = open(f, encoding="utf-8").read(3000)
                m = re.search(r"<title>([^<｜|]*?)の地価", h)
            except Exception: m = None
            if m:
                _MACHI[m.group(1)] = "/machi/" + os.path.basename(f)[:-5]
                # 12/4 「この街の数字」：街のページの説明文にある数字（令和8年地価公示・人口）だけをそのまま使う（関西と同じ）
                _de = html.unescape((re.search(r'<meta name="description" content="([^"]*)"', h) or [None, ""])[1])
                _a = re.search(r"住宅地の地価は、(令和\d+年地価公示（[^）]*）)で前の年から([+\-−±]?[\d.]+%)", _de)
                _b = re.search(r"人口([\d,]+人)（5年で([+\-−±]?[\d.]+%)）", _de)
                MNUM[m.group(1)] = ((f"{m.group(1)}の住宅地の地価は、{_a.group(1)}で前の年から{_a.group(2)}。" if _a else "")
                                    + (f"人口は{_b.group(1)}（5年で{_b.group(2)}）。" if _b else ""))
    ks = [k for k in _MACHI if city and (city.startswith(k) or k.startswith(city))]
    if not ks: return "", ""
    k = max(ks, key=len)
    return k, _MACHI[k]
def time_only(t, st, en):
    """12/23 「時間」の欄の頭に、日程の欄と同じ期間（「12/5～2027/1/29 17:00～21:00」）が二重に出ていた約90枚 → 期間が日程と同じ時だけ外す。違う期間（会期の一部だけの時刻）は残す"""
    D = r"(?:20\d\d[/年])?(\d{1,2})[/月](\d{1,2})日?(?:[（(][^）)]*[）)])?"
    m = re.match(rf"(?:{D}\s*[〜～]\s*)?{D}(まで)?[、,\s]+(?=\S)", t or "")
    if not m or not (m.group(1) or m.group(5)): return t
    md = lambda d: (int(d[5:7]), int(d[8:10])) if re.fullmatch(r"\d{4}-\d\d-\d\d", d or "") else None
    if md(en) != (int(m.group(3)), int(m.group(4))) or (m.group(1) and md(st) != (int(m.group(1)), int(m.group(2)))): return t
    return t[m.end():]
def city_of(sp):
    m = re.search(r"\s+(?:" + re.escape(FU[sp["pref"]]) + r")?(\S+[市区町村])$", sp["place"] or "")
    return m.group(1) if m else (adr_of(sp) or ("", note_city(sp)))[1]
def adr_of(sp):
    """「玉光神社 東京都三鷹市井の頭4-11-1」→ (玉光神社, 三鷹市, 井の頭4-11-1)。市区町村の名は街の表（mine.json）にある物だけ"""
    m = re.match(r"(.+?)\s+" + re.escape(FU[sp["pref"]]) + r"((?:[^\s市区町村]{1,4}郡)?)(\S+)$", sp["place"] or "")
    if not m: return None
    c = max((x for x in _MINE if m.group(3).startswith(x)), key=len, default="")
    if not c: return None
    r = re.match(re.escape(c) + (r"(\S{1,4}?区)?" if c.endswith("市") else r"()") + r"(.*)$", m.group(3))
    return m.group(1).strip(), c + (r.group(1) or ""), r.group(2)
def note_city(sp):
    """場所の欄に市区町村が無い催し（六本木ヒルズ・大山千枚田など約220件）は、紹介文の頭の「港区｜」から取る。2つ以上の街にまたがる物は取らない"""
    m = re.match(r"([^｜・〜、\s]{1,8}[市区町村])｜", (PSD.get(sp["key"]) or {}).get("note") or "")
    return m.group(1) if m and (not _MINE or any(m.group(1).startswith(x) for x in _MINE)) else ""
def overlap(a, b):
    """日程が重なるか（日の分からない物は外す）"""
    if not (a["st"] and b["st"]): return False
    lo, hi = max(a["st"], b["st"], TODAY), min(a["en"] or a["st"], b["en"] or b["st"])
    if not (a["st"] <= (b["en"] or b["st"]) and b["st"] <= (a["en"] or a["st"])): return False
    _k = lambda x: KAISAI.get(re.sub(r"\s+", "", x["name"]))
    return lo > hi or KY.tomo(_k(a), _k(b), lo, hi)
# 12/4 夜の回：同じ催しが2枚（重複 → 正）。2枚目は正のページへ canonical・サイトマップに入れない（関西 odekake_spot.py の SAME と同じ）
SAME = {"79738df2": "a0f2dbd3", "69f9a5a0": "d5a37c41", "55a85516": "3861d926"}  # 上野スカイブリッジ・古代蓮の里
urls = []
# 11/23 夜の見回り（関西と同じ）：料金・年齢の言葉（「小学生以下は無料」など）は場所に使わない
for _o in spots:
    if re.search(r"無料|有料|\d+円|以下|以上|\d+歳|料金|入場", _o.get("place") or ""): _o["place"] = ""
for sp in spots:
    p, fu, nm, pc = sp["pref"], FU[sp["pref"]], sp["name"], sp["pc"]; yr = (sp["st"] or TODAY)[:4]
    when = (jd(sp["st"]) + ("〜" + jd(sp["en"]) if sp["en"] and sp["en"] != sp["st"] else "")) if sp["st"] else sp["when"] or "公式ページで"
    if sp.get("opn") and sp["opn"] not in when: when += f"（{sp['opn']}）"
    stat = ""
    if sp["st"] and sp["st"] > TODAY: stat = f"あと{(datetime.date.fromisoformat(sp['st']) - D0).days}日ではじまります"
    elif sp["en"]:
        left = (datetime.date.fromisoformat(sp["en"]) - D0).days; stat = "きょうまで" if left == 0 else f"開催中・あと{left}日"
    elif sp["st"]: stat = "開催中"
    if not sp["st"] and sp.get("when", "").startswith("見ごろは例年"): stat = "見ごろの時期（例年）"  # 11/25 紅葉の名所は催しではないので「開催中」と言わない
    # 11/24 夜の見回り（関西）：祝日の翌日（振替）で休館の館が「開催中」だった → data/page-spots.json の days（wd:…h）と文の休館日で「きょうは休館」
    _ps = PSD.get(sp["key"])
    if _ps and sp["en"] and stat.startswith("開催中"):
        _y0, _m0 = int((sp["st"] or TODAY)[:4]), int((sp["st"] or TODAY)[5:7])
        _why = KY.shut(_ps.get("days"), _ps.get("cl"), D0, KY.cl_from_text((_ps.get("opennote") or "") + " " + (_ps.get("when") or ""), lambda mo: _y0 + (1 if mo < _m0 else 0)))
        if _why: stat = {"休館日": "きょうは休館日", "休みの日": "きょうはお休み"}.get(_why, "きょうは" + _why) + f"・あと{left}日"
        # 11/24 夜（関西と同じ）：開く日だけの催しは、休みの日に「次は◯月◯日」
        _dl = sorted(d for d in (_ps.get("days") or "").split(",") if re.fullmatch(r"\d{4}-\d\d-\d\d", d) and d >= TODAY)
        if _why == "休みの日" and _dl and _dl[0] > TODAY: stat = "きょうはお休み・次は " + ("あした " if (datetime.date.fromisoformat(_dl[0]) - D0).days == 1 else "") + jd(_dl[0])
    if sp["st"] and sp["en"] and sp["st"] <= TODAY:   # 12/22 開催日の表（kaisaibi.json）で、きょう休みなら次に開く日を出す（関西と同じ）
        _t = KY.tsugi(KAISAI.get(re.sub(r"\s+", "", nm)), D0, sp["en"])
        if _t: stat = "きょうはお休み・次は " + ("あした " if (_t - D0).days == 1 else "") + jd(_t.isoformat())
    # 11/20 「千葉県のマザー牧場 千葉県富津市」のように県名が2回出ていた → 「千葉県富津市のマザー牧場」
    _pl = sp["place"]; _ct = _ad = ""
    _mm = re.search(r"\s+(?:" + re.escape(fu) + r")?(\S+[市区町村])$", _pl)
    if _mm: _ct, _pl = _mm.group(1), _pl[:_mm.start()].strip()
    elif adr_of(sp): _pl, _ct, _ad = adr_of(sp)
    elif _pl and re.sub(r"[市区町村]$", "", note_city(sp)) not in _pl: _ct = note_city(sp)   # 12/23 「東京都の六本木ヒルズ」→「東京都港区の六本木ヒルズ」
    where = fu + (_pl if _ct and _pl.startswith(_ct) else _ct + ("の" + _pl if _pl else ""))  # 1/3 「常陸太田市の常陸太田市内の各所」
    _ds = [d for d in ((_ps or {}).get("days") or "").split(",") if re.fullmatch(r"\d{4}-\d\d-\d\d", d)]
    if not _ds: _ds = sorted((KAISAI.get(re.sub(r"\s+", "", nm)) or {}).get("days") or [])   # 12/23 開催日の表の日付も使う（関西と同じ・4日だけの催しを「12/23〜1/28」と書いていた）
    # 12/23 終わりの日が「5月中旬」「未発表」の催しに、仮の日付で「2/28まで・あと67日」・カレンダーの最終日を出していた → 分からない終わりは分からないと書く
    _mt = re.search(r"〜\s*(?:((?:\d+月)[上中下]旬|\d+月末)|（?(終わりの日は未発表)）?)$", (_ps or {}).get("when") or "") if sp["st"] else None
    if _mt:
        when = jd(sp["st"]) + "〜" + (_mt.group(1) or "（終わりの日は未発表）")
        stat = re.sub(r"・あと\d+日$", "", stat)
    if 1 < len(_ds) <= 8 and _ds[0] == sp["st"] and _ds[-1] == sp["en"]: when = "・".join(jd(d) for d in _ds)   # 12/22 5日だけの教室を、日程と質問の答えで「1/3〜1/31」と書いていた（関西と同じ形に）
    lead = f"{nm}は、{where}で" + (f"、{'・'.join(jd(d) for d in _ds)}の{len(_ds)}日だけ開かれます。" if 1 < len(_ds) <= 8 and _ds[0] == sp["st"] and _ds[-1] == sp["en"] else (f"、{jd(sp['st'])}から{_mt.group(1)}まで開かれます。" if _mt.group(1) else f"、{jd(sp['st'])}から開かれています。") if _mt else f"、{jd(sp['st'])}から{jd(sp['en'])}まで開かれます。" if sp["st"] and sp["en"] and sp["en"] != sp["st"] else (f"、{jd(sp['st'])}に開かれます。" if sp["st"] else "楽しめます。"))
    if not sp["st"] and sp.get("when", "").startswith("見ごろは例年"): lead = lead.replace("で楽しめます。", "で紅葉が楽しめます。") + sp["when"] + "です（年によって変わります）。"
    if sp["free"]: lead += "入場は無料です。"
    mo = MORE.get(sp["key"], {})
    if sp["free"] and mo.get("price") and not _YEN.search(mo["price"]): mo = {k: v for k, v in mo.items() if k != "price"}  # 「入場無料」だけなら上の「入場：無料」で分かる
    if mo.get("time"): mo = {**mo, "time": time_only(KY.sugi(mo["time"]), sp["st"], sp["en"])}
    if mo.get("time") and not jikan_ok(mo["time"]): mo = {k: v for k, v in mo.items() if k != "time"}
    has = [x for x, k in (("時間", "time"), ("料金", "price"), ("駐車場", "park")) if mo.get(k)]
    has = has[:1] + DAI_KOTOBA.get(re.sub(r"\s+", "", nm), []) + has[1:]
    if mo.get("time"): lead += iu('時間', mo['time'])
    if mo.get("price"): lead += iu('料金', mo['price'])
    if mo.get("park"): lead += KY.park_bun(mo["park"])
    if mo.get("note"): mo["note"] = _memo_clean(mo["note"])
    if mo.get("note"): lead += mo["note"]
    title = f"{nm if re.search(r'20[23]\d', nm) else nm + " " + yr}｜{dai_hi(sp, _ds, TODAY, bool(_mt))}・{'・'.join(has) + '・' if has else ''}場所{'' if len(has) > 1 else ('・入場無料' if sp['free'] else '・アクセス')}（{fu}{city_of(sp)}）｜LIFE NOTE"
    desc = f"{nm}（{where}）の{yr}年の日程は{when}。{'入場無料。' if sp['free'] else ''}{(midashi('時間', mo['time']) + '。') if mo.get('time') else ''}{(midashi('料金', mo['price']) + '。') if mo.get('price') else ''}公式ページ、地図、近くの宿をまとめました。{UPD}確認。"
    canon = f"{BASE}/o/{SAME.get(sp['id'], sp['id'])}"
    ev = {"@type": "Event", "name": nm, "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode", "eventStatus": "https://schema.org/EventScheduled",
          "location": {"@type": "Place", "name": sp["place"] or fu, "address": {"@type": "PostalAddress", "addressRegion": fu, **({"addressLocality": city_of(sp)} if city_of(sp) else {}), "addressCountry": "JP"}}, "url": sp["url"]}
    if sp["st"]: ev["startDate"] = sp["st"]
    if sp["en"] and not _mt: ev["endDate"] = sp["en"]
    if sp["free"]: ev["isAccessibleForFree"] = True
    bc = {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "関東おでかけリスト", "item": BASE + "/odekake"},
        {"@type": "ListItem", "position": 2, "name": f"{p}おでかけリスト", "item": f"{BASE}/odekake-{SLUG[p]}"},
        {"@type": "ListItem", "position": 3, "name": nm, "item": canon}]}
    big = f'<div class="w"><span>日程</span><b>{e(when)}</b></div>'
    # 11/9 全文点検：「いまは／公式ページで」は意味が通らない → 開催の状態が分かる時だけ出す
    if stat: big += f'<div><span>いまは</span><b style="color:{pc};font-size:15px;font-family:\'Zen Kaku Gothic New\';font-weight:700">{e(stat)}</b></div>'
    # 11/20 料金が分かる時は「入場：公式で確認」を出さない（下の「料金」の行で分かる）。関西と同じ
    if sp["free"] or (not mo.get("price") and FUYOU.search(mo.get("note", ""))): big += f'<div><span>入場</span><b style="color:#2B2622;font-size:15px;font-family:\'Zen Kaku Gothic New\';font-weight:700">{"無料" if sp["free"] else ("申し込みは不要（料金は公式で確認）" if FUYOU.search(mo.get("note", "")) else "公式で確認")}</b></div>'
    # 12/17 夜の提案（687/688/694/698）：「時間」「料金」の1つの欄に、最終入場・受付・予約・申込が混ざって読みにくかった → 区切りごとに別の欄へ（文はそのまま・並べ替えるだけ）
    def _wake(t, rx):
        seg, cur, dep = [], "", 0   # かっこの中では切らない（「（開場17:00、最終入場21:30）」）
        for ch in (t or ""):
            dep += ch in "（(" ; dep -= ch in "）)"
            if dep <= 0 and ch in "、／":
                seg.append(cur.strip()); cur = ""; dep = 0
            else:
                cur += ch
        seg = [x for x in seg + [cur.strip()] if x]
        if len(seg) < 2: return t, ""
        a_ = [x for x in seg if not re.match(rx, x)]; b_ = [x for x in seg if re.match(rx, x)]
        return ("、".join(a_), "、".join(b_)) if a_ and b_ else (t, "")
    _rows = []
    _t, _t2 = _wake(mo.get("time"), r"(最終|受付|入場は|入館は|入園は)")
    _pr, _pr2 = _wake(mo.get("price"), r"(要予約|予約|事前予約|申込|申し込み|整理券|抽選|先着)")
    for lb, v in (("時間", _t), ("最終・受付", _t2), ("料金", _pr), ("予約・申込", _pr2), ("申し込み", KY.mosu_bun(nm, D0)), ("休み", KY.yasumi_bun(KAISAI.get(re.sub(r"\s+", "", nm)), D0, sp["st"], sp["en"]) if sp["st"] and re.fullmatch(r"\d{4}-\d\d-\d\d", sp["en"] or "") and sp["en"] >= TODAY else ""), ("駐車場", mo.get("park"))):
        if v: big += f'<div class="w"><span>{lb}</span><b style="font-size:15px;font-family:\'Zen Kaku Gothic New\';font-weight:700;line-height:1.7">{e(v)}</b></div>'
    big += f'<div class="w"><span>場所</span><b>{e(where + (f"（{_ad}）" if _ad else ""))}</b></div>'
    act = f'<a class="o" href="{e(sp["url"])}" target="_blank" rel="noopener">公式ページで最新の情報を見る</a>'  # 1/2 ボタンは表のすぐ下（前は地図と文の下＝2画面下で、押された数がほぼ0だった）
    for _lb, _u in mo.get("links", []): act += f'<a class="g" href="{e(_u)}" target="_blank" rel="noopener">{e(_lb)}</a>'  # 11/27 夜の文書：秩父夜祭の市の案内・臨時電車など
    if sp["q"] and not re.search(r"内\d+か所", sp["q"]): act += f'<a class="g" href="https://www.google.com/maps/search/?api=1&amp;query={e(urllib.parse.quote(sp["q"]))}" target="_blank" rel="noopener">地図で場所を見る</a>'
    # 11/27 関西と同じ「カレンダーに入れる」（3日までは行く日・長い催しは終わる日。日付が公式で決まっている物だけ・広告ではない）
    if re.fullmatch(r"\d{4}-\d\d-\d\d", sp["st"] or "") and re.fullmatch(r"\d{4}-\d\d-\d\d", sp["en"] or "") and sp["en"] >= TODAY:
        _s, _e = datetime.date.fromisoformat(sp["st"]), datetime.date.fromisoformat(sp["en"])
        _short = (_e - _s).days <= 2
        _a, _b = ((max(_s, D0), _e) if _short else (_e, _e))
        _cu = ("https://calendar.google.com/calendar/render?action=TEMPLATE&text=" + urllib.parse.quote(nm if _short else f"{nm}（きょうまで）")
               + f"&dates={_a:%Y%m%d}/{(_b + datetime.timedelta(days=1)):%Y%m%d}&ctz=Asia%2FTokyo"
               + ("&location=" + urllib.parse.quote(sp["q"]) if sp["q"] else "") + "&details=" + urllib.parse.quote(f"公式ページ：{sp['url']}\nLIFE NOTE：https://kanto.townnote.app/o/{sp['id']}"))
        if not mo.get("cal") and not _mt: act += f'<a class="g" href="{e(_cu)}" target="_blank" rel="noopener" data-k="1件｜カレンダー">{"行く日をカレンダーに入れる" if _short else f"{_e.month}/{_e.day}までをカレンダーに入れる"}</a>'
    # 12/18 会場ごとに最終日が違う催し（足立 光の祭典：公園12/25・駅前1/11）は odekake_more の cal＝[[会場, 最終日, 地図の言葉, "17:00-21:00"]] で会場ごとに出す
    for _vn, _ve, _vq, _vt in (mo.get("cal") or []):
        if _ve < TODAY: continue
        _d = datetime.date.fromisoformat(_ve); _h1, _h2 = _vt.split("-")
        _cu = ("https://calendar.google.com/calendar/render?action=TEMPLATE&text=" + urllib.parse.quote(f"{nm}（{_vn}・最終日）")
               + f"&dates={_d:%Y%m%d}T{_h1.replace(':','')}00/{_d:%Y%m%d}T{_h2.replace(':','')}00&ctz=Asia%2FTokyo&location=" + urllib.parse.quote(_vq)
               + "&details=" + urllib.parse.quote(f"{_vn}は{_d.month}/{_d.day}まで・{_h1}〜{_h2}\n公式ページ：{sp['url']}\nLIFE NOTE：https://kanto.townnote.app/o/{sp['id']}"))
        act += f'<a class="g" href="{e(_cu)}" target="_blank" rel="noopener" data-k="1件｜カレンダー">{e(_vn)}（{_d.month}/{_d.day}まで）をカレンダーに入れる</a>'
    yh, ads = "", False
    if Y.get(sp["key"]):
        ads = True
        li = "".join(f'<li><a href="{e(h["u"])}" target="_blank" rel="nofollow noopener sponsored">{e(h["n"])}<span>{"すぐそば" if h.get("km", 1) < 0.1 else str(h.get("km")) + "km"}{"・★" + str(h["r"]) if h.get("r") else ""}{"・" + format(int(h["min"]), ",") + "円〜" if h.get("min") else ""}</span></a></li>' for h in Y[sp["key"]][:3])
        yh = f'<h2>近くの宿</h2><p class="cap">楽天トラベルの評価の高い宿を、ここからの近さで選びました（PR）</p><ul class="yl">{li}</ul>'
    sh = sakuhin.botan(nm)  # 12/28 人気の作品の催しに、作品の漫画などを楽天でさがす広告ボタンを1つ（1/2 下の段から公式ボタンの並びへ）
    near = [o for o in spots if o is not sp and o["pref"] == p][:6]
    lbl = sp["place"].split(" ")[0] if sp["place"] else nm
    if len(lbl) >= 16: lbl = re.split(r"[・、（(]|\s+(?:本館|新館)?\d+階", lbl)[0]  # 長い名前は最初の会場だけ
    lbl = lbl if 2 < len(lbl) < 16 else nm
    try:
        msvg = spot_map.render(p, sp["q"], "", lbl) if sp["q"] else ""
    except Exception:
        msvg = ""
    mapd = f'<div class="tmap">{msvg}<p>{e(lbl)}の場所（{e(fu)}）</p></div>' if msvg and "<circle" in msvg else ""
    # 12/4 その催しだけの中身
    _city = city_of(sp)
    intro = intro_of(sp)
    acc = access_of(sp, mo)
    same = [o for o in spots if o is not sp and o["pref"] == p and _city and city_of(o) == _city and overlap(sp, o)][:6]
    _sid = {o["id"] for o in same}
    mk, mu = machi_of(_city)
    faq = [(f"{nm}はいつ開かれますか？" if sp["st"] else f"{nm}はいつ行けばいいですか？", f"{when}です。" if sp["st"] else f"{when}です（年によって変わります）。"),
           (f"{nm}の場所はどこですか？", f"{where}です。")]
    if sp["free"]: faq.append((f"{nm}の入場料は？", "入場は無料です。" + (f"ほかに、{mo['price'].rstrip('。')}。" if mo.get("price") else "")))
    elif mo.get("price"): faq.append((f"{nm}の料金は？", iu('', mo['price'])))
    if mo.get("time"): faq.append((f"{nm}の時間は？", iu('', mo['time'])))
    if mo.get("park"): faq.append((f"{nm}に駐車場はありますか？", KY.park_bun(mo["park"])))
    faq = [(q_, a_) for q_, a_ in faq if ng_ok(q_ + a_)]
    xs = ""
    if intro: xs += f'<h2>どんなおでかけ？</h2><p class="lead">{e(intro)}</p><p class="cap">集めた時に公式ページで確かめた内容です。</p>'
    if acc:
        xs += (f'<h2>行き方</h2><p class="lead">{e(acc)}</p>'
               + (f'<div class="act"><a class="g" href="https://www.google.com/maps/dir/?api=1&amp;destination={e(urllib.parse.quote(sp["q"]))}" target="_blank" rel="noopener" data-k="1件｜行き方">いる場所からの道順を地図アプリで見る</a></div>' if sp["q"] else ""))
    xs2 = ""
    if same: xs2 += f'<h2>{e(_city)}で同じ時期のおでかけ</h2><p class="cap">{e(nm)}と日程が重なる、同じ{e(_city)}のおでかけです。</p>' + "".join(card(o) for o in same)
    # 12/4 この街の数字（街のページの数字をそのまま・1〜2行。関西と同じ）。数字はその催しの市区町村の街のページの時だけ。無い時はリンクだけ
    mn = MNUM.get(mk, "") if mk and _city and _city.startswith(mk) else ""
    if mn: xs2 += f'<h2>この街の数字</h2><p class="cap">{e(mn)}（国の地価公示などの公式の数字）</p><a class="back" href="{mu}" data-k="1件｜この街の数字">{e(mk)}の家と土地の相場を見る</a>'
    elif mu: xs2 += f'<a class="back" href="{mu}" data-k="1件｜この街の相場">{e(mk)}の家と土地の相場を見る</a>'
    if len(faq) >= 2: xs2 += '<h2>よくある質問</h2>' + "".join(f'<p class="lead"><b>{e(q_)}</b><br>{e(a_)}</p>' for q_, a_ in faq)
    near = [o for o in spots if o is not sp and o["pref"] == p and o["id"] not in _sid][:6]
    graph = [ev, bc] + ([{"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q_, "acceptedAnswer": {"@type": "Answer", "text": a_}} for q_, a_ in faq]}] if len(faq) >= 2 else [])
    _o = _OGP.get(sp["url"]) or {}
    _oi = _og_intro(_o.get("desc", ""), nm)
    if _hi_chigau(_o.get("desc") or "", sp["st"], sp["en"]): _oi = ""
    if _OGN.get((_o.get("desc") or "")[:60], 0) > 1: _oi = ""
    _have = lead + re.sub(r"<[^>]+>", "", xs)
    if _oi and (_oi[:18] in _have or len(set(_oi) & set(_have)) > len(set(_oi)) * .85 or not ng_ok(_oi)): _oi = ""
    ih = (f'<h2>公式ページの紹介</h2><p class="lead">{e(_sn(_o.get("site")))}では「{e(_oi.rstrip("。"))}」と紹介されています。</p><p class="cap">出典：{e(_sn(_o.get("site")))}（<a href="{e(sp["url"])}" target="_blank" rel="noopener">元のページ</a>）</p>') if _oi else ""
    page = head(title, desc, canon, {"@context": "https://schema.org", "@graph": graph}, pc)
    page += f"""<div class="head"><img src="/logo-s.png" width="60" height="60" alt="LIFE NOTE のロゴ"><div class="en">{SLUG[p].upper()} ─ ODEKAKE</div>
<h1>{e(nm)}<span>{"" if re.search(r'20[23]\d', nm) else yr + " "}日程・場所</span></h1><p class="sub">{e(where)}</p><div class="upd">{UPD} 確認</div></div>
<div class="big">{big}</div><div class="act">{act}{sh}</div>{mapd}<p class="lead">{e(lead)}</p>{ih}{xs}{yh}{xs2}
<h2>{e(p)}のほかのおでかけ</h2>{"".join(card(o) for o in near)}{nx1(_city, mk)}{prefnav(p)}
<a class="back" href="/odekake-{SLUG[p]}">{e(p)}おでかけリストへ</a><a class="back" href="/odekake" style="margin-top:14px">関東おでかけリストへ</a>
<div class="note">日程や料金は変わることがあります。出かける前に、必ず公式ページで確かめてください。{"<br>「近くの宿」のリンクは広告です。" if ads else ""}{"<br>「楽天」のボタンは広告です。" if sh else ""}</div>
<div class="ft">LIFE NOTE ─ 関東おでかけリスト</div></div></body></html>
"""
    open(os.path.join(S, "o", sp["id"] + ".html"), "w", encoding="utf-8").write(page)
    if sp['id'] not in SAME: urls.append(canon)

# 都県ごとのページ（「東京 イベント 今週末」などで探す人向け）
for p, fu in FU.items():
    es = sorted([o for o in spots if o["pref"] == p], key=lambda o: (o["en"] or "9999", o["st"]))
    if not es: continue
    pc = es[0]["pc"]; nowc = sum(1 for o in es if not o["st"] or o["st"] <= TODAY); free = sum(1 for o in es if o["free"])
    # 11/12 燈：検索で多い「栃木 イベント 11月」「今週末」の言葉を題の前に（台帳の指令 hp）
    title = f"{p}のイベント{D0.month}月・今週末｜開催中{nowc}件・無料{free}件のおでかけ一覧（{fu}）｜LIFE NOTE"
    names = "、".join(o["name"] for o in es[:4])
    desc = f"{fu}の{D0.month}月のイベント・今週末のおでかけ。開催中・これからの{len(es)}件（入場無料{free}件）を、日程・場所・公式ページつきで一覧にしました。{names}など。{UPD}更新。"
    canon = f"{BASE}/odekake-{SLUG[p]}"
    ld = {"@context": "https://schema.org", "@type": "ItemList", "name": f"{p}のおでかけリスト",
          "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": f"{BASE}/o/{o['id']}", "name": o["name"]} for i, o in enumerate(es)]}
    now = [o for o in es if not o["st"] or o["st"] <= TODAY]; later = [o for o in es if o["st"] and o["st"] > TODAY]
    body = (f'<h2>開催中</h2>{"".join(card(o) for o in now)}' if now else "") + (f'<h2>これから</h2>{"".join(card(o) for o in later)}' if later else "")
    page = head(title, desc, canon, ld, pc) + f"""<div class="head"><img src="/logo-s.png" width="60" height="60" alt="LIFE NOTE のロゴ"><div class="en">{SLUG[p].upper()} ─ ODEKAKE</div>
<h1>{e(p)}おでかけリスト<span>開催中 {nowc}件・これから {len(es) - nowc}件</span></h1><p class="sub">{e(fu)}のイベントとおでかけ先を、<br>終わる日が近い順に並べました。</p><div class="upd">{UPD}更新</div></div>
{body}{prefnav(p)}<a class="back" href="/odekake">関東おでかけリストへ</a>
<div class="note">日程や料金は変わることがあります。出かける前に、必ず公式ページで確かめてください。</div>
<div class="ft">LIFE NOTE ─ 関東おでかけリスト</div></div></body></html>
"""
    open(os.path.join(S, f"odekake-{SLUG[p]}.html"), "w", encoding="utf-8").write(page)
    urls.insert(0, canon)

sm = os.path.join(S, "sitemap.xml")
if os.path.exists(sm):
    x = open(sm, encoding="utf-8").read()
    x = re.sub(r"<url><loc>[^<]*/(?:o/[0-9a-f]{8}|odekake-[a-z]+)</loc>.*?</url>\s*", "", x)
    add = "".join(f"<url><loc>{u}</loc><lastmod>{TODAY}</lastmod></url>\n" for u in urls)
    open(sm, "w", encoding="utf-8").write(x.replace("</urlset>", add + "</urlset>", 1))
print("spot pages", len(spots), "/ pref pages", sum(1 for u in urls if "/odekake-" in u))

# 11/8 月のスレッド オーナー「本気でやれよ」（Google にまだ載っていない）→ 関東おでかけリスト（/odekake）から都県ページへのリンクが無かった。
# 一番下に「都県ごとに見る」を足して、/odekake → /odekake-tokyo など → /o/ と Google がたどれるようにする（月の /odekake と同じ）。
op = os.path.join(S, "odekake.html")
h = open(op, encoding="utf-8").read()
if "<!--pn-->" not in h:
    nav = ('<!--pn--><style>.prefnav{display:flex;flex-wrap:wrap;gap:8px;justify-content:center;margin:28px 0 8px}.prefnav .plh{width:100%;text-align:center;font-size:12px;letter-spacing:.2em;color:#8a8f98;margin-bottom:4px}.prefnav a{font-size:13px;padding:6px 12px;border:1px solid #DCDFE4;border-radius:99px;color:#3a3330;text-decoration:none;background:#fff}</style>'
           '<nav class="prefnav" aria-label="都県ごとに見る"><div class="plh">都県ごとに見る</div>' +
           "".join(f'<a href="/odekake-{SLUG[q]}">{q}</a>' for q in FU if any(o["pref"] == q for o in spots)) + '</nav><!--/pn-->')
    for anchor in ("出かける前に、必ず公式ページで", '<div class="sns">', "</body>"):
        if anchor in h:
            h = h.replace(anchor, nav + anchor, 1); break
    open(op, "w", encoding="utf-8").write(h)
    print("odekake.html: 都県ごとに見る を足した")

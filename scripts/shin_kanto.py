"""11/19 owner「全部！」「他ページもぜんぶ変えれたら教えて」→ 関東（LIFE NOTE）の表紙・おでかけ・都県のおでかけも、関西（TOWN NOTE）と同じ新しい土台で作る。
土台（site/shin/shin.css・shin.js・odekake.js・cover.js・list.js）は月の repo（usagi-fudosan-media links/shin）の写し。地域の違いは CFG.reg（名前・都県・色・地図・ロゴ）。
中身：data/page-spots.json（HPに載せるおでかけ）。公開の回（page.yml）では、リンクの確かめを通った物（site/odekake.html に載った物）だけにする。
写真：site/assets/mihon.json・phh.json。地図の場所：data/townnotes-geo.json。種類：site/assets/cardmark.js。
出す所：site/index.html・site/odekake.html・site/odekake-<都県>.html を新しい形に書き替える（前の物は site/kyu/ に残す）。
page.yml の最後の方（投稿の画像を撮った後・skin_bake の前）で動かす。python3 scripts/shin_kanto.py"""
# 12/11 月：ページの分野の表（kbn.json）を sora.js・shin.js・skin.js の頭の1行へ（5か所の写しをやめた）

# 12/28 作る機械（GitHub）の時計は世界時。日本の0〜9時に作ると「きょう」が前の日になり、朝8:30のホームが前の日・前の週末のままだった → 日本の時計にそろえる
import os as _tzo, time as _tzt
_tzo.environ["TZ"] = "Asia/Tokyo"; _tzt.tzset()
import datetime, json, os, re, unicodedata
# 12/17 夜 C-3：「12/12・13・19・20・24の5日だけ」の催しを、間の日にも「きょう開いている」と出していた → 飛び飛びの日を読んで、その日だけにする
_TS = None

def jiki_sugi(x, today):
    """12/25 「2026年12月上旬」の店が、時期が過ぎても「予定」のままだった → 時期の終わりを過ぎたか"""
    m = re.search(r"(?:(\d{4})年)?(\d{1,2})月(上旬|中旬|下旬)?", x.get("fuzzy") or "")
    if not m: return False
    y, mo = int(m.group(1) or x["d"][:4]), int(m.group(2))
    return today > f"{y}-{mo:02d}-{ {'上旬': 10, '中旬': 20}.get(m.group(3), 31):02d}"


def shimari(t, _R={}):
    """いまから行ける用：開く時刻が分からなくても「〜17:00（最終入場 16:30）」と公式の欄にあれば最終入場の時刻を返す。
    曜日や日で変わると書いてある物（最終が2回以上・金曜・土曜など）は毎日同じと言えないので返さない"""
    if not _R:
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'odekake_more.json')
        for k, v in json.load(open(p, encoding='utf-8'))['rows'].items():
            if isinstance(v, dict): _R[re.sub(r'[\s\u200b\u2060]+', '', k)] = str(v.get('time') or '')
    s = _R.get(re.sub(r'[\s\u200b\u2060]+', '', t), '')
    m = re.match(r'(?:\d{1,2}:\d\d)?〜\d{1,2}:\d\d（最終入場 ?(\d{1,2}:\d\d)）(.*)', s)
    if not m or re.search(r'最終|[金土]曜?(?:は|日|\d)|夜間|延長|\d{1,2}:\d\d|カレンダー', m.group(2)): return None
    return m.group(1)


def _kw(x):
    """list.js と同じ：「これから」でも開く日（id の頭8けた）が日本時間のきょうより前なら「開いた」。日が未発表の店はそのまま"""
    import datetime as _d
    w = x.get("w")
    if w != "soon" or "日は未発表" in (x.get("d") or ""):
        return w
    s8 = str(x.get("dd") or x.get("id") or "")[:8]  # 12/22 開店日が変わった店はアドレスの日付（id）が古いまま → 本当の日は dd
    if not s8.isdigit():
        return w
    today = (_d.datetime.utcnow() + _d.timedelta(hours=9)).strftime("%Y%m%d")
    return "done" if s8 < today else w

def _tsuika():
    global _TS
    if _TS is None:
        _TS = {}
        for f in ('data/yoru_tsuika.json', 'tools/yoru_tsuika.json'):
            try:
                d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', f), encoding='utf-8'))
                for v in (d if isinstance(d, list) else [v for vs in d.values() if isinstance(vs, list) for v in vs]):
                    if isinstance(v, dict) and v.get('name'): _TS[re.sub(r'\s+', '', v['name'])] = v
            except Exception: pass
    return _TS
_DAYS = re.compile(r'((?:\d{1,2}/)?\d{1,2}(?:日)?(?:\s*[・、,]\s*(?:\d{1,2}/)?\d{1,2}(?:日)?){1,12})\s*(?:の\s*\d+\s*日)?\s*(?:だけ|のみ|限定)')
# 12/17 夜 C-23：土日祝だけ・月の決まった日だけ・休みの日がある催しを「きょう開いている」に出していた → 開催日の表（夜の【夜 開催日】・公式で確かめた物）で決める
_KD = None
HOLI = {'2026-11-03', '2026-11-23', '2027-01-01', '2027-01-11', '2027-02-11', '2027-02-23', '2027-03-21', '2027-03-22', '2027-04-29', '2027-05-03', '2027-05-04', '2027-05-05', '2027-07-19', '2027-08-11', '2027-09-20', '2027-09-23', '2027-10-11', '2027-11-03', '2027-11-23'}
def _illumi_hoka(items, il, td):
    """おでかけの一覧のうち題がイルミの物で、イルミの表（il）に無い物。同じ公式ページ、または年と飾りの言葉を取った名前が重なる物は同じと見る"""
    key = lambda t: re.sub(r"20\d\d|クリスマス|イルミネーション|ウィンター|ウインター|illuminations?|winter|[\W_]", "", unicodedata.normalize("NFKC", t).lower())
    has = [(x["p"], key(x["t"]), x.get("u", "").rstrip("/")) for x in il]; out = []
    for x in items:
        if not re.search(r"イルミ|illumi", x["t"], re.I) or not x.get("s") or (x.get("e") or "") < td or x["t"].startswith("ROPPONGI HILLS CHRISTMAS 66"): continue  # 六本木は表に2行ある（66プラザ・毛利庭園）
        k, u = key(x["t"]), x.get("u", "").rstrip("/")
        if any(p == x["p"] and (u and u == b or k and k == a or min(len(k), len(a)) >= 3 and (k in a or a in k)) for p, a, b in has): continue
        has.append((x["p"], k, u)); out.append(dict(x, k="light"))
    return out


def _kaisaibi():
    global _KD
    if _KD is None:
        try: _KD = {re.sub(r'\s+', '', k): v for k, v in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'kaisaibi.json'), encoding='utf-8')).items()}
        except Exception: _KD = {}
    return _KD
def kaisai(x, TD):
    """開催日の表にあれば TD に開いているか（True/False）。無ければ None"""
    r = _kaisaibi().get(re.sub(r'\s+', '', x.get('t', '')))
    if not r: return None
    if TD in set(r.get('yasumi') or []): return False
    for a, b in (r.get('yasumi_kikan') or []):
        if a <= TD <= b: return False
    if r.get('days'): return TD in set(r['days'])
    mo = (r.get('months') or {}).get(str(int(TD[5:7])))
    if mo is not None: return int(TD[8:]) in mo
    if r.get('dow'):
        w = datetime.date.fromisoformat(TD).weekday()
        if (r.get('from') or '') <= TD <= (r.get('to') or '9999'):
            return ('土' in r['dow'] and w == 5) or ('日' in r['dow'] and w == 6) or ('祝' in r['dow'] and TD in HOLI) or any(c in r['dow'] for c in '月火水木金'[w:w+1])
        return False
    return None

def tobi(x, TD):
    """飛び飛びの開催日が書いてあれば、TD（YYYY-MM-DD）がその日か。書いていなければ None"""
    k = kaisai(x, TD)
    if k is not None: return k
    # 夜の FAQ で「毎日開催？」「〜以降に出る日は？」の答えが日の並び＋だけ／のみ の時だけ（ショー・入場料・時間の FAQ は催し全体の日ではない）
    m = None
    for q, a in (_tsuika().get(re.sub(r'\s+', '', x.get('t', '')), {}).get('faq') or []):
        if re.search(r'毎日|開催|出る日|やっている|会える日|やる日', q) and not re.search(r'ショー|入場料|料金|階段|何時|点灯|時間', q):
            m = re.match(r'\s*(?:\d{4}年)?\s*(?:土日の|週末の)?\s*' + _DAYS.pattern, a)
            if m: break
    if not m: return None
    y, mo = int(TD[:4]), None; ds = set()
    for tok in re.split(r'[・、,]', m.group(1)):
        tok = tok.strip().rstrip('日')
        if '/' in tok: mo, d = map(int, tok.split('/'))
        elif mo: d = int(tok)
        else: return None
        if not (1 <= mo <= 12 and 1 <= d <= 31): return None
        yy = y + (1 if mo < int(TD[5:7]) - 6 else 0) - (1 if mo > int(TD[5:7]) + 6 else 0)
        ds.add(f'{yy:04d}-{mo:02d}-{d:02d}')
    return TD in ds if len(ds) >= 2 else None


import subprocess as _kbn_sp, sys as _kbn_sys, os as _kbn_os
_kbn_sp.run([_kbn_sys.executable, _kbn_os.path.join(_kbn_os.path.dirname(_kbn_os.path.abspath(__file__)), "kbn.py")], check=False)
import os, re, sys, json, html, hashlib, datetime, shutil

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = os.path.join(R, "site")
SITE = "https://kanto.townnote.app"
TPL = open(os.path.join(R, "scripts", "shin", "page.tpl.html"), encoding="utf-8").read()
sys.path.insert(0, os.path.join(R, "scripts", "shin"))
from ix import ix_html as IX, pre_html as PRE
sys.path.insert(0, os.path.join(R, "scripts")); import kyukan as _KY  # 11/24 休館日（関西と同じ決まり）
JST = datetime.timezone(datetime.timedelta(hours=9))
TD = datetime.datetime.now(JST).date().isoformat()
J = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
ver = lambda f: hashlib.sha1(open(os.path.join(S, "shin", f), "rb").read()).hexdigest()[:8]
# 12/17 速さ：LCP 8.7秒。sora.js は shin.js が動いてから読み始めていた（直列）→ 頭で先に読み始める（preload）。版は shin.js の中の ?v= と同じ
_sora_v = lambda: (re.search(r'sora\.js\?v=(\w+)', open(os.path.join(S, 'shin', 'shin.js'), encoding='utf-8').read()) or re.search('(.*)', '')).group(1)
rd = lambda *p: json.load(open(os.path.join(R, *p), encoding="utf-8"))

PREF = ["東京", "神奈川", "埼玉", "千葉", "茨城", "栃木", "群馬"]
FULL = {"東京": "東京都", "神奈川": "神奈川県", "埼玉": "埼玉県", "千葉": "千葉県", "茨城": "茨城県", "栃木": "栃木県", "群馬": "群馬県"}
SLUG = {"東京": "tokyo", "神奈川": "kanagawa", "埼玉": "saitama", "千葉": "chiba", "茨城": "ibaraki", "栃木": "tochigi", "群馬": "gunma"}

# 11/27 owner「稼げ」：都県の一覧（イルミ・紅葉）に、お金のリンクを1本だけ（本文の下・楽天トラベルの都県の宿）。関西 tools/shin/build.py YADO_PR と同じ

# 11/27 owner「改善点ない？オシャレで素晴らしいUI/UX？」：同じ名前の店が同じ日に3店以上開く時（例：ピラティス5店）、一覧を埋めないよう1枚にまとめる。
def _kt_group(kt):
    import os as _o, collections as _c
    out, used = [], set()
    for i, a in enumerate(kt):
        if i in used: continue
        same = [j for j in range(i, len(kt)) if j not in used and kt[j]['w'] == a['w'] and kt[j]['d'] == a['d']
                and len(_o.path.commonprefix([a['t'], kt[j]['t']])) >= 8]
        if len(same) < 3:
            out.append(a); continue
        g = [kt[j] for j in same]; used.update(same)
        pre = _o.path.commonprefix([x['t'] for x in g]).rstrip(' ・　')
        rest = [x['t'][len(pre):].strip(' ・　') or x['p'] for x in g]
        m = dict(a); m['t'] = f"{pre}（{len(g)}店）"
        m['p'] = _c.Counter(x['p'] for x in g).most_common(1)[0][0]
        m['k'] = _c.Counter(x['k'] for x in g).most_common(1)[0][0]
        m['hk'] = f"同じ日に{len(g)}店：" + "・".join(f"{r}（{x['p']}）" for r, x in zip(rest, g))
        m['a'] = "・".join(sorted({x['p'] for x in g}, key=[x['p'] for x in g].index))
        m['rows'] = [(['場所', '・'.join(f"{r}（{x['p']}）" for r, x in zip(rest, g))] if r0[0] == '場所' else r0) for r0 in a.get('rows', [])]
        m.pop('im', None); m.pop('cr', None); m.pop('cu', None)
        out.append(m)
    return out

def YADO_PR(p, w):
    import urllib.parse as _u
    u = "https://hb.afl.rakuten.co.jp/hgc/58b50f43.00cd84ff.58b50f44.4872e82d/?pc=" + _u.quote(f"https://travel.rakuten.co.jp/yado/{SLUG[p]}/", safe="")
    return {"h": f"{p}で泊まって{w}を見る", "t": f"楽天トラベルで{FULL[p]}の宿を見る", "u": u, "n": "楽天トラベルの都県の宿の一覧です（広告・PR）。"}

PC = {"東京": "#D9775A", "神奈川": "#4F86C6", "埼玉": "#E09A3E", "千葉": "#3FA3B5", "茨城": "#5FA06A", "栃木": "#9C7BB8", "群馬": "#C2557A"}
FL = {"東京": "#F7D9CC", "神奈川": "#D6E4F5", "埼玉": "#F8E4C4", "千葉": "#D0EBEF", "茨城": "#D8ECD4", "栃木": "#E6DBF1", "群馬": "#F6DCE6"}


# 地図：関西と同じ枠（viewBox 10 15 200 250）に関東が収まるように
def proj(lon, lat): return ((lon - 138.4) * 81 + 10, (37.15 - lat) * 100 + 27)
LBLL = {"群馬": (138.95, 36.62), "栃木": (139.75, 36.72), "茨城": (140.3, 36.3), "埼玉": (139.3, 36.02), "東京": (139.4, 35.72), "神奈川": (139.3, 35.43), "千葉": (140.2, 35.55)}
LB = {p: [round(proj(*v)[0], 1), round(proj(*v)[1], 1)] for p, v in LBLL.items()}
REG = {"n": "関東", "brand": "LIFE NOTE", "logo": "/logo-s.png", "logon": "/logo-s-night.png", "pref": PREF, "pfs": "東京・神奈川・埼玉・千葉・茨城・栃木・群馬",
       "pc": PC, "fl": FL, "lb": LB, "sl": SLUG, "vb": "10 15 200 250",
       "org": [["東京駅", 35.6812, 139.7671], ["新宿", 35.6896, 139.7006], ["渋谷", 35.658, 139.7016], ["横浜", 35.4658, 139.6223], ["大宮", 35.9064, 139.6238], ["千葉駅", 35.613, 140.1135], ["水戸駅", 36.3708, 140.4763], ["宇都宮駅", 36.559, 139.8985], ["高崎駅", 36.3228, 139.0127]]}


def path(geom):
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    out = []
    for poly in polys:
        for ring in poly:
            s, last = [], None
            for c in ring:
                x, y = proj(c[0], c[1]); p = (round(x, 1), round(y, 1))
                if p != last: s.append(p); last = p
            if len(s) >= 4: out.append("M" + "L".join(f"{x:g} {y:g}" for x, y in s) + "Z")
    return "".join(out)


kj = rd("site", "townnotes", "kanto.json")
MAP = {"pref": {f["properties"]["p"]: path(f["geometry"]) for f in kj["pref"]["features"]}, "nb": [path(f["geometry"]) for f in kj["nb"]["features"]]}

# 種類（関西と同じ cardmark.js の決まり）
cm = open(os.path.join(S, "assets", "cardmark.js"), encoding="utf-8").read()
ICONS = dict(re.findall(r"^(\w+):'(<[^']+)',?$", cm[cm.find("var I={"):cm.find("};", cm.find("var I={"))], re.M))
RULES = re.findall(r"\[/(.+?)/(i?),'(\w+)'\]", cm[cm.find("var R=["):cm.find("var PCM")])
def kind(*txt):
    for t in txt:
        for pat, fl, k in RULES:
            if re.search(pat.replace("\\/", "/"), t or "", re.I if fl else 0): return k
    return "spot"


# 種類の名前と色（関西 tools/shin/lists.py の cfg_kinds と同じ）
KG = {"art": ["アート・展示", "#3B5BA5"], "light": ["光・イルミ", "#B7862A"], "koyo": ["紅葉", "#C0532B"], "flower": ["花", "#C2557A"], "fes": ["まつり", "#B23A2E"],
      "quest": ["謎とき", "#5B4B8A"], "play": ["あそぶ", "#2E8B6E"], "spot": ["スポット", "#2F7D9A"], "food": ["グルメ", "#C9702A"], "animal": ["いきもの", "#6F7F33"],
      "xmas": ["クリスマス", "#2F7A4F"], "hallo": ["ハロウィン", "#B45F1F"], "shop": ["マーケット", "#8A6A3F"]}
KINDS = lambda its: {k: v for k, v in KG.items() if any(x.get("k") == k for x in its)}
norm = lambda s: re.sub(r"[\s　・／/「」『』]", "", s or "")


# 11/20 関西のカードには「何が見られるか」の一言（hk）があり、関東には無かった → note（公式で確かめた文）から、
# 時刻・料金・休み・日付・場所だけの文を除いた、短い説明の1文を一言にする（関西の hk と同じ長さ 6〜26字）
_HTM = re.compile(r"\d{1,2}:\d\d|\d{1,2}時(?!間)|日没|終日")
_HBAD = re.compile(r"\d[\d,]*円|無料|休み|休館|休園|休室|予約|日時指定|先着|公式|変わ|中止|駐車|駅から|歩いて|必要|要ります|\d+/\d+|\d+月\d+日|※|^第\d+回$|\d+階$|中心$")
def hk_of(ds, t=""):
    for sg in [x.strip() for x in (ds or "").split("。") if x.strip()]:
        if "｜" in sg: sg = sg.split("｜", 1)[1].strip()
        if _HTM.search(sg) or _HBAD.search(sg) or not 6 <= len(sg) <= 26: continue
        if re.sub(r"\s", "", sg) in re.sub(r"\s", "", t) or (len(sg) <= 9 and sg[-3:] in t): continue
        return sg
    return ""


def items(ahead=14):
    """ahead＝何日先に始まる物まで入れるか。季節の行事のまとめは先の物も要る（1件ページがある物だけ）"""
    sp = rd("data", "page-spots.json")["items"]
    mh = rd("site", "assets", "mihon.json") if os.path.exists(os.path.join(S, "assets", "mihon.json")) else {}
    phh = rd("site", "assets", "phh.json") if os.path.exists(os.path.join(S, "assets", "phh.json")) else {}
    geo = rd("data", "townnotes-geo.json")
    _more = {re.sub(r"\s", "", k): v for k, v in rd("data", "odekake_more.json")["rows"].items()}
    byn = {norm(v.get("n")): v for v in mh.values()}
    byu = {}
    for v in mh.values(): byu.setdefault(v.get("u"), v)
    # 公開の回はリンクの確かめを通った物だけ（site/odekake.html に載った公式リンク）
    live = set()
    op = os.path.join(S, "odekake.html")
    if os.path.exists(op):
        src = open(op, encoding="utf-8").read()
        if "/shin/shin.css" not in src:
            live = {html.unescape(u) for u in re.findall(r'<a class="go" href="([^"]+)"', src)}
    opages = {f[:-5] for f in os.listdir(os.path.join(S, "o"))} if os.path.isdir(os.path.join(S, "o")) else set()
    def enrich(it, name, pl):
        v = byn.get(norm(name)) or byu.get(it.get("u")) or {}
        for k in ("im", "cr", "cu", "hk"):
            if v.get(k) and k not in it: it[k] = v[k]
        if v.get("vn") and not it.get("v"): it["v"] = v["vn"]
        if it.get("im") in phh: it["th"] = phh[it["im"]]
        _oid = hashlib.md5(re.sub(r"\s+", "", name).encode()).hexdigest()[:8]  # 11/20 イルミ・紅葉のカードからも1件ページへ（関西の fin と同じ）
        if "o" not in it and _oid in opages: it["o"] = _oid
        g = None
        if pl and it.get("a") == it.get("v"):  # 12/20 owner「やって」（カードに市）：住所の欄が会場名だけ → 位置を調べた時の鍵に市があれば「千葉県柏市」の形で入れる（無ければ入れない・推測しない）
            for gk in geo:
                if gk.startswith(f"{it['p']}｜{pl} "):
                    mc = re.search(r"(東京都|神奈川県|千葉県|埼玉県|茨城県|栃木県|群馬県)(.{1,5}?[市区町村])$", gk)
                    if mc and mc.group(1).startswith(it["p"]): it["a"] = mc.group(1) + mc.group(2); break
        if pl:
            g = geo.get(f"{it['p']}｜{pl} {it['p']}") or next((gv for gk, gv in geo.items() if gk.startswith(f"{it['p']}｜{pl}")), None)
        if g and g[0] is not None:
            X, Y = proj(g[1], g[0]); it["xy"] = [round(X, 2), round(Y, 2)]
        return it
    global ENRICH; ENRICH = enrich
    out, seen = [], set()
    for x in sp:
        p, t, u = x.get("pref"), (x.get("title") or "").strip(), x.get("url", "")
        e, s = (x.get("ends") or "")[:10], (x.get("start") or "")[:10]
        if p not in FULL or not t or not e or e < TD: continue
        if s and (datetime.date.fromisoformat(s) - datetime.date.fromisoformat(TD)).days > ahead: continue
        if ahead <= 14 and len(live) >= 5 and u not in live: continue
        key = re.sub(r"\s+", "", t)
        if key in seen: continue
        if _KY.mosu_sumi(t, TD): continue   # 12/23 申し込みが終わった催しは一覧に並べない（1件ページは残す）
        seen.add(key)
        it = {"t": t, "u": u, "p": p, "s": s or TD, "e": e, "a": x.get("place", ""), "v": _KY.sugi(x.get("place", ""), moji=True), "k": _KY.bunrui(kind(t, x.get("note", "")), t, int(TD[5:7]))}
        if x.get("free"): it["f"] = 1
        if x.get("note"): it["ds"] = _KY.sugi(x["note"], moji=True)
        if x.get("note") and hk_of(x["note"], t): it["hk"] = hk_of(x["note"], t)
        if x.get("opennote"): it["h"] = _KY.sugi(x["opennote"], moji=True)
        # 11/24 休館日：days（wd:…h＝祝日は開く・次の平日は休み）と文の「（11/16・11/24は休館）」→ shin.js の SHIN.shut で「きょうは休館」・いまから行けるから外す
        if x.get("days"): it["dy"] = x["days"]
        _y0, _m0 = int(it["s"][:4]), int(it["s"][5:7])
        _cl = [c for c in (x.get("cl") or "").split(",") if c and c[0] in "+-"] + _KY.cl_from_text((x.get("opennote") or "") + " " + (x.get("when") or ""), lambda mo: _y0 + (1 if mo < _m0 else 0))
        _cl += [c for c in _KY.hyou_cl(_kaisaibi().get(re.sub(r"\s+", "", t)), TD, it["s"], it["e"]) if "+" + c[1:] not in _cl and c not in _cl]
        if _cl: it["cl"] = ",".join(_cl)
        enrich(it, t, x.get("place", ""))
        oid = hashlib.md5(key.encode()).hexdigest()[:8]
        if oid in opages: it["o"] = oid
        if it.get("im"):  # 11/21 関西と同じ：写真の見た目の点（vb）・夜の写真（nt）・紅葉の色（wm）→ 丸の表紙・今週末の顔の並び（odekake.js TH）
            m = PHM(it["im"])
            if m and IS_NIGHT(m): it["nt"] = 1
            if m and m[1] >= .2: it["wm"] = 1
            b = PHB(it["im"])
            if b: it["vb"] = b
        if it.get("f") and _KY.betsu((_more.get(re.sub(r"\s", "", t)) or {}).get("price")): del it["f"]; it["yen"] = "参加無料・入館料別"
        out.append(it)
    print("shin_kanto items", len(out), "photos", sum("im" in i for i in out), "map", sum("xy" in i for i in out), "live", len(live))
    return out


REL = [["おでかけ", "/odekake"], ["家と土地", "/fudosan-list"], ["おかいもの", "/okaimono"], ["開店・閉店", "/kaiten"], ["トップへ", "/"]]
SEC = {"Odekake": "/odekake", "Home & Land": "/fudosan-list", "Shopping": "/okaimono", "New Shops": "/kaiten"}
# 11/20 owner「統一されてない・整理されてない」：MENU の項目と並び順は分野ごとにここ1か所だけ（関西 tools/shin/build.py の MENUS・skin.js と同じ形）
MENUS = {
    "Odekake": [["関東おでかけ", "/odekake"], ["イルミネーション", "/illumination"], ["紅葉", "/koyo"], ["いまから行ける", "/ima"], ["泊まり", "/tomari"], ["初詣", "/hatsumode"], ["クリスマス", "/christmas"], ["ケーキ予約の締切", "/cake"], ["除夜の鐘・年越し", "/toshikoshi"], ["どんど焼き", "/tondo"], ["出初式", "/dezome"], ["節分・豆まき", "/setsubun"], ["梅まつり", "/ume"], ["いちご狩り", "/ichigo"], ["ひなまつり", "/hina"], ["展覧会", "/tenrankai"], ["スケート・雪あそび", "/yuki"], ["バレンタイン", "/valentine"]],
    "Home & Land": [["家と土地の相場", "/fudosan-list"], ["地価ランキング", "/chika-kanto"], ["まちランキング", "/ranking"], ["家を売る前に", "/uru"], ["いくらで売れる？", "/ikura"], ["実家・空き家", "/jikka/"], ["解体の費用と補助金", "/kaitai"], ["年末年始のごみ・役所", "/nenmatsu"]],
    "Shopping": [["日用品の値段くらべ", "/okaimono"], ["本当に安い？", "/nesage"], ["お得な物", "/otoku"], ["ふるさと納税", "/furusato"], ["プレゼント", "/present"], ["初売り・福袋", "/hatsuuri"]],
    "New Shops": [["関東の開店・閉店", "/kaiten"], ["あの工事、何ができる？", "/kaiten/kouji"]],
}
# 12/25 季節の行事のページは、その季節の間だけ MENU に出す（決まりは scripts/shin_thema.py の KISETSU・関西と同じ）。下の HTML の一覧には全部残す
import shin_thema as TM
MENUS_ALL = dict(MENUS)
MENUS["Odekake"] = TM.menu(MENUS["Odekake"], TD); MENUS["Shopping"] = TM.menu(MENUS["Shopping"], TD)


# 11/20 関西（usagi tools/shin/build.py の FIT）と同じ：写真ごとに 明るさ・赤や橙・緑・幅 を量り、ページに合う写真を先に
# （イルミは夜の写真、紅葉は赤や黄の写真。幅900未満は「今週末のおすすめ」の後ろへ）。量った数は data/photo_m.json に残す
_PMF = os.path.join(R, "data", "photo_m.json")
try: _PM = json.load(open(_PMF, encoding="utf-8"))
except Exception: _PM = {}
# 11/20 暗い昼の写真（木陰の寺など）を「夜の写真」と取り違えていた → 暗い所の割合・上の方（空）の暗さ・青空の割合も量る
def NIGHT(px):
    lum = [0.299*r + 0.587*g + 0.114*b for r, g, b in px]; top = lum[:64*12]
    return [round(sum(v < 35 for v in lum)/len(lum), 2), round(sum(v < 40 for v in top)/len(top), 2),
            round(sum(1 for r, g, b in px[:64*12] if b > r + 15 and b > 110)/len(top), 2)]
def IS_NIGHT(m):
    return (m[4] >= .5 or (m[5] >= .35 and m[6] < .2)) if len(m) > 6 else m[0] < 75
def PHM(f):
    if f in _PM and len(_PM[f]) > 6: return _PM[f]
    try:
        import colorsys
        from PIL import Image
        im0 = Image.open(os.path.join(S, "assets", "ph", f)); w0 = im0.size[0]
        im = im0.convert("RGB").resize((64, 48)); px = list(im.getdata())
        lum = sum(0.299*r + 0.587*g + 0.114*b for r, g, b in px) / len(px); w = gr = 0
        for r, g, b in px:
            h, sa, v = colorsys.rgb_to_hsv(r/255, g/255, b/255)
            if sa > .35 and v > .25 and (h < .11 or h > .95): w += 1
            if sa > .25 and v > .2 and .17 < h < .45: gr += 1
        _PM[f] = [round(lum), round(w/len(px), 2), round(gr/len(px), 2), w0]
        _PM[f] += NIGHT(px)
        json.dump(_PM, open(_PMF, "w", encoding="utf-8"))
        return _PM[f]
    except Exception:
        return _PM.get(f)
# 11/21 写真の見た目の点（関西 tools/photo/best.py visual_im と同じ物差し・テーマなし）。data/photo_b.json にためる
_PBF = os.path.join(R, "data", "photo_b.json")
try: _PB = json.load(open(_PBF, encoding="utf-8"))
except Exception: _PB = {}
def PHB(f):
    if f in _PB: return _PB[f]
    try:
        from PIL import Image, ImageFilter, ImageStat
        im = Image.open(os.path.join(S, "assets", "ph", f)).convert("RGB"); im.thumbnail((240, 240))
        hsv = im.convert("HSV"); px = list(hsv.getdata()); n = len(px) or 1
        L = im.convert("L"); lm = ImageStat.Stat(L).mean[0]
        sat = sum(p[1] for p in px) / n / 255
        edge = ImageStat.Stat(L.filter(ImageFilter.FIND_EDGES)).mean[0]
        sc = max(-10, min(14, (sat - .22) * 60)) + max(-12, min(10, (edge - 9) * 1.2))
        if lm < 60: sc -= 14
        elif lm > 205: sc -= 10
        top = px[:n // 3]
        if top and sum(1 for p in top if p[1] < 30 and p[2] > 170) / len(top) > .55: sc -= 10
        _PB[f] = round(sc, 1)
        json.dump(_PB, open(_PBF, "w", encoding="utf-8"))
    except Exception:
        _PB[f] = 0
    return _PB[f]
# 11/20 人気順（関西の POP と同じ考え）：この30日に新しいページのカードが押された数。data/page-stats.json の click["card"]「ページ|題」
def _pop():
    try:
        d = json.load(open(os.path.join(R, "data", "page-stats.json"), encoding="utf-8"))["days"]
    except Exception:
        return {}
    cut = (datetime.date.fromisoformat(TD) - datetime.timedelta(days=30)).isoformat(); out = {}
    for day, v in d.items():
        if day < cut: continue
        for item, n in (v.get("click", {}).get("card") or {}).items():
            t = item.split("|", 1)[-1]
            out[t] = out.get(t, 0) + n
    return out
POPS = _pop()
def FIT(items, kind):
    for it in items:
        m = PHM(it["im"]) if it.get("im") else None
        if not m: continue
        lum, warm, green = m[:3]
        if len(m) > 3 and m[3] < 900: it["lo"] = 1
        if kind == "illumination": it["ok"] = 2 if IS_NIGHT(m) else -1
        elif kind == "koyo": it["ok"] = 2 if warm >= .2 else (-1 if green >= .3 and warm < .1 else 0)
        if not it.get("ok"): it.pop("ok", None)
        b = PHB(it["im"])
        if b: it["vb"] = b

def _nv_k3(data):
    """12/19 owner「月に任せる」→ 第3案の 8：表紙の section.ix.nv を「INDEX／ページ一覧」の分野ごとのガラスの札4つ（写真44px＋分野名＋›・下に丸いボタン）。
    /nenmatsu・/toshikoshi は出さない（12/18 owner「年末年始とかゴミとかいらない」）。ほかのリンクは全部残す"""
    NO = {'/nenmatsu', '/toshikoshi'}
    d = data if isinstance(data, dict) else {}
    def _im(x):
        x = str(x or '')
        return x if (x.startswith('/') or x.startswith('http')) else ('/assets/ph/m/' + x if x else '')
    od = ((d.get('od') or {}).get('ph') or [{}])
    kau = [q.get('img') for q in ((d.get('kau') or {}).get('ks') or []) if q.get('img')]
    kai = (d.get('kai') or {})
    kq = [q for q in ([kai.get('x')] + list(kai.get('l') or [])) if isinstance(q, dict) and q.get('im')]
    import ix as _ixm
    ph = {'Odekake': (_ixm.K3_OK or [''])[0] or _im(od[0].get('im') if od else ''), 'Home & Land': '',  # 関東に街の写真が無い→家の絵の札
          'Shopping': kau[0] if kau else '', 'New Shops': _im(kq[0]['im']) if kq else ''}
    nm = {'Odekake': 'おでかけ', 'Home & Land': '家と土地', 'Shopping': 'おかいもの', 'New Shops': '開店・閉店'}
    out = []
    for k, items in MENUS.items():
        top = items[0][1]
        rest = [x for x in items[1:] if x[1] not in NO]
        i = f'<img src="{html.escape(ph[k])}" alt="" loading="lazy" decoding="async" onerror="this.style.visibility=\'hidden\'">' if ph.get(k) else '<i class="k3ico"><svg viewBox="0 0 24 24"><path d="M3 11.5 12 4l9 7.5"/><path d="M5.5 10v9.5h13V10"/><path d="M10 19.5v-5h4v5"/></svg></i>'
        out.append(f'<div class="k3g k3gp"><a class="k3gh" href="{top}">{i}<b>{nm[k]}</b><span class="k3ch">›</span></a>'
                   + (('<div class="k3chips">' + ''.join(f'<a href="{u}">{html.escape(t)}</a>' for t, u in rest) + '</div>') if rest else '') + '</div>')
    return ('<section class="ix nv k3nv" aria-label="ページの一覧"><div class="k3h"><span class="k3eb">INDEX</span><h2>ページ一覧</h2></div>'
            '<div class="k3grid">' + ''.join(out) + '</div></section>')


_KISNG = None
def kisetsu_dake(items, path):
    """一覧の写真を中身に合わせる。① 12〜2月は kisetsu_ng（紅葉・花・夏の緑・中身と関係ない駐車場など）の写真を外す
    ② イルミネーションなど光の催しは、目で見て夜の光が写っている写真（yoru_ok）だけにする（1/2 昼の駅やビルの写真が並んでいた）。外した物は印の絵になる（ホームは ix.py が前から外している）"""
    global _KISNG
    if _KISNG is None:
        ok = json.load(open(path, encoding="utf-8")); _KISNG = (set(ok.get("kisetsu_ng", [])), set(ok.get("yoru_ok", [])), set(ok.get("hikari_dake", [])))
    fuyu = datetime.date.today().month in (12, 1, 2)
    for it in items:
        if not isinstance(it, dict) or not it.get("im"): continue
        hikari = it.get("k") in ("light", "xmas") or re.search(r"イルミ|ライトアップ|ルミナリエ|光の", it.get("t") or "")
        if (fuyu and it["im"] in _KISNG[0]) or (hikari and it["im"] not in _KISNG[1]) or (not hikari and it["im"] in _KISNG[2]):
            for k in ("im", "cr", "cu", "th", "vb", "nt", "wm", "ok", "hr", "lo"): it.pop(k, None)

_KAIJO = None
def kaijo_shashin(items, ok_path, ven_path):
    """催しの写真が無い時は、会場の写真を出す（photo_ok.json の kaijo＝目で選んだ物だけ）。光の催しには出さない（夜の写真ではないので）。
    1/2 新しい催しに写真を付ける所が無く、関西は628件中588件が印の絵だけになっていた"""
    global _KAIJO
    sq = lambda s: re.sub(r"\s", "", str(s or ""))
    if _KAIJO is None:
        with open(ok_path, encoding="utf-8") as f: ok = set(json.load(f).get("kaijo", []))
        with open(ven_path, encoding="utf-8") as f: ven = json.load(f)
        _KAIJO = sorted(((sq(k), v) for k, v in ven.items() if isinstance(v, dict) and v.get("img") in ok and len(sq(k)) >= 3), key=lambda x: -len(x[0]))
    for it in items:
        if not isinstance(it, dict) or it.get("im") or not (it.get("e") and "v" in it) or it.get("k") in ("light", "xmas"): continue
        if re.search(r"イルミ|ライトアップ|ルミナリエ|光の|花火", it.get("t") or ""): continue
        place = sq(it["t"]) + "|" + sq(it["v"])
        v = next((v for k, v in _KAIJO if k in place), None)
        if v: it.update({"im": v["img"], "cr": v.get("cr", ""), "cu": v.get("page", ""), "vb": PHB(v["img"])})


def write(fname, url, title, cfg, data, js, desc):
    if isinstance(data, dict) and isinstance(data.get("items"), list) and not fname.startswith("koyo"):
        kisetsu_dake(data["items"], os.path.join(os.path.dirname(os.path.abspath(__file__)), "photo_ok.json"))
        kaijo_shashin(data["items"], os.path.join(os.path.dirname(os.path.abspath(__file__)), "photo_ok.json"), os.path.join(R, "data", "venue_photos.json"))
        if fname == "tomari.html": data["items"].sort(key=lambda x: not x.get("im"))  # 1/2 1画面目が印の絵ばかりだった → 写真のある所を先に（関西と同じ）
    cfg["reg"] = REG
    if isinstance(data, dict) and isinstance(data.get("items"), list):
        FIT(data["items"], "illumination" if fname.startswith("illumination") else "koyo" if fname.startswith("koyo") else "")
        for it in data["items"]:
            n = POPS.get(re.sub(r"\s+", " ", it.get("t", "")).strip()[:40])
            if n: it["pp"] = n
    # 11/20 表紙の MENU は分野の入口そのものなので、下の重なるボタンは出さない（関西と同じ）
    m = cfg["menu"]
    if fname.replace(".html", "") == "nenmatsu" or fname.startswith("nenmatsu/"):  # 12/1 owner「年末年始のゴミは（おでかけに）変だろ」→ 家と土地の MENU に（関西と同じ）
        m["k"] = "Home & Land"; m["items"] = [["年末年始のごみ・役所", "/nenmatsu", 1]]
    if m.get("k") in MENUS:
        cur = next((x[1] for x in m["items"] if len(x) > 2 and x[2]), None)
        m["items"] = [[t, u] + ([1] if u == cur else []) for t, u in MENUS[m["k"]]]
    # MENU の下のボタンは「ほかの分野＋トップへ」をどのページでも同じ順で（自分の分野は出さない）
    m["rel"] = [] if url == "/" else [r for r in REL if r[1] != SEC.get(m.get("k"), url)]
    head = (f'<meta name="description" content="{html.escape(desc)}">' +
            f'<link rel="canonical" href="{SITE}{url}"><meta property="og:title" content="{html.escape(title.split("｜")[0])}">'
            f'<meta property="og:image" content="{SITE}/og-v10.png"><meta property="og:url" content="{SITE}{url}">')
    if url == "/":  # 12/11 表紙に「このサイトは何か」を機械に伝える印（関西 tools/shin/build.py と同じ）
        head += '<script type="application/ld+json">' + json.dumps([
            {"@context": "https://schema.org", "@type": "WebSite", "name": "LIFE NOTE", "alternateName": ["ライフノート", "LIFE NOTE 関東"], "url": SITE + "/", "inLanguage": "ja", "description": desc},
            {"@context": "https://schema.org", "@type": "Organization", "name": "LIFE NOTE 編集部", "url": SITE + "/",
             "sameAs": [x[1] for x in ((data.get("sns") if isinstance(data, dict) else None) or cfg.get("sns") or [])]}], ensure_ascii=False) + '</script>'
    page = (TPL.replace("__TITLE__", html.escape(title)).replace("__HEAD__", head).replace("__CFG__", J(cfg)).replace("__DATA__", J(data))
            .replace("__CV__", ver("shin.css")).replace("__JV__", ver("shin.js")).replace("__SV__", _sora_v()).replace("__PAGE__", js).replace("__PV__", ver(js + ".js")))
    # 11/20 検索の機械にも中身とリンクが見えるように、ページの下の「一覧」を HTML のまま（scripts/shin/ix.py・関西と同じ）
    # 12/11 MENU は JS が描く＝HTML に a が無い → 全部の一覧への a を HTML のまま置く（関西 tools/shin/build.py と同じ）
    _nv = '<section class="ix nv" aria-label="ページの一覧"><details><summary>LIFE NOTE のページ一覧</summary><ul>' + ''.join(
        f'<li><a href="{u}">{html.escape(t)}</a></li>' for t, u in [['トップ', '/']] + [x[:2] for k in MENUS_ALL for x in MENUS_ALL[k]]) + '</ul></details></section>'
    nm = "cover" if url == "/" else fname[:-5]
    _ix = IX(nm, data, S)
    if url == "/": _nv = _nv_k3(data)  # 12/19 第3案の 8（関西 tools/shin/build.py と同じ）
    page = page.replace('<div id="app"></div>', '<div id="app">' + PRE(data) + '</div>' + _ix + _nv, 1)
    dst = os.path.join(S, fname)
    if os.path.exists(dst):
        old = open(dst, encoding="utf-8").read()
        if "/shin/shin.css" not in old:
            os.makedirs(os.path.join(S, "kyu"), exist_ok=True)
            open(os.path.join(S, "kyu", fname), "w", encoding="utf-8").write(old)
    open(dst, "w", encoding="utf-8").write(page)
    print(fname, len(page) // 1024, "KB")


# ---------- 読む・入れるページ（売る前に・いくら？）11/19 23時 owner「その他も本気でやり直せ」：頭のかぶせをやめ、中身を新しい部品（doc.js の .dc）に書き直す ----------
def acc(rows):
    return "".join(f'<details><summary>{q}</summary><div class="ddd">{a}</div></details>' for q, a in rows)


def old_doc(fname):
    """前のページ（site/kyu/ に残した物があればそれ）から 題・説明・中身・計算の script を取り出して、新しい部品の名前に直す"""
    src = os.path.join(S, "kyu", fname) if os.path.exists(os.path.join(S, "kyu", fname)) else os.path.join(S, fname)
    t = open(src, encoding="utf-8").read()
    if "/shin/shin.css" in t: return None
    b = t[t.index("<body"):]
    js = "\n".join(m.group(1) for m in re.finditer(r"<script>(.*?)</script>", b, re.S))
    b = re.sub(r"<script.*?</script>", "", b, flags=re.S)
    h1 = re.sub(r"<span>.*?</span>", "", re.search(r"<h1>(.*?)</h1>", b, re.S).group(1)).strip()
    sub = (re.search(r'<p class="(?:s3l|sub)">(.*?)</p>', b, re.S) or [None, ""])[1].replace("<br>", "")
    return t, b, h1, sub, js


def doc_uru():
    r = old_doc("uru.html")
    if not r: return None
    t, b, h1, sub, js = r
    secs = re.findall(r'<section class="s3">(.*?)</section>', b, re.S)
    out = []
    for i, sc in enumerate(secs):
        sc = re.sub(r'<div class="sn">STEP 0?(\d+)</div>', r'<span class="dno">\1</span>', sc)
        if "<details" in sc:
            det = re.findall(r"<details>\s*<summary>(.*?)</summary>(.*?)</details>", sc, re.S)
            know = [d for d in det if not re.sub("<[^>]+>", "", d[0]).strip().endswith("？")]
            faq = [d for d in det if re.sub("<[^>]+>", "", d[0]).strip().endswith("？")]
            hd = sc[:sc.index('<div class="acc">')] if '<div class="acc">' in sc else sc[:sc.index("<details")]
            out.append('<section class="dsec">' + hd + acc(know) + "</section>")
            if faq: out.append('<section class="dsec"><h2>よくある質問</h2>' + acc(faq) + "</section>")
            continue
        sc = sc.replace('<input id="tq"', '<input class="din" id="tq"').replace('class="b1"', 'class="dbtn"')
        sc = re.sub(r'<p style="margin:14px 0 0"><a href="/ikura"([^>]*) style="[^"]*">(.*?)→</a></p>', r'<a class="dbtn2" href="/ikura"\1>\2</a>', sc)
        # 11/21 夜の気づき（反響7日0件）：STEP2 で外の AI査定が大きなボタン・自分たちの相談は小さな「こちら」だけだった
        # → 人の売却相談を目立つボタンに、外の AI査定は「（広告）」と書いた2つめのボタンに（/ikura と同じ出し方）。行き先はそのまま
        ad = re.search(r'<a class="dbtn" (href="https://px\.a8\.net[^"]*")[^>]*>.*?</a>(<img [^>]*a8\.net[^>]*>)?', sc, re.S)
        hito = re.search(r'<p[^>]*>人に聞きたい方は <a href="([^"]+)"[^>]*>.*?</a></p>', sc, re.S)
        if ad and hito:
            sc = sc.replace(hito.group(0), "")
            sc = sc.replace(ad.group(0), f'<a class="dbtn" href="{hito.group(1)}" data-k="売る前に｜申し込む">人に無料で売却相談<span class="nw">（お名前は任意）</span><small>約1分・売るか決めていなくても大丈夫</small></a>'
                            f'<a class="dbtn2" {ad.group(1)} rel="nofollow sponsored noopener" target="_blank" data-k="売る前に｜AI査定">AIでざっくり値段を見る（無料）<small style="display:block;font-weight:400;font-size:12px;opacity:.7;margin-top:2px">ざっくりAI査定＋（広告）・電話ラッシュなし</small></a>' + (ad.group(2) or ""))
            sc = sc.replace("「いくらで売れそうか」を、無料のAI査定で見られます。", "「いくらで売れそうか」を、無料で人に聞けます。").replace("無料で人に聞けます。売るか決めていなくても大丈夫です。", "無料で人に聞けます。")
        out.append('<section class="dsec">' + sc + "</section>")
    pr = '<p class="dnote">このページのリンクの一部は広告（PR）です。</p>' if "広告（PR）" in b else ""
    rel = ('<section class="dsec"><h2>あわせて見る</h2><div class="drel"><a href="/fudosan-list">家と土地の相場<small>関東の街ごとの値段</small></a><a href="/jikka/">実家・空き家<small>売る・片付ける前に</small></a>'
           '<a href="/ikura">いくらで売れる？<small>30秒で目安</small></a><a href="/chika-kanto">地価ランキング<small>住宅地の1年の動き</small></a></div></section>')
    return {"h1": h1, "sub": re.sub(r"<[^>]+>", "", sub), "html": "".join(out) + pr + rel, "js": js}


def doc_ikura():
    r = old_doc("ikura.html")
    if not r: return None
    t, b, h1, sub, js = r
    card = re.search(r'<div class="card">(.*?)</div>\s*<div class="res"', b, re.S).group(1)
    res = b[b.index('<div class="res"'):b.index('<p class="note">')]
    note = re.search(r'<p class="note">(.*?)</p>', b, re.S).group(1)
    card = re.sub(r'<p class="q">0?(\d+)<b( id="al")?>(.*?)</b></p>', r'<p class="dq"><i>\1</i><b\2 style="font-weight:600">\3</b></p>', card)
    card = card.replace('class="step"', 'class="dstep"').replace('class="chips"', 'class="dchs"').replace('<select id="ci"', '<select class="din" id="ci"')
    card = card.replace('class="row"', 'class="drow"').replace('<input id="ar"', '<input class="din" id="ar"').replace('class="hint"', 'class="dhint"')
    res = (res.replace('class="res"', 'class="dres"').replace('class="lb"', 'class="dlb"').replace('class="big"', 'class="dbig"').replace('class="go"', 'class="dbtn"')
           .replace('class="sm"', 'class="dhint"'))
    body = ('<section class="dsec">' + card + res + "</section>" + f'<p class="dnote">{note}</p><p class="dnote">このページのリンクの一部は広告（PR）です。</p>'
            '<section class="dsec"><h2>あわせて見る</h2><div class="drel"><a href="/uru">家を売る前に<small>3つの順で迷わない</small></a><a href="/fudosan-list">家と土地の相場<small>関東の街ごとの値段</small></a></div></section>')
    return {"h1": h1, "sub": re.sub(r"<[^>]+>", "", sub).replace("。", "。", 1), "html": body, "js": js}


HOME_NAV = [{"t": "街をさがす", "ic": "find", "href": "/fudosan-list"}, {"t": "ランキング", "ic": "rank", "href": "/ranking"},
            {"t": "売りたい", "ic": "sell", "href": "/uru"}, {"t": "いくら？", "ic": "yen", "href": "/ikura"}]
HOME_MENU = [["家と土地の相場", "/fudosan-list"], ["地価ランキング", "/chika-kanto"], ["家を売る前に", "/uru"], ["いくらで売れる？", "/ikura"], ["実家・空き家", "/jikka/"], ["予算で街さがし", "/sagasu"], ["空き家の割合ランキング", "/akiya-ranking"]]


def home_cfg(cur):
    return {"nav": [dict(n, cur=1) if n["href"] == cur else n for n in HOME_NAV], "menu": {"k": "Home & Land", "items": [[t, u] + ([1] if u == cur else []) for t, u in HOME_MENU]},
            "foot": "数字はどれも国・都県などの公式の発表です。街の平均で、1軒ずつの値段ではありません。<br>このページのリンクの一部は広告（PR）です。"}


def docs():
    for fname, url, title, fn, desc in [
        ("uru.html", "/uru", "家を売る前に｜相場を見る・値段を聞く・大事なこと（関東）｜LIFE NOTE", doc_uru,
         "関東で家を売る前に、街の相場を見る・無料で値段を見る・知っておく大事なことを、3つの順でまとめました。"),
        ("ikura.html", "/ikura", "お家はいくらで売れる？｜関東の市区町村の地価公示から30秒で目安｜LIFE NOTE", doc_ikura,
         "関東の市区町村で、国の地価公示から、マンション・一戸建て・土地の売れそうな値段の目安を30秒で出します。無料・名前も要りません。")]:
        try:
            d = fn()
            if d: write(fname, url, title, home_cfg(url), d, "doc", desc)
        except Exception as e:
            print("shin_kanto: 前のまま", fname, repr(e))
    # 11/23 owner「全部やり変えて」：地価ランキング（関東・東京23区）を新しい土台で（scripts/shin_chika.py＝月の tools/shin/chika.py の写し・site/shin/rk.js）
    try:
        sys.path.insert(0, os.path.join(R, "scripts")); import shin_chika
        for u in shin_chika.build_kanto(write, S, R, home_cfg):
            sm = os.path.join(S, "sitemap.xml")
            if os.path.exists(sm) and f"{SITE}{u}<" not in open(sm, encoding="utf-8").read():
                x = open(sm, encoding="utf-8").read().replace("</urlset>", f"<url><loc>{SITE}{u}</loc></url></urlset>"); open(sm, "w", encoding="utf-8").write(x)
    except Exception as e:
        print("shin_kanto: 地価ランキングは前のまま", repr(e))
    # 11/23 前のページを新しい土台で作り直す（scripts/shin_yari.py＝月の tools/shin/yari.py の写し。関西と同じ）
    import shin_yari as Y
    REL0 = [["家と土地の相場", "/fudosan-list", "街ごとの売れた値段"], ["地価ランキング", "/chika-kanto", "住宅地の1年の動き"], ["まちランキング", "/ranking", "人口の順位も"], ["実家・空き家", "/jikka/", "売る・片付ける前に"]]
    for fname, title, desc, fn, js in [
        ("sagasu.html", "その予算で、どの街に住める？｜関東329の街を地価公示から｜LIFE NOTE", "関東329の市区町村を、中古マンション・一戸建て・新築・土地の値段の目安（地価公示から）で、予算から選べます。",
         lambda: Y.sagasu(os.path.join(S, "sagasu.html"), REL0), "sg")]:
        try:
            d = fn()
            if d: write(fname, "/" + fname[:-5], title, home_cfg("/" + fname[:-5]), d, js, desc)
        except Exception as e:
            print("shin_kanto: 前のまま", fname, repr(e))
    # 実家・空き家ノート（入口と街ごと）
    try:
        jd = os.path.join(S, "jikka"); os.makedirs(os.path.join(S, "kyu", "jikka"), exist_ok=True)
        ti, de = Y.meta(os.path.join(jd, "index.html"))
        d = Y.jikka_index(os.path.join(jd, "index.html"), "川口市")
        if d: write("jikka/index.html", "/jikka/", ti, home_cfg("/jikka/"), d, "doc", de)
        n = 0
        for f in sorted(os.listdir(jd)):
            if not re.match(r"^[a-z]+-\d+\.html$", f): continue
            ti, de = Y.meta(os.path.join(jd, f))
            d = Y.jikka_town(os.path.join(jd, f), "LIFE NOTE")
            if d: write("jikka/" + f, "/jikka/" + f[:-5], ti, dict(home_cfg("/jikka/"), sell=Y.sell_cfg(1, Y.town_of(d), f[:-5])), d, "doc", de); n += 1
        print("jikka: 新しい形", n)
        sp = os.path.join(jd, "shindan", "index.html")
        if os.path.exists(sp):
            os.makedirs(os.path.join(S, "kyu", "jikka", "shindan"), exist_ok=True)
            ti, de = Y.meta(sp); d = Y.shindan(sp)
            if d: write("jikka/shindan/index.html", "/jikka/shindan/", ti, home_cfg("/jikka/"), d, "doc", de)
    except Exception as e:
        print("shin_kanto: 実家ノートは前のまま", repr(e))
    # 解体（入口・補助金ランキング・市ごと）と空き家の割合ランキング
    try:
        n = 0
        for f in sorted(os.listdir(S)):
            if not re.match(r"^kaitai(-[a-z]+)?\.html$", f): continue
            ti, de = Y.meta(os.path.join(S, f)); d = Y.kaitai(os.path.join(S, f))
            if d: write(f, "/" + f[:-5], ti, home_cfg("/kaitai"), d, "doc", de); n += 1
        print("kaitai: 新しい形", n)
        ti, de = Y.meta(os.path.join(S, "akiya-ranking.html"))
        d = Y.akiya(os.path.join(S, "akiya-ranking.html"), "関東", "川口市", [["実家・空き家ノート", "/jikka/", "街ごとの数字と順番"], ["解体の補助金", "/kaitai-ranking", "市ごとの上限"], ["地価ランキング", "/chika-kanto", "住宅地の1年の動き"], ["まちランキング", "/ranking", "人口の順位も"]])
        if d: write("akiya-ranking.html", "/akiya-ranking", ti, home_cfg("/akiya-ranking"), d, "rk", de)
    except Exception as e:
        print("shin_kanto: 解体・空き家は前のまま", repr(e))
    # 申し込み・リクエストと感想（入力と送る仕組みは前のまま）
    try:  # お得まとめ（関西と同じ入口）
        c = Y.kau_cfg("/otoku", "", "商品・宿へのリンクは広告（PR）です。"); c.pop("desc", None)
        write("otoku.html", "/otoku", "お得まとめ｜セール・値下がり・ふるさと納税・宿の入口｜LIFE NOTE", c, Y.otoku(), "doc", "セール・値下がりした物・ふるさと納税・宿。お得の入口をひとつにまとめました。")
        # 12/5 朝：/otoku が作られているのに sitemap に無く、ryouhou が「関東に無い」と × を出していた（関西は入っている）
        sm = os.path.join(S, "sitemap.xml")
        if os.path.exists(sm):
            x = open(sm, encoding="utf-8").read()
            if "/otoku<" not in x:
                h = re.search(r"<loc>(https?://[^/<]+)", x); h = h.group(1) if h else SITE
                open(sm, "w", encoding="utf-8").write(x.replace("</urlset>", f"<url><loc>{h}/otoku</loc></url></urlset>", 1))
    except Exception as e:
        print("shin_kanto: お得まとめは前のまま", repr(e))
    for f in ("moushikomi.html", "koe.html"):
        try:
            ti, de = Y.meta(os.path.join(S, f)); d = Y.form(os.path.join(S, f))
            if d: write(f, "/" + f[:-5], ti, home_cfg("/" + f[:-5]), d, "doc", de)
        except Exception as e:
            print("shin_kanto: 前のまま", f, repr(e))
    # 11/23 おでかけ1件のページ（/o/*）も新しい土台で（関西と同じ・shin_yari.spot）。前のページは site/kyu/o/ に残る
    try:
        od = os.path.join(S, "o"); os.makedirs(os.path.join(S, "kyu", "o"), exist_ok=True); n = 0
        oc = {"nav": [{"t": "開催中", "ic": "now", "href": "/odekake"}], "menu": {"k": "Odekake", "items": [["関東おでかけ", "/odekake", 1]]},
              "foot": "日程や料金は変わることがあります。出かける前に公式ページで確かめてください。<br>券・宿のリンクの一部は広告です。"}
        import copy as _cp
        for f in sorted(os.listdir(od)):
            if not re.match(r"^[0-9a-f]+\.html$", f): continue
            p_ = os.path.join(od, f)
            try: d = Y.spot(p_)
            except Exception as e:  # 12/22 1枚の形が違うだけで、そこから後ろの100枚あまりが前の形のまま出た → その1枚だけ飛ばす
                print("!! shin_kanto: この1枚は前のまま o/" + f, repr(e)); continue
            if not d: continue
            ti, de = Y.meta(p_)
            _cm = re.search(r'<link rel="canonical" href="https?://[^/\"]+(/o/[0-9a-f]+)"', open(p_, encoding="utf-8").read())  # 12/4 重複の2枚目は正のページの canonical を引き継ぐ
            write("o/" + f, _cm.group(1) if _cm else "/o/" + f[:-5], ti, _cp.deepcopy(oc), d, "doc", de)
            Y.keep_head(p_, p_); n += 1
        print("o: 新しい形", n)
    except Exception as e:
        print("shin_kanto: おでかけ1件は前のまま", repr(e))
    # 11/23 開店・閉店の1店のページ（/kaiten/<日付>-<id>）も新しい土台で（関西と同じ・shin_yari.shop）
    try:
        kd = os.path.join(S, "kaiten"); os.makedirs(os.path.join(S, "kyu", "kaiten"), exist_ok=True); n = 0
        kc = {"nav": [{"t": "開店閉店", "ic": "now", "href": "/kaiten"}], "menu": {"k": "New Shops", "items": [["関東の開店・閉店", "/kaiten", 1]]},
              "foot": "日付・場所は各社の公式の発表をもとにしています。出かける前に公式の発表をご確認ください。"}
        import copy as _cp
        for f in sorted(os.listdir(kd)):
            if not re.match(r"^(?:\d{8}-[0-9a-f]+|kan-[a-z-]+|kouji(?:-[a-z0-9-]+)?)\.html$", f): continue
            p_ = os.path.join(kd, f); d = Y.shop(p_)
            if not d: continue
            ti, de = Y.meta(p_)
            _kc = _cp.deepcopy(kc)
            if f.startswith("kouji"): _kc["foot"] = "日付・広さ・時間は、役所が公開している届け出の書類をもとにした予定です。変わることがあります。"
            write("kaiten/" + f, "/kaiten/" + f[:-5], ti, _kc, d, "doc", de)
            Y.keep_head(p_, p_); n += 1
        print("kaiten 1店: 新しい形", n)
    except Exception as e:
        print("shin_kanto: 開店閉店の1店は前のまま", repr(e))
    # 11/23 買いまわり 1,000円ぽっきり（kaimawari.py が作った前のページ → 新しい土台。前のページは site/kyu/kaimawari.html＝関西も読む）
    try:
        kp = os.path.join(S, "kaimawari.html")
        if os.path.exists(kp):
            kt = Y.old(kp); d = Y.kaimawari(kt)
            if d:
                de = "楽天の買いまわり用に、1,000〜1,199円・送料込み・レビュー1,000件以上・評価4.0以上の物だけを、ジャンルごとに集めました。ポイントの計算つき。"
                c = Y.kau_cfg("/kaimawari", "", "商品へのリンクは楽天アフィリエイトの広告（PR）です。"); c.pop("desc", None)
                write("kaimawari.html", "/kaimawari", "買いまわり 1,000円ぽっきり（送料込み）まとめ｜LIFE NOTE", c, d, "doc", de)
                Y.keep_head(None, kp, only_ld=True, text=kt)
                print("kaimawari: 新しい形")
    except Exception as e:
        print("shin_kanto: 買いまわりは前のまま", repr(e))


def main():
    IT = items()
    if len(IT) < 10:
        print("shin_kanto: おでかけが少ないので書き替えない", len(IT)); return
    base = {"nav": [{"t": "開催中", "ic": "now", "a": "now"}, {"t": "今週末", "ic": "we", "a": "we"}, {"t": "地図", "ic": "map", "a": "map"}, {"t": "泊まり", "ic": "inn", "href": "/tomari"}],
            "menu": {"k": "Odekake", "items": [["関東おでかけ", "/odekake"], ["イルミネーション", "/illumination"], ["紅葉", "/koyo"], ["いまから行ける", "/ima"], ["泊まり", "/tomari"], ["初詣", "/hatsumode"]]},
            "foot": "情報は各公式サイトで確かめてから出かけてください。写真の撮影者は各ページに書いています。<br>券・宿のリンクの一部は広告です。"}
    import copy
    def cfg(cur):
        c = copy.deepcopy(base)
        c["menu"]["items"] = [[t, u] + ([1] if u == cur else []) for t, u in c["menu"]["items"]]
        return c
    data = {"items": IT, "icons": ICONS, "map": MAP}
    ym = f"{TD[:4]}年{int(TD[5:7])}月"
    write("odekake.html", "/odekake", f"関東おでかけリスト【{ym}】｜開催中・今週末のイベント（東京・神奈川・埼玉・千葉・茨城・栃木・群馬）｜LIFE NOTE",
          cfg("/odekake"), data, "odekake",
          "東京・神奈川・埼玉・千葉・茨城・栃木・群馬のおでかけ・イベントを、開催中・今週末・まもなく終了に分けて、公式ページつきでまとめています。写真と地図で探せて、毎日更新しています。")
    for p in PREF:
        n = sum(1 for i in IT if i["p"] == p)
        if not n: continue
        d = dict(data); d["page"] = {"h1": f"{p}のおでかけ・イベント", "sub": f"{FULL[p]}・{n}件", "p": p}
        write(f"odekake-{SLUG[p]}.html", f"/odekake-{SLUG[p]}", f"{p}のおでかけ・イベント（{FULL[p]}）｜開催中・今週末｜LIFE NOTE", cfg("/odekake"), d, "odekake",
              f"{FULL[p]}のおでかけ・イベントを、開催中・今週末・まもなく終了に分けて、公式ページつきでまとめています。写真と地図で探せて、毎日更新しています。")
    # ---------- イルミネーション・紅葉（関西と同じ形） ----------
    il, ky = [], []
    for x in rd("data", "illumi.json")["items"]:
        e, s_ = (x.get("end") or "2027-03-31")[:10], (x.get("start") or "")[:10]
        if x.get("pref") not in FULL or not s_ or e < TD: continue
        it = {"t": x["name"], "u": x.get("url", ""), "p": x["pref"], "s": s_, "e": e, "a": x.get("city", ""), "v": x.get("venue", ""), "k": "light"}
        if x.get("free"): it["f"] = 1
        if x.get("hours"): it["h"] = x["hours"]
        if x.get("fee"): it["fe"] = x["fee"]
        il.append(ENRICH(it, x["name"], x.get("venue", "")))
    # 12/23 おでかけの方にだけ入っているイルミも一覧に載せる（けやきひろば・かわち・妙義山など約30件が抜けていた）。同じ物は1つだけ
    il += _illumi_hoka(IT, il, TD)
    for x in rd("data", "koyo.json")["items"]:
        e, s_ = (x.get("end") or x.get("start") or "")[:10], (x.get("start") or "")[:10]
        if x.get("pref") not in FULL or not s_ or e < TD: continue
        it = {"t": x["name"], "u": x.get("url", ""), "p": x["pref"], "s": s_, "e": e, "a": x.get("city", ""), "v": x.get("venue", ""), "k": "koyo"}
        if x.get("hours"): it["h"] = x["hours"]
        if x.get("fee"): it["fe"] = x["fee"]
        if x.get("free") or (x.get("fee") or "").startswith("無料"): it["f"] = 1
        ky.append(ENRICH(it, x["name"], x.get("venue", "")))
    def prange(t):
        mm = re.findall(r"(\d+)月(上旬|初旬|中旬|下旬|末)?", t or "")
        if not mm: return None
        today = datetime.date.fromisoformat(TD)
        def d(mo, k, end):
            mo = int(mo); y = today.year + (1 if mo < 6 <= today.month else -1 if mo >= 6 > today.month else 0)  # 1/1 年が変わると、終わった秋の見頃が次の秋（2027-11）の予定に化けた → 1〜5月は、秋は去年の事
            a, b = {"上旬": (1, 10), "初旬": (1, 10), "中旬": (11, 20), "下旬": (21, 0), "末": (21, 0), "": (1, 0)}[k]  # 旬が無い＝その月まるごと
            if end and b == 0: return datetime.date(y + mo // 12, mo % 12 + 1, 1) - datetime.timedelta(days=1)
            return datetime.date(y, mo, b if end else a)
        return d(*mm[0], False), d(*mm[-1], True)
    for x in rd("data", "meisho.json")["items"]:
        r = prange(x.get("peak"))
        if x.get("pref") not in FULL or not r or r[1].isoformat() < TD: continue
        it = {"t": x["name"], "u": x.get("url", ""), "p": x["pref"], "s": r[0].isoformat(), "e": r[1].isoformat(), "a": x.get("city", ""), "v": "", "k": "koyo", "pk": x.get("peak", "")}
        if x.get("fee"): it["fe"] = x["fee"]
        if (x.get("fee") or "").startswith("無料"): it["f"] = 1
        if x.get("note"): it["hk"] = x["note"]
        ky.append(ENRICH(it, x["name"], x.get("city", "")))
    print("illumination", len(il), "koyo", len(ky))
    if il:
        write("illumination.html", "/illumination", "関東イルミネーション2026-2027｜開催中・無料・今週末（東京・神奈川・埼玉・千葉・茨城・栃木・群馬）｜LIFE NOTE", cfg("/illumination"),
              dict(data, items=il, page={"h1": "関東のイルミネーション", "sub": f"2026-2027・{len(il)}か所", "st": "pref"}), "odekake",
              f"関東のイルミネーション{len(il)}か所を、開催中・これから・無料に分けて、公式ページつきでまとめています。地図と写真で探せて、毎日更新しています。")
        write("illumination-muryo.html", "/illumination-muryo", "関東の無料イルミネーション2026-2027｜LIFE NOTE", cfg("/illumination"),
              dict(data, items=il, page={"h1": "関東の無料イルミネーション", "sub": f"2026-2027・{sum(1 for i in il if i.get('f'))}か所", "st": "pref", "free": 1}), "odekake",
              "関東の無料で見られるイルミネーションを、開催中・これからに分けてまとめています。")
        # 11/25 関西と同じく無料イルミも sitemap に（前は作るだけで載っていなかった）
        try:
            sm = os.path.join(S, "sitemap.xml"); x = open(sm, encoding="utf-8").read()
            if "/illumination-muryo<" not in x:
                h = re.search(r"<loc>(https?://[^/<]+)", x); h = h.group(1) if h else SITE
                open(sm, "w", encoding="utf-8").write(x.replace("</urlset>", f"<url><loc>{h}/illumination-muryo</loc></url></urlset>", 1))
        except Exception as e:
            print("shin_kanto: 無料イルミの sitemap は前のまま", repr(e))
        for p in PREF:
            ni = sum(1 for i in il if i["p"] == p)
            if not ni: continue
            write(f"illumination-{SLUG[p]}.html", f"/illumination-{SLUG[p]}", f"{p}のイルミネーション2026-2027（{FULL[p]}）｜LIFE NOTE", cfg("/illumination"),
                  dict(data, items=il, page={"h1": f"{p}のイルミネーション", "sub": f"2026-2027・{ni}か所", "p": p, "st": "pref", "pr": YADO_PR(p, "イルミネーション")}), "odekake",
                  f"{FULL[p]}のイルミネーション{ni}か所を、開催中・これから・無料に分けてまとめています。")
    if True:  # 1/1 0件の時も作る（作らないと koyo.py の古い形がそのまま出た）
        write("koyo.html", "/koyo", "関東の紅葉2026｜見頃とライトアップ（東京・神奈川・埼玉・千葉・茨城・栃木・群馬）｜LIFE NOTE", cfg("/koyo"),
              dict(data, items=ky, page={"h1": "関東の紅葉", "sub": f"見頃とライトアップ・{len(ky)}か所", "st": "pref"}), "odekake",
              f"関東の紅葉の名所と夜のライトアップ{len(ky)}か所を、見頃の時期・料金・時間つきでまとめています。地図と写真で探せて、毎日更新しています。")

    # ---------- いまから行ける（関西 /ima と同じ形：いる場所から近い順・きょう開いている所） ----------
    im, seen, dup = [], set(), []
    for src in (IT, il, ky):
        for x in src:
            if not x.get("xy") or x["s"] > TD or x["e"] < TD: continue
            if tobi(x, TD) is False: continue
            if (_kaisaibi().get(re.sub(r'\s+', '', x.get('t', ''))) or {}).get('ima') is False: continue  # 完全予約制など「いまから」行けない
            k = re.sub(r"\s+", "", x["t"])
            if k in seen: continue
            # 12/22 公式URL・会期・場所（500m以内）が同じで名前も似ている物は、名前違いの同じ催し（よみうりランド・草津・春節燈花などが2回並んでいた）。同じURLでも会場が違う物は残す
            g = re.sub(r"イルミネーション|202\d(?:-202\d)?|第\d+回|[\s・（）()＆&～〜~-]", "", x["t"]); g = {g[q:q + 2] for q in range(len(g) - 1)}
            if x.get("u") and any(o[0] == (x["u"], x["s"], x["e"]) and abs(o[1][0] - x["xy"][0]) + abs(o[1][1] - x["xy"][1]) < .5 and len(g & o[2]) >= .5 * max(1, min(len(g), len(o[2]))) for o in dup): continue
            dup.append(((x.get("u"), x["s"], x["e"]), x["xy"], g)); seen.add(k)
            it = dict(x); it["ll"] = [round(37.15 - (x["xy"][1] - 27) / 100, 4), round((x["xy"][0] - 10) / 81 + 138.4, 4)]
            _tm = (datetime.date.fromisoformat(TD) + datetime.timedelta(days=1)).isoformat()
            if tobi(x, _tm) is False: it["no"] = [_tm]  # 12/22 21時からは「あした開いている所」になる → あした休みの所を list.js が外す
            c = shimari(x['t'])
            if c and not it.get('h'): it['c'] = c
            im.append(it)
    if len(im) >= 10:
        import shin_kanto_lists as SL
        c = cfg("/ima"); c["nav"] = SL.ODE_NAV("/ima")
        write("ima.html", "/ima", "いまから行ける関東のおでかけ｜近い順・きょう開いている所｜LIFE NOTE", c,
              {"items": im, "icons": ICONS, "page": {"h1": "いまから行けるおでかけ", "sub": "きょう開いている所を、近い順に", "near": 1, "K": KINDS(im), "cnt": "か所", "seg": False,
                                                     "none": "この時間で行ける所は見つかりませんでした。「1時間半」「すべて」でもう少し遠くまで探せます。", "also": TM.menu([a for a in SL.ALSO if a[1] != "/ima"], TD),
                                                     "note": "かかる時間は直線距離から出した目安です（電車と歩きを合わせたおおよその時間）。本当の行き方は「行き方」から Google マップで。開いている時間は出かける前に公式で確かめてください。"}},
              "list", f"いる場所といまの時刻から、きょう開いている関東のおでかけ{len(im)}か所を近い順に並べます。30分・1時間・1時間半で行ける所がすぐ分かります。")

    # ---------- 11/23 関西と同じ：紅葉の都県・初詣・泊まり・まちランキング（scripts/shin_kanto_lists.py） ----------
    try:
        sys.path.insert(0, os.path.join(R, "scripts"))
        import shin_kanto_lists as SL
        SL.KI = lambda rows: TM.menu(rows, TD)
        SL.THEMA = TM.pages("関東", "LIFE NOTE", [x for x in items(400) if x.get("o")], rd("data", "odekake_more.json").get("rows"), TD)
        SL.build(write, cfg, IT, il, ky, ICONS, KINDS, R, S, TD, PREF, FULL, SLUG)
        print("終わった行事のまとめ", TM.owatta(S, TD, {x[0] for x in SL.THEMA}))
    except Exception as e:
        print("shin_kanto: 初詣・泊まり・まちランキングは前のまま", repr(e))

    # ---------- 開店・閉店（scripts/kaiten.py の決まりをそのまま使う：ジャンル・初出店・場所の写真） ----------
    try:
        sys.path.insert(0, os.path.join(R, "scripts"))
        import kaiten as K
        GC = {"カフェ": "#8A5A3B", "パン・スイーツ": "#C2557A", "ごはん": "#C0532B", "スーパー・コンビニ": "#2E8B6E", "ドラッグ・薬": "#2F7D9A", "服・雑貨": "#5B4B8A",
              "美容・からだ": "#B7862A", "遊び・体験": "#3B5BA5", "泊まる": "#6B4F8F", "車・家電": "#4F6681", "施設": "#6F8C68", "その他": "#6E6E73"}
        _op = os.path.join(R, "data", "kaiten_ogp.json")
        OGP = json.load(open(_op, encoding="utf-8")) if os.path.exists(_op) else {}
        # 12/6 PC で見たら「店舗検索」の文字だけの絵（サイト共通の絵）が開店の写真に出ていた → サイト全体で使い回しの絵（ogp.png・shop.jpg・logo など）や、2店以上で同じ絵は使わない
        import collections as _co; _ogc = _co.Counter(v.get("img") for v in OGP.values() if isinstance(v, dict) and v.get("img"))
        OGP = {k: v for k, v in OGP.items() if isinstance(v, dict) and v.get("img") and _ogc[v["img"]] < 2 and not re.search(r"/(common|shared|share|icon|logo)[^/]*/|/(shop|logo|default|noimage|no_image|ogp_comimg)[^/]*\.(png|jpe?g|webp|gif)(\?|$)", v["img"], re.I)}
        def _intro(d, n):
            import unicodedata as _u
            # 12/28 「【暮らしのエッセンス】をコンセプトに」のように後ろが助詞なら、かっこの中の言葉を残す
            d = re.sub(r"【[^】]{0,40}】|\[[^\]]{0,40}\]", "", re.sub(r"【([^】]*)】(?=[にのをがはでへ][^ぁ-ん])|【([^】]*)】(?=をコンセプト)", lambda m: m.group(1) or m.group(2), _u.normalize("NFKC", d or ""))).strip()
            d = re.sub(r"^.{0,80}?のプレスリリース[（(][^）)]{0,40}[）)]\s*", "", d)  # PR TIMES の「〇〇のプレスリリース（日時）」
            d = re.sub(r"^[^。]{0,160}?(株式会社|有限会社|合同会社|グループ|ホールディングス)[^。]{0,160}?は、", "", d)
            if len(d) < 20 or re.search(r"(?i)not found|404|ページが見つかりません|お探しのページ|ページは存在しません|エラーが発生|javascript|cookie|アクセスが集中|ログインしてください|ブラウザ", d): return ""  # 12/25 関西 lists.py と同じ（読み取り失敗の文は出さない）
            # 12/25 発表元が求人のページの時、「アルバイト募集システムを停止」が店の紹介に出ていた（12/18 に直した物が 12/19 の戻しで消えていた）
            d = "".join(z for z in re.split(r"(?<=[。！!])", d) if not re.search(r"求人|スタッフ(大)?募集|アルバイト|採用情報|一緒に働|システムメンテナンス|ご不便を?おかけ|ご迷惑を?おかけ|ご応募", z))
            if len(d) < 20: return ""
            out = ""
            for z in re.split(r"(?<=[。！!])", d):
                if len(out) + len(z) > 110: break
                out += z
            return (out or d[:100].rstrip("、 ") + "…").strip()
        kt = []
        for x in sorted([x for x in K.items_all() if K.bucket(x)], key=lambda x: x["d"]):
            b = K.bucket(x); g, _ = K.genre(x); h = K.hatsu(x); v = K.vphoto(x); d = datetime.date.fromisoformat(x["d"])
            lab = {"open": "開店", "pop": "期間限定", "close": "閉店"}[x["k"]]
            wd = "月火水木金土日"[d.weekday()]
            it = {"t": x["n"], "p": x["p"], "a": x.get("pl") or "", "k": g, "w": b, "u": x["u"], "ub": "公式の発表を見る", "id": K.slug(x),
                  "d": f"{d.month}/{d.day}（{wd}）{lab}", "hk": K.ptc(x),
                  "bg": (h or lab) if b != "close" else "閉店", "bgc": "off" if b == "close" else ("pop" if not h else ""),
                  "rows": [r for r in [["日", f"{d.month}月{d.day}日（{wd}）{lab}" + (f"〜{x['end']}" if x.get("end") else "")], ["場所", x.get("pl") or x["p"]], ["時間", x.get("tm") or ""]] if r[1]],
                  "mq": (x.get("pl") or "") + " " + x["n"], "big": ("あと" + str((d - datetime.date.fromisoformat(TD)).days) + "日で" + lab if x["d"] > TD else ("きょう" + lab if x["d"] == TD else ""))}
            if os.path.exists(os.path.join(S, "kaiten", it["id"] + ".html")): it["sp"] = "/kaiten/" + it["id"]
            # 11/23 夜の見回り：日がまだ発表されていない店（fuzzy＝「2027年3月」）が日付の欄で 3/1 になっていた → 「3月予定（日は未発表）」と書く。期間限定の終わりも「〜12/13」の形に
            if x.get("fuzzy"):
                fz = x["fuzzy"]; _sg = jiki_sugi(x, TD); it["d"] = re.sub(r"^\d{4}年", "", fz) + ("の予定だった店（開いた日は未発表）・" if _sg else "予定（日は未発表）・") + lab; it["big"] = ""
                it["rows"] = [r for r in [["日", fz + ("の予定でした（開いた日は発表されていません）" if _sg else "予定（日はまだ発表されていません）")], ["場所", x.get("pl") or x["p"]], ["時間", x.get("tm") or ""]] if r[1]]
            elif x.get("end"):
                _e = datetime.date.fromisoformat(x["end"]); it["rows"][0][1] = it["rows"][0][1].replace("〜" + x["end"], f"〜{_e.month}月{_e.day}日")
            if v: it.update({"im": v["img"], "cr": v["cr"], "cu": v.get("page", "")})
            # 12/4 owner「写真少なすぎ・紹介する気ある？一つ一つ」：公式の発表の絵と紹介文（scripts/kaiten_ogp.py が集める・関西と同じ）
            og = OGP.get(x["u"]) or {}
            if og.get("img"):
                it.update({"im": og["img"], "cr": og.get("site", "発表元") + "（公式の発表より）", "cu": x["u"]}); it.pop("th", None)
            intro = _intro(og.get("desc", ""), x["n"])
            if it["id"][:8] != d.strftime("%Y%m%d"): it["dd"] = d.strftime("%Y%m%d")  # 12/22 開店日が変わった店はアドレスの日付（id）が古いまま → 本当の日は dd
            if it.get("dd") and re.search(r"\d月\d+日", intro) and f"{d.month}月{d.day}日" not in intro: intro = ""  # 12/22 変わる前の日付の発表文は出さない
            if intro and len(it.get("hk") or "") < 40 and not (K.shosai(x["n"], x.get("d", ""), x) or {}).get("what"): it["hk"] = intro
            kt.append(it)
        # 12/4 同じ日・同じ店名（公式と PR TIMES の両方から入った物）は1つに。画面（list.js）だけで消していたので、上の件数・タブ・下の一覧の数が合わなかった
        def _nm(t):
            import unicodedata as _u
            return re.sub(r'店$', '', re.sub(r'[\s・]', '', _u.normalize('NFKC', str(t or '')))).lower()
        _seen, _out = {}, []
        for _x in kt:
            _k = (str(_x.get('dd') or _x.get('id', ''))[:8], _x['w'], _nm(_x['t']))
            _o = _seen.get(_k)
            if not _o: _seen[_k] = _x; _out.append(_x); continue
            if not _o.get('im') and _x.get('im'): _o.update({k: _x[k] for k in ('im', 'cr', 'cu', 'th') if k in _x})
            if len(_x.get('hk') or '') > len(_o.get('hk') or '') and not str(_x.get('hk')).startswith('同じ日に'): _o['hk'] = _x['hk']
        kt = _out
        kt = _kt_group(kt)
        kt.reverse()
        if kt:
            cn = {k: sum(1 for x in kt if _kw(x) == k) for k in ("soon", "done", "close")}  # 12/20 手本：ホームの板とページの「これから」をそろえる（過ぎた店はページと同じに「開いた」）
            c = cfg("/kaiten")
            c["nav"] = [{"t": "これから", "ic": "now", "a": "w=soon"}, {"t": "開いた", "ic": "we", "a": "w=done"}, {"t": "閉まる", "ic": "down", "a": "w=close"}, {"t": "保存", "ic": "star", "a": "fav"}]
            c["menu"] = {"k": "New Shops", "items": [["関東の開店・閉店", "/kaiten", 1]]}
            c["foot"] = "各社の公式の発表（プレスリリース・お店のお知らせ）から集めています。写真はお店の入る建物・場所の写真で、撮影者を各ページに書いています。"
            write("kaiten.html", "/kaiten", "関東の開店・閉店ニュース｜新しいお店・閉まるお店を公式の発表で｜LIFE NOTE", c,
                  {"items": kt, "icons": ICONS, "page": {"h1": "関東の開店・閉店", "sub": "新しいお店・閉まるお店を、公式の発表で", "view": "list", "fav": 1, "id": "kaiten",
                                                         "K": {g: [g, GC[g]] for g in GC if any(x["k"] == g for x in kt)},
                                                         "dl": f"毎日更新・<b>{len(kt)}</b>件", "tabs": [["soon", f"これから {cn['soon']}", "w", "soon"], ["done", f"開いた {cn['done']}", "w", "done"], ["close", f"閉まる {cn['close']}", "w", "close"]],
                                                         "also": [["あの工事、何ができる？", "/kaiten/kouji"]]}},
                  "list", f"東京・神奈川・埼玉・千葉など関東の新しいお店・閉まるお店を、各社の公式の発表から毎日集めています。これから{cn['soon']}件・開いた{cn['done']}件・閉まる{cn['close']}件。")
            # 12/5 今週オープンのお店（関西 lists.py と同じ・きょうから7日・3店より少ない週は作らない）
            _t0 = datetime.date.today(); _t1 = _t0 + datetime.timedelta(days=6)
            kw = [x for x in kt if x["w"] == "soon" and re.match(r"\d{8}", str(x.get("id", ""))) and _t0.strftime("%Y%m%d") <= str(x.get("dd") or x["id"])[:8] <= _t1.strftime("%Y%m%d")]
            kw.sort(key=lambda x: str(x.get("dd") or x["id"])[:8])
            if len(kw) >= 3:
                _r = f"{_t0.month}/{_t0.day}〜{_t1.month}/{_t1.day}"
                c = cfg("/kaiten-week")
                c["nav"] = [{"t": "開店閉店", "ic": "now", "href": "/kaiten"}, {"t": "今週", "ic": "we", "href": "/kaiten-week", "cur": 1}]
                c["menu"] = {"k": "New Shops", "items": [["関東の開店・閉店", "/kaiten"], ["今週オープンのお店", "/kaiten-week", 1]]}
                write("kaiten-week.html", "/kaiten-week", f"今週オープンのお店（{_r}）｜関東の新しいお店{len(kw)}店｜LIFE NOTE", c,
                      {"items": kw, "icons": ICONS, "page": {"h1": "今週オープンのお店", "sub": f"関東・{_r}・{len(kw)}店", "view": "list", "fav": 1, "id": "kaiten-week",
                                                             "K": {g: [g, GC[g]] for g in GC if any(x["k"] == g for x in kw)}, "dl": "毎日更新", "also": [["関東の開店・閉店（すべて）", "/kaiten"]]}},
                      "list", f"東京・神奈川・埼玉・千葉など関東で今週（{_r}）オープンするお店{len(kw)}店を、日付順に。各社の公式の発表から毎日集めています。")
                # 12/6 /kaiten-week がサイトマップにもトップにも無かった
                sm = os.path.join(S, "sitemap.xml")
                if os.path.exists(sm):
                    x = open(sm, encoding="utf-8").read()
                    if "/kaiten-week<" not in x:
                        h = re.search(r"<loc>(https?://[^/<]+)", x); h = h.group(1) if h else SITE
                        open(sm, "w", encoding="utf-8").write(x.replace("</urlset>", f"<url><loc>{h}/kaiten-week</loc></url></urlset>", 1))
    except Exception as e:
        print("shin_kanto: 開店・閉店は前のまま", repr(e))

    # ---------- おかいもの（関西 /shin/kau と同じ形・値段は site/okai-shin.json） ----------
    try:
        d = json.load(open(os.path.join(S, "okai-shin.json"), encoding="utf-8"))
        if len(d.get("cats", [])) >= 10:
            from okai_home import ICON
            from okai_v4 import GROUPS  # 12/4 種類を増やした：分け方は okai_v4 の1か所（関西 tools/shin/kau.py も同じ）
            have = {c_["k"] for c_ in d["cats"]}
            d["ic"] = {k: v for k, v in ICON.items() if k in have}
            for _k in have - set(d["ic"]):  # 絵の無い種類（夜が足した物）は買い物袋の絵
                d["ic"][_k] = '<path d="M5 8h14l-1 12.5H6z"/><path d="M9 8V6a3 3 0 0 1 6 0v2"/>'
            d["groups"] = [[g, [k for k in ks if k in have]] for g, ks in GROUPS]
            _rest = sorted(have - {k for _, ks in GROUPS for k in ks})
            if _rest:  # 分けていない種類も出す（足した物が隠れないように）
                d["groups"].append(["ほか", _rest])
            d["groups"] = [g for g in d["groups"] if g[1]]
            d["live"] = "/okai-shin.json"
            c = {"nav": [{"t": "品物", "ic": "find", "a": "find"}, {"t": "値下がり", "ic": "down", "a": "drop"}, {"t": "いつもの物", "ic": "star", "a": "my"}, {"t": "ふるさと納税", "ic": "gift", "href": "/furusato"}],
                 "menu": {"k": "Shopping", "items": [["日用品の値段くらべ", "/okaimono", 1], ["ふるさと納税", "/furusato"], ["本当に安い？", "/nesage"], ["今までのおかいものの画面", "/kyu/okaimono"]]},
                 "foot": "値段：楽天市場・Yahoo!ショッピングで調べた送料込みの値段（調べた時のもの。お店で変わることがあります）。Amazonは値段を自動で調べられないため、押すとAmazonの検索が開きます。<br>このページのお店へのリンクは広告（PR）です。"}
            write("okaimono.html", "/okaimono", "日用品の値段くらべ（楽天・Yahoo!の送料込み）｜LIFE NOTE", c, d, "kau",
                  f"ティッシュ・トイレットペーパー・おむつ・洗剤・水・お米など{len(d['cats'])}種類を、楽天とYahoo!ショッピングの送料込みの値段で、1Lあたり・1枚あたりに直して比べています。Amazonも同じ画面から見られます。広告（PR）を含みます。")
    except Exception as e:
        print("shin_kanto: おかいものは前のまま", repr(e))

    docs()
    furu()
    ie_kanto()
    # ---------- 表紙 ----------
    now = [x for x in IT if x["s"] <= TD <= x["e"] and tobi(x, TD) is not False]
    pc = {p: sum(1 for x in now if x["p"] == p) for p in PREF}
    ph = [x for x in sorted(now, key=lambda x: ((1 if (x.get("k") == "light" and not x.get("nt")) or (x.get("k") == "koyo" and not x.get("wm")) else 0), -(x.get("vb") or 0)//6, x["e"])) if x.get("im") and not (x.get("k") == "koyo" and not "09-01" <= TD[5:] <= "12-15")]  # 12/26 冬の「いま見頃」に紅葉を出さない
    top, used = [], set()
    while len(top) < 8 and ph:
        for p in PREF:
            c_ = next((x for x in ph if x["p"] == p and x["t"] not in used), None)
            if c_ and len(top) < 8: top.append({k: c_[k] for k in ("t", "p", "e", "im", "th", "o") if k in c_}); used.add(c_["t"])
        if all(x["t"] in used for x in ph): break
    towns = len([f for f in os.listdir(os.path.join(S, "machi")) if f.endswith(".html")]) if os.path.isdir(os.path.join(S, "machi")) else 0
    kaiten = 0
    try:
        kaiten = len(re.findall(r'class="kc', open(os.path.join(S, "kaiten.html"), encoding="utf-8").read()))
    except Exception:
        pass
    go = [{"t": "関東のおでかけ・イベント", "s": "開催中・今週末・まもなく終わる", "n": str(len(now)), "nu": "開催中", "u": "/odekake", "ic": "now"},
          {"t": "家と土地の相場", "s": f"{towns}の街の地価の動き" if towns else "街の地価の動き", "n": str(towns or ""), "nu": "街", "u": "/fudosan-list", "ic": "find"},
          {"t": "日用品の値段くらべ", "s": "楽天・Yahoo!を1つの画面で", "n": "", "nu": "", "u": "/okaimono", "ic": "yen"},
          {"t": "開店・閉店", "s": "新しいお店・閉まるお店", "n": "", "nu": "", "u": "/kaiten", "ic": "buy"}]
    more = [["関東のイルミネーション", "/illumination"], ["関東の紅葉", "/koyo"], ["いまから行けるおでかけ", "/ima"], ["泊まりで行くおでかけ", "/tomari"],
            ["関東の初詣", "/hatsumode"], ["関東まちランキング", "/ranking"], ["実家・空き家", "/jikka/"], ["ふるさと納税", "/furusato"]]
    c = copy.deepcopy(base)
    c["nav"] = [{"t": "おでかけ", "ic": "now", "href": "/odekake"}, {"t": "家と土地", "ic": "find", "href": "/fudosan-list"}, {"t": "おかいもの", "ic": "yen", "href": "/okaimono"}, {"t": "地図", "ic": "map", "a": "map"}]
    c["menu"] = {"k": "Life Note", "items": [["トップ", "/", 1], ["おでかけ", "/odekake"], ["家と土地", "/fudosan-list"], ["おかいもの", "/okaimono"], ["開店・閉店", "/kaiten"]]}
    c["foot"] = "おでかけの券・宿と、おかいもののリンクには広告（PR）があります。"
    # 11/19 23:16 owner「表紙ほぼおでかけ」「Appleっぽくもない」→ 関西と同じ apple.com の形（cover2.js）。地図は表紙に置かない
    RK = {"koyo": 0, "flower": 1, "spot": 2, "animal": 3, "play": 4}
    def pick_ph(f, n):
        r, u = [], set()
        for x in sorted(now, key=lambda x: (RK.get(x.get("k"), 9), (1 if (x.get("k") == "light" and not x.get("nt")) or (x.get("k") == "koyo" and not x.get("wm")) else 0), -(x.get("vb") or 0)//6, x["e"])):
            if x.get("im") and f(x) and x["im"] not in u: r.append({k: x[k] for k in ("t", "p", "e", "im", "th", "o") if k in x}); u.add(x["im"])
            if len(r) >= n: break
        return r
    tw = []
    try:
        # 11/23 地価ランキングを新しい土台にしたので、上の3つは kyu/ に残した前のページから読む（表紙の「地価が1年で上がった街」が空だった）
        _cp = os.path.join(S, "kyu", "chika-kanto.html")
        ck = open(_cp if os.path.exists(_cp) else os.path.join(S, "chika-kanto.html"), encoding="utf-8").read()
        for m in re.finditer(r'<a href="/machi/([\w-]+)"[^>]*><span class="no">\d+</span><span class="nm">([^<]+)<small>[^<]*</small></span>.*?<span class="v"[^>]*>\+?(-?[\d.]+)%', ck):
            tw.append({"n": m.group(2), "r": float(m.group(3)), "id": m.group(1)})
            if len(tw) >= 3: break
    except Exception:
        pass
    ks = []
    try:
        od_ = json.load(open(os.path.join(S, "okai-shin.json"), encoding="utf-8")); from okai_home import ICON
        KS = {c_["k"]: c_ for c_ in od_["cats"]}
        ks = [{"k": k, "nm": KS[k]["nm"], "unit": KS[k]["unit"], "u": KS[k]["o"][0]["u"], "ic": ICON.get(k, ""), "img": KS[k]["o"][0].get("img", "")} for k in ("rice", "water", "tissue") if k in KS and KS[k].get("o")]  # 12/4 表紙の扉に品物の写真
        nkau = len(od_["cats"])
    except Exception:
        nkau = 0
    ktl = locals().get("kt") or []
    ka = next(({k: x[k] for k in ("t", "a", "d", "im", "big", "sp", "p") if k in x} for x in reversed(ktl) if x["w"] == "soon" and x.get("im")), None)
    hero = pick_ph(lambda x: True, 5)
    ko = (pick_ph(lambda x: x.get("k") == "koyo" and x.get("im") not in {q["im"] for q in hero}, 1) or pick_ph(lambda x: x.get("k") == "koyo", 1) or [None])[0]
    # 12/6 トップが Google に未登録（HTML の字 535字）→ 今週の中身を HTML にも（ix.week・関西と同じ）
    try:
        from ix import week as _week
        _tw5 = []
        for m in re.finditer(r'<a href="/machi/([\w-]+)"[^>]*><span class="no">\d+</span><span class="nm">([^<]+)<small>[^<]*</small></span>.*?<span class="v"[^>]*>\+?(-?[\d.]+)%', ck if "ck" in dir() else ""):
            _tw5.append({"n": m.group(2), "r": float(m.group(3)), "id": m.group(1)})
            if len(_tw5) >= 5: break
        _wk = _week(IT, ktl, _tw5 or tw, (od_ if "od_" in dir() else {}).get("cats") or [], TD, "関東")
    except Exception as _e:
        print("wk", _e); _wk = None
    try:
        from ix import answers as _ans
        _an = _ans(IT, TD, tobi)
    except Exception as _e:
        print("ans", _e); _an = None
    c["nav"] = [{"t": "おでかけ", "ic": "now", "href": "/odekake"}, {"t": "家と土地", "ic": "find", "href": "/fudosan-list"}, {"t": "おかいもの", "ic": "yen", "href": "/okaimono"}, {"t": "開店閉店", "ic": "buy", "href": "/kaiten"}]
    c["menu"] = {"k": "Life Note", "items": [["トップ", "/", 1], ["おでかけ", "/odekake"], ["家と土地", "/fudosan-list"], ["おかいもの", "/okaimono"], ["開店・閉店", "/kaiten"]]}
    write("index.html", "/", "LIFE NOTE（ライフノート）｜関東の今週末のおでかけ・新しいお店・家と土地の値段", c,
          {"od": {"n": len(now), "ph": hero}, "ie": {"n": towns, "tw": tw}, "kau": {"n": nkau, "ks": ks},
           "kai": {"n": sum(1 for x in ktl if x["w"] == "soon"), "x": ka, "l": (lambda L, S=set(): [y for y in L if not (y["im"] in S or S.add(y["im"]))][:6])([{k: x[k] for k in ("t", "d", "im", "sp", "p", "big") if k in x} for x in reversed(ktl) if x["w"] == "soon" and x.get("im") and x.get("sp") and (not ka or x.get("sp") != ka.get("sp"))])}, "ko": None if not "09-01" <= TD[5:] <= "12-15" else ko,  # 12/4 表紙に「もうすぐ開くお店」の写真6つ
           "ft": [["おでかけ", [["関東のおでかけ", "/odekake"], ["イルミネーション", "/illumination"], ["紅葉", "/koyo"], ["いまから行ける", "/ima"], ["泊まりで行く", "/tomari"], ["初詣", "/hatsumode"]]],
                  ["家と土地", [["家と土地の相場", "/fudosan-list"], ["地価ランキング", "/chika-kanto"], ["まちランキング", "/ranking"], ["家を売る前に", "/uru"], ["いくらで売れる？", "/ikura"], ["家を買いたい", "/sagasu"], ["実家・空き家ノート", "/jikka/"], ["3問でわかる実家の診断", "/jikka/shindan/"], ["解体・片付けの費用", "/kaitai"], ["解体の補助金", "/kaitai-ranking"], ["空き家が多い街", "/akiya-ranking"]]],
                  ["おかいもの", [["日用品の値段くらべ", "/okaimono"], ["値下がりした物", "/nesage"], ["ふるさと納税", "/furusato"], ["開店・閉店ニュース", "/kaiten"], ["今週オープンのお店", "/kaiten-week"]]],
                  ["このサイト", [["相談・申し込み", "/moushikomi"], ["リクエスト・感想", "/koe"], ["プライバシーポリシー", "/privacy"], ["運営者情報", "/about"], ["お問い合わせ", "/contact"]]]],
           "sns": [["Instagram", "https://www.instagram.com/usagichan_ai_si/"], ["Threads", "https://www.threads.com/@usagichan_ai_si"], ["X", "https://x.com/ai_usagichan"]], "wk": _wk, "ans": _an},
          "cover2", f"関東（東京・神奈川・埼玉・千葉・茨城・栃木・群馬）の開催中のおでかけ・イベント{len(now)}件、もうすぐ開く新しいお店、街の地価と家の値段、日用品のいちばん安い値段を、公式の発表と数字で毎日更新。")
    # 12/6 わたしの街（関西 tools/shin/mine.py の写し＝shin_mine.py）
    try:
        import shin_mine
        _ie = json.loads(html.unescape(re.search(r'id="d" type="application/json">(.*?)</script>', open(os.path.join(S, "fudosan-list.html"), encoding="utf-8").read(), re.S).group(1)).replace("<\\/", "</"))
        print("mine", shin_mine.build(IT, ktl, _ie["towns"], TD, os.path.join(S, "shin", "mine.json")))
        try:
            _gm = json.loads(html.unescape(re.search(r'id="d" type="application/json">(.*?)</script>', open(os.path.join(S, "nenmatsu.html"), encoding="utf-8").read(), re.S).group(1)).replace("<\\/", "</"))["items"]
        except Exception:
            _gm = []
        print("q", shin_mine.build_q(IT, ktl, _ie["towns"], _gm, TD, os.path.join(S, "shin", "q.json")))
    except Exception as _e:
        print("mine", _e)


def ie_kanto():
    """家と土地の相場（関西 /shin/ie と同じ ie.js）。11/19 owner「その他も本気でやり直せ」→ 前の関東不動産リスト（古い形）をやめる。
    数字：site/assets/towns.json（地価公示・順位・位置）＋ scripts/toukei_kanto.json（国勢調査・住宅土地統計）。関東は売れた値段（レインズ）がまだ無い。"""
    try:
        towns = json.load(open(os.path.join(S, "assets", "towns.json"), encoding="utf-8"))
        tk = json.load(open(os.path.join(R, "scripts", "toukei_kanto.json"), encoding="utf-8"))
        jis = json.load(open(os.path.join(R, "scripts", "jis_kanto.json"), encoding="utf-8"))
        PF = {"東京": "東京都", "神奈川": "神奈川県", "埼玉": "埼玉県", "千葉": "千葉県", "茨城": "茨城県", "栃木": "栃木県", "群馬": "群馬県"}
        PJ = {"東京": "13000", "神奈川": "14000", "埼玉": "11000", "千葉": "12000", "茨城": "08000", "栃木": "09000", "群馬": "10000"}
        PA = {}
        for p_ in PF:
            s_ = tk.get(PJ[p_], {})
            PA[p_] = {"m": None, "h": None, "t": None, "pop": round((s_["p25"] / s_["p20"] - 1) * 100, 1) if s_.get("p20") else None,
                      "ak": round(s_["a23"] / s_["j23"] * 100, 1) if s_.get("j23") else None}
        out = []
        for t_ in towns:
            x = {k: t_.get(k) for k in ("id", "p", "n", "s", "k", "r7", "r8", "rk", "of")}
            s_ = tk.get(jis.get(t_["p"] + "|" + t_["n"]) or "", {})
            if s_.get("p20"): x["pop"] = [s_["p25"], round((s_["p25"] / s_["p20"] - 1) * 100, 1)]
            if s_.get("o25"): x["o"] = s_["o25"]
            if s_.get("j23"): x["ak"] = round(s_["a23"] / s_["j23"] * 100, 1)
            if t_.get("la"):
                X, Y = proj(t_["lo"], t_["la"]); x["xy"] = [round(X, 2), round(Y, 2)]
            pg = os.path.join(S, "machi", t_["id"] + ".html")
            if os.path.exists(pg):
                h_ = open(pg, encoding="utf-8").read()
                buy = [html.unescape(u) for u in re.findall(r'<a [^>]*href="(https://ck\.jp\.ap\.valuecommerce[^"]+)"', h_)]
                if buy: x["buy"] = buy[:3]
                kt_ = re.search(r'href="(/kaitai-[a-z]+)"', h_)
                if kt_: x["kt"] = kt_.group(1)
            out.append(x)
        if len(out) < 100:
            return
        c = {"nav": [{"t": "街をさがす", "ic": "find", "a": "find"}, {"t": "地価", "ic": "rank", "href": "/chika-kanto"}, {"t": "売りたい", "ic": "sell", "href": "/uru"}, {"t": "いくら？", "ic": "yen", "href": "/ikura"}],
             "menu": {"k": "Home & Land", "items": [["家と土地の相場", "/fudosan-list", 1], ["家を売る前に", "/uru"], ["いくらで売れる？", "/ikura"], ["実家・空き家", "/jikka/"], ["解体の費用と補助金", "/kaitai"], ["地価ランキング", "/chika-kanto"]]},
             "foot": "地価：国土交通省・各都県「令和8年地価公示」。人口・空き家：総務省統計局（国勢調査・住宅・土地統計調査）。<br>どれも街の平均で、1軒ずつの値段ではありません。「買いたい」のリンクは広告です（Yahoo!不動産）。"}
        import shin_yari as _Y; c["sell"] = _Y.sell_cfg(1)
        write("fudosan-list.html", "/fudosan-list", f"関東の家と土地の相場｜{len(out)}の街の地価と人口｜LIFE NOTE", c,
              {"towns": out, "pa": PA, "map": MAP, "pfull": PF, "pc": PC, "h1": "関東の家と土地の相場", "sub": f"{len(out)}の街の、地価の動きと人口・空き家",
               "upd": "2026年の地価公示・国勢調査（2025年）の数字", "ph": "横浜、よこはま"}, "ie",
              f"関東{len(out)}の市区町村の、住宅地の地価の動き（令和8年地価公示）と人口・空き家の割合を、街ごとにまとめました。都県の平均とも比べられます。")
    except Exception as e:
        print("shin_kanto: 家と土地は前のまま", repr(e))


def furu():
    """ふるさと納税・値下がりした物（関西と同じ furu.js）。11/19 owner「ふるさと押したら前のページ飛ぶ」"""
    NAVR = lambda first: first + [{"t": "おかいもの", "ic": "yen", "href": "/okaimono"}]
    MENU = lambda cur: {"k": "Shopping", "items": [[a, u] + ([1] if u == cur else []) for a, u in [["日用品の値段くらべ", "/okaimono"], ["ふるさと納税", "/furusato"], ["本当に安い？", "/nesage"], ["開店・閉店", "/kaiten"]]]}
    FOOT = "値段は楽天市場で調べた時のものです（お店で変わることがあります）。このページの商品へのリンクは広告（PR）です。"
    try:
        f = json.load(open(os.path.join(R, "data", "furusato.json"), encoding="utf-8"))
        cats = [c_ for c_ in f["cats"] if c_.get("top")]
        if cats:
            IC = {"rice": "gift", "tp": "find", "water": "star"}
            write("furusato.html", "/furusato", "ふるさと納税 寄付1万円でもらえる量くらべ（お米・トイレットペーパー・水）｜LIFE NOTE",
                  {"nav": NAVR([{"t": c_["title"] if len(c_["title"]) <= 5 else "トイレ", "ic": IC.get(c_["key"], "gift"), "a": c_["key"]} for c_ in cats][:3]), "menu": MENU("/furusato"), "foot": FOOT},
                  {"kind": "furu", "h1": "ふるさと納税 1万円でもらえる量", "sub": "楽天ふるさと納税の返礼品を、寄付1万円あたりの量でくらべました。", "at": f["at"], "cats": cats}, "furu",
                  "ふるさと納税の返礼品（お米・トイレットペーパー・水）を、寄付1万円でもらえる量でくらべました。楽天ふるさと納税を毎日しらべ直しています。")
    except Exception as e:
        print("shin_kanto: ふるさと納税は前のまま", repr(e))
    # 11/22「本当に安い？」：/nesage を作り替え（scripts/honto.py・site/shin/honto.js）。オーナー「見やすくて使いやすいなら任せる」
    try:
        import honto
        hd = honto.build()
        if hd and hd["n"] >= 30:
            json.dump(hd, open(os.path.join(R, "data", "honto.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))  # 関西 TOWN NOTE も同じ物を読む
            write("nesage.html", "/nesage", "本当に安い？｜セールの値段を11月1日からの記録でたしかめる（楽天の日用品）｜LIFE NOTE",
                  {"nav": [], "menu": MENU("/nesage"), "foot": FOOT}, hd, "honto",
                  f"楽天市場の日用品{hd['n']}品の値段を11月1日から毎日記録。ブラックフライデーなどセールの値段が本当に安いか、"
                  f"今が安い{hd['cnt']['a']}品・上げてから下げた{hd['cnt']['b']}品・いつもより高い{hd['cnt']['c']}品を、値段の動きのグラフでたしかめられます。")
    except Exception as e:
        print("shin_kanto: 本当に安い？は前のまま", repr(e))


if __name__ == "__main__":
    main()

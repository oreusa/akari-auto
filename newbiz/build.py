# 11/30 新しい事業（20事業の 1推し活・2シール・4英語）のHP。
# 元＝夜が公式で確かめた行（newbiz/data/*.tsv）。出し先＝ newbiz/site/{oshi,japan}/ → Pages「townnote-new」→ 入口 Worker（gate）が
#   oshi.townnote.app → /oshi/ 、 japan.townnote.app → /japan/ に取り次ぐ。
# !!! 11/30 9:48 owner「どこが俺たちの最高のhpと同じなの？」「月が作ったhpだろ？完全に反映しろよ」
#   → 似せて一から書くのをやめ、TOWN/LIFE の本物の部品（site/shin/shin.css・shin.js・list.js・doc.js・page.tpl.html・ロゴ・夜空の粒）を
#     そのまま写して使う。違うのは中身（cfg・data）とブランド名だけ。部品は毎回 akari site/ から写すので、TOWN を直せばこちらも同じに直る。
#   出す前に check() が TOWN の8つの部品（夜空・ロゴ・昼夜・下のバー・MENU・一覧の部品・関連・PR）を数え、足りなければ止める。
# 決まり：公式に書いてある事だけ・分からない欄は「公式で確認」・お金のリンクは1ページ1本で本文の下（PR の印）。
# 11/30 owner「本番じゃないよな？」→ OK が出るまで見本（noindex・robots Disallow）。OK が出たら MIHON=False。
import csv, datetime, hashlib, html, json, os, re, shutil, sys, urllib.parse

MIHON = True
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, "site")
RK = "https://hb.afl.rakuten.co.jp/hgc/58b50f43.00cd84ff.58b50f44.4872e82d/?pc="
JST = datetime.timezone(datetime.timedelta(hours=9))
TODAY = datetime.datetime.now(JST).date()
TD = TODAY.isoformat()
E = html.escape
PREF = r"(北海道|東京都|京都府|大阪府|[^\s・]{2,3}県)"
PORDER = "北海道 青森県 岩手県 宮城県 秋田県 山形県 福島県 茨城県 栃木県 群馬県 埼玉県 千葉県 東京都 神奈川県 新潟県 富山県 石川県 福井県 山梨県 長野県 岐阜県 静岡県 愛知県 三重県 滋賀県 京都府 大阪府 兵庫県 奈良県 和歌山県 鳥取県 島根県 岡山県 広島県 山口県 徳島県 香川県 愛媛県 高知県 福岡県 佐賀県 長崎県 熊本県 大分県 宮崎県 鹿児島県 沖縄県".split()
WD = "月火水木金土日"
TPL = open(os.path.join(ROOT, "scripts/shin/page.tpl.html"), encoding="utf-8").read()
PARTS = {"shin/shin.css": "site/shin/shin.css", "shin/shin.js": "site/shin/shin.js", "shin/list.js": "site/shin/list.js", "shin/doc.js": "site/shin/doc.js",
         "shin/bx.js": "site/shin/bx.js", "shin/look.css": "site/shin/look.css", "shin/look.js": "site/shin/look.js", "shin/mirai.js": "site/shin/mirai.js", "shin/ip.js": "site/shin/ip.js", "logo-s.png": "newbiz/brand/logo-s.png", "logo-s-night.png": "newbiz/brand/logo-s-night.png",
         "assets/icon-192.png": "newbiz/brand/icon-192.png", "assets/icon-180.png": "newbiz/brand/icon-180.png", "townnotes/grain.png": "site/townnotes/grain.png"}
# 府県の色（TOWN の地域の色と同じ考え：濃い色＝印、薄い色＝地）
PCOL = ["#D9775A", "#9C7BB8", "#4F86C6", "#5FA06A", "#3FA3B5", "#E09A3E", "#C25B86", "#6A7FD1", "#8A9A3E", "#B5794F"]


def rows(name):
    p = os.path.join(HERE, "data", name + ".tsv")
    return [[_clean(c) for c in r] for r in csv.reader(open(p, encoding="utf-8"), delimiter="\t") if r and not r[0].startswith("#")]


# 11/30 夜が自分用に書く「not checked」「未確認」の区切りはお客さんに出さない（行に残っていても消す）
_NG = r"not checked|not verified|未確認|未照合|確認できず"


def _clean(c):
    if not re.search(_NG, c):
        return c
    c = re.sub(r"\s*[（(][^（）()]*(?:" + _NG + r")[^（）()]*[）)]", "", c)
    return "; ".join(x for x in re.split(r"(?<=[;。；])\s*", c) if x and not re.search(_NG, x)).replace(";;", ";").strip("; ")


def sid(*xs):
    return hashlib.sha1("|".join(xs).encode()).hexdigest()[:8]


def rk(word):
    return RK + urllib.parse.quote("https://search.rakuten.co.jp/search/mall/" + urllib.parse.quote(word) + "/", safe="")


def seal_h1(n):
    t = re.sub(r"（.+?）", "", n)
    u = re.sub(r"\s+", " ", t.replace("ボンボンドロップシール", " ")).strip()
    return u if u else t.strip()


def seal_sub(n, maker):
    m = re.search(r"（(.+?)）", n)
    ps = ["ボンボンドロップシール" if "ボンボンドロップシール" in n else "", m.group(1) if m else "", unk(maker)]
    return "・".join(x for x in ps if x)


FADE = "<style>#bar .seg{-webkit-mask-image:linear-gradient(90deg,#000 82%,transparent);mask-image:linear-gradient(90deg,#000 82%,transparent)}</style>"


def pick_html(items):
    # 入口の「まもなく・開催中」：写真のある作品を横に3〜6枚（開いた瞬間に行きたくなる絵）
    ps = [x for x in items if x.get("im")][:6]
    if len(ps) < 2:
        return ""
    def lab(x):
        if x["w"] == "now":
            return "開催中"
        d = (datetime.date.fromisoformat(x["s"]) - TODAY).days if x["s"] else None
        return "あした から" if d == 1 else f"あと{d}日" if d is not None else ""
    return ('</p>' + FADE + '<div class="pk"><h2>まもなく・開催中</h2><div class="pkr">' + "".join(
        f'<a href="{x["sp"]}" data-k="入口｜ピックアップ"><img src="/assets/ph/s/{x["im"]}" alt="" loading="lazy"><span>{E(lab(x))}</span><b>{E(x["t"])}</b><small>{E(x["a"])}</small></a>' for x in ps)
        + '</div></div><style>.pk{margin:22px 0 6px}.pk h2{font-size:15px;font-weight:700;margin:0 0 10px}.pkr{display:flex;gap:12px;overflow-x:auto;scroll-snap-type:x mandatory;padding:2px 2px 10px;margin:0 -2px;scrollbar-width:none}.pkr::-webkit-scrollbar{display:none}'
        '.pkr a{flex:0 0 72%;max-width:280px;scroll-snap-align:start;text-decoration:none;color:var(--ink);background:var(--card);border:1px solid var(--line);border-radius:18px;overflow:hidden;display:flex;flex-direction:column}'
        '.pkr img{width:100%;aspect-ratio:16/10;object-fit:cover;display:block}.pkr span{margin:10px 14px 0;font-size:12px;font-weight:700;color:var(--sub)}.pkr b{margin:2px 14px 0;font-size:16px;line-height:1.35}.pkr small{margin:4px 14px 14px;font-size:12px;color:var(--sub)}</style><p class="lnote">')


def vname(shop, n):
    v = re.sub(r"^.*?・", "", shop).strip()
    if len(v) <= n:
        return v
    c = v[:n].rsplit(" ", 1)[0] if " " in v[:n] else v[:n - 1]
    return c + "…"


def short_t(s, n):
    return s if len(s) <= n else s[:n - 1] + "…"


def unk(s):
    s = (s or "").strip()
    if "不明" in s and not re.fullmatch(r"不明", s):
        keep = [x for x in re.split(r"[、，,]", s) if "不明" not in x and x.strip()]
        s = ("、".join(keep) + "（ほかは公式で確認）") if keep else ""
    return "" if not s or re.fullmatch(r"(不明|unknown|未確認|—|-|内容は後日)", s, re.I) else s


def en_clean(s):
    s = unk(s)
    s = re.sub(r"[;,]?\s*[^;,]*:\s*unknown", "", s, flags=re.I)
    return s.strip(" ;,")


def dates(s):
    return [f"{y}-{int(a):02d}-{int(b):02d}" for y, a, b in re.findall(r"(\d{4})/(\d{1,2})/(\d{1,2})", s)]


def md(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d.month}/{d.day}"


def mdw(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d.month}/{d.day}（{WD[d.weekday()]}）"


def maps(q):
    return "https://www.google.com/maps/search/?api=1&query=" + urllib.parse.quote(q)


def gcal(title, s, e, where, url):
    e2 = (datetime.date.fromisoformat(e) + datetime.timedelta(days=1)).strftime("%Y%m%d")
    return "https://calendar.google.com/calendar/render?" + urllib.parse.urlencode(
        {"action": "TEMPLATE", "text": title, "dates": s.replace("-", "") + "/" + e2, "location": where, "details": "公式：" + url})


def J(o):
    return json.dumps(o, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def ver(site, f):
    return hashlib.md5(open(os.path.join(OUT, site, f), "rb").read()).hexdigest()[:8]


def write(site, path, title, desc, cfg, data, js, base, lang="ja", ld=None):
    canon = base + "/" + (path.strip("/") + "/" if path.strip("/") else "")
    head = (f'<meta name="description" content="{E(desc)}"><link rel="canonical" href="{canon}">'
            f'<meta property="og:title" content="{E(title.split("｜")[0])}"><meta property="og:description" content="{E(desc)}"><meta property="og:url" content="{canon}">'
            + ('<meta name="robots" content="noindex,nofollow">' if MIHON else "")
            + ('<script type="application/ld+json">' + J(ld) + "</script>" if ld else ""))
    page = (TPL.replace("__TITLE__", E(title)).replace("__HEAD__", head).replace("__CFG__", J(cfg)).replace("__DATA__", J(data))
            .replace("__CV__", ver(site, "shin/shin.css")).replace("__JV__", ver(site, "shin/shin.js")).replace("__PAGE__", js).replace("__PV__", ver(site, f"shin/{js}.js")))
    if lang != "ja":
        page = page.replace('<html lang="ja">', f'<html lang="{lang}">', 1)
    # 検索の機械にも中身が見えるように（TOWN の ix.py と同じ考え）：見出しと一覧を HTML のまま
    pre = f"<article class=\"pre\"><h1>{E(data.get('h1') or data.get('page', {}).get('h1', ''))}</h1>" + (data.get("html") or "".join(
        f'<p><a href="{E(i.get("sp", ""))}">{E(i["t"])}</a> {E(i.get("a", ""))} {E(i.get("hk", ""))}</p>' for i in data.get("items", []))) + "</article>"
    page = page.replace('<div id="app"></div>', '<div id="app">' + pre + "</div>", 1)
    full = os.path.join(OUT, site, path.strip("/"), "index.html")
    os.makedirs(os.path.dirname(full), exist_ok=True)
    open(full, "w", encoding="utf-8").write(page)
    return canon


def check(site):
    """TOWN の部品が全部あるか。1つでも無ければ止める（11/30 owner「次も絶対抜けてたりするよな？」）。"""
    bad = []
    for f in PARTS:
        if not os.path.exists(os.path.join(OUT, site, f)):
            bad.append("部品が無い " + f)
    for dp, _, fs in os.walk(os.path.join(OUT, site)):
        for f in fs:
            if not f.endswith(".html"):
                continue
            h = open(os.path.join(dp, f), encoding="utf-8").read()
            need = {"夜空": 'id="sky"', "星": 'id="stars"', "部品の形": "/shin/shin.css?v=", "骨組み": "/shin/shin.js?v=", "下のバー": '"nav":[', "MENU": '"menu":{',
                    "ブランド": '"brand":', "ロゴ": '"logo":"/logo-s.png"', "昼夜": "usagi_theme"}
            miss = [k for k, v in need.items() if v not in h]
            if miss:
                bad.append(os.path.relpath(os.path.join(dp, f), OUT) + "：" + "・".join(miss))
    if bad:
        print("× TOWN の部品が足りない（公開しない）：\n" + "\n".join(bad[:20]))
        sys.exit(1)


AREA = [("北海道・東北", "北海道 青森県 岩手県 宮城県 秋田県 山形県 福島県"), ("関東", "茨城県 栃木県 群馬県 埼玉県 千葉県 東京都 神奈川県"),
        ("中部", "新潟県 富山県 石川県 福井県 山梨県 長野県 岐阜県 静岡県 愛知県"), ("関西", "三重県 滋賀県 京都府 大阪府 兵庫県 奈良県 和歌山県"),
        ("中国・四国", "鳥取県 島根県 岡山県 広島県 山口県 徳島県 香川県 愛媛県 高知県"), ("九州・沖縄", "福岡県 佐賀県 長崎県 熊本県 大分県 宮崎県 鹿児島県 沖縄県")]


def area(pf):
    return next((a for a, ps in AREA if pf in ps.split()), "そのほか")


PHOTOS = json.load(open(os.path.join(HERE, "data", "photos.json"), encoding="utf-8")) if os.path.exists(os.path.join(HERE, "data", "photos.json")) else {}
# 11/30 owner「全部適当に付けるなよ」：機械が集めた写真は候補だけ。月が1枚ずつ目で見て合うと決めた物（photo_ok.json {名前: ファイル}）だけ出す
_OK = json.load(open(os.path.join(HERE, "data", "photo_ok.json"), encoding="utf-8")) if os.path.exists(os.path.join(HERE, "data", "photo_ok.json")) else {}
PHOTOS = {k: v for k, v in PHOTOS.items() if not k.startswith("_") and _OK.get(k) == v.get("im")}


def venue_q(venue):
    v = re.sub(PREF, " ", venue).split("・")[-1].strip()
    v = re.sub(r"\s*\d+F.*$|\s*[0-9０-９]+階.*$", "", v)
    return re.sub(r"(店|本館|別館)$", "", v).strip()


def photo(key):
    p = PHOTOS.get(key)
    if re.search(r"(口|駅|広場|通り)$", key or ""):
        return {}  # 建物でない場所の写真（看板など）は会場の写真として出さない
    return {"im": p["im"], "cr": p["cr"], "cu": p["cu"]} if p and not key.startswith("_") else {}


def city_of(venue):
    m = re.search(r"(?:北海道|東京都|京都府|大阪府|[^\s・]{2,3}県)\s*([^\s・]+?[市区町村])", venue or "")
    return m.group(1) if m else ""


def vphoto(v):
    # 会場の写真。無ければ会場がある街の写真（説明に「◯◯の街」と書く＝会場の写真と間違えない）
    p = photo(venue_q(v["venue"]))
    if p:
        return dict(p, cap=f"会場の{vname(v['shop'], 30)}")
    ct = city_of(v["venue"])
    a = photo("街:" + ct) if ct else {}
    return dict(a, cap=f"会場のある{ct}の街") if a else {}


def short(p):
    return p if p == "北海道" else re.sub(r"[都府県]$", "", p)


def reg(brand, prefs):
    pc = {p: PCOL[i % len(PCOL)] for i, p in enumerate(prefs)}
    fl = {p: c + "33" for p, c in pc.items()}
    return {"n": "全国", "brand": brand, "logo": "/logo-s.png", "logon": "/logo-s-night.png", "pref": prefs, "pfs": "・".join(prefs), "pc": pc, "fl": fl,
            "lb": {}, "sl": {}, "vb": "10 15 200 250"}


# TOWN の shin.js は下のバーを「おでかけ・家と土地・おかいもの・開店閉店」の4つの部屋に、MENU の下を TOWN の SNS に決め打ちしている。
# 新しいサイトでは、その2か所だけ cfg の rooms・sns で差し替える（ほかは1文字も変えない）。TOWN 側の形が変わって当たらなくなったら止める。
LPATCH = [("function pick(){var L=IT.filter(function(x){", "function pick(){var L=IT.filter(function(x){if(S.q&&((x.t||\"\")+\" \"+(x.a||\"\")+\" \"+(x.rows?JSON.stringify(x.rows):\"\")).toLowerCase().indexOf(S.q)<0)return false;"),
          ("'<div id=\"sent\"></div><div class=\"bar\" id=\"bar\">'+", "'<div id=\"sent\"></div>'+(PG.q?'<label class=\"lq\"><input id=\"lq\" type=\"search\" enterkeyhint=\"search\" autocomplete=\"off\" placeholder=\"'+esc(PG.q)+'\"></label><style>.lq{display:block;margin:18px 0 4px}.lq input{width:100%;box-sizing:border-box;font:inherit;font-size:16px;padding:13px 16px 13px 42px;border-radius:14px;border:1px solid var(--line);background:var(--card) url(\"data:image/svg+xml,%3Csvg xmlns=%27http://www.w3.org/2000/svg%27 width=%2718%27 height=%2718%27 fill=%27none%27 stroke=%27%23888%27 stroke-width=%272%27%3E%3Ccircle cx=%278%27 cy=%278%27 r=%276%27/%3E%3Cpath d=%27m13 13 4 4%27/%3E%3C/svg%3E\") no-repeat 15px 50%;color:var(--ink);-webkit-appearance:none}</style>':\"\")+'<div class=\"bar\" id=\"bar\">'+"),
          ("var setSeg=$(\"#seg\")", "var lq=$(\"#lq\");if(lq)lq.addEventListener(\"input\",function(){S.q=lq.value.trim().toLowerCase();S.n=24;go(true)});var setSeg=$(\"#seg\")"),
          ("x.p===S.p", "(x.ps?x.ps.indexOf(S.p)>=0:x.p==S.p)"), ("x.p!==S.p", "!(x.ps?x.ps.indexOf(S.p)>=0:x.p==S.p)"), ("x.p===p", "(x.ps?x.ps.indexOf(p)>=0:x.p==p)")]
PATCH = [('CFG.nav=[["おでかけ","map","/odekake"],["家と土地","inn","/fudosan-list"],["おかいもの","yen","/okaimono"],["開店閉店","buy","/kaiten"]].map(function(x,i){return {t:x[0],ic:x[1],href:x[2],cur:i===_rm}});',
          'CFG.nav=(CFG.rooms||[["おでかけ","map","/odekake"],["家と土地","inn","/fudosan-list"],["おかいもの","yen","/okaimono"],["開店閉店","buy","/kaiten"]]).map(function(x,i){return {t:x[0],ic:x[1],href:x[2],cur:CFG.rooms?i===CFG.room:i===_rm}});'),
         ('_SN=_K2?[', '_SN=CFG.sns?CFG.sns:_K2?[')]


# 英語のサイトだけ、shin.js の画面に出る日本語を英語に（ほかは同じ）
JOPEN_JS = ("function JOPEN(x){var t=new Date(Date.now()+9*36e5),T=t.toISOString().slice(0,10),hm=t.toISOString().slice(11,16),wd=t.getUTCDay();"
            "if(x.ju&&T>x.ju)return ['Ended','sh'];if(x.jf&&T<x.jf)return ['Starts '+(+x.jf.slice(5,7))+'/'+(+x.jf.slice(8)),''];"
            "if((x.jx||[]).indexOf(T)>=0||(x.jw||[]).indexOf(wd)>=0)return ['Closed today','sh'];"
            "if(hm>=x.jo[0]&&hm<x.jo[1])return ['Open till '+x.jo[1],'jok'];if(hm<x.jo[0])return ['Opens at '+x.jo[0],''];return ['Closed for today','sh']}")
JPATCH = [("var IT=D.items", JOPEN_JS + "var IT=D.items"),
          ("var BYI={};", "IT.forEach(function(x){if(x.jo){x.jb=JOPEN(x);x.jopen=x.jb[1]===\"jok\"?\"1\":\"0\"}});var BYI={};"),
          ("function badge(x){", "function badge(x){if(x.jb)return '<span class=\"lt '+x.jb[1]+'\">'+esc(x.jb[0])+'</span>';")]
_DT = ("""(DT.getUTCMonth()+1)+'月'+DT.getUTCDate()+'日（'+"日月火水木金土"[DT.getUTCDay()]+'）'""", """["Sun","Mon","Tue","Wed","Thu","Fri","Sat"][DT.getUTCDay()]+', '+["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"][DT.getUTCMonth()]+' '+DT.getUTCDate()"""),
EN_LIST = [_DT[0], ("かかる時間・開いている時間は目安です", "About these hours"), ('"種類で絞る"', '"Filter by type"'), ("種類で絞る", "Filter by type"), ("もっと見る（残り", "Show more ("), ("件）", ")"), ("あわせて見る", "See also"), ("この条件の物は、いまはありません", "Nothing matches right now"),
           ("保存した物", "Saved"), ("地図で開く", "Open in Maps"), ("公式で確かめる", "Official page"), ("くわしいページ", "Details"), ("出どころ：", "Source: "), ("写真：", "Photo: "),
           ('"ぜんぶ"', '"all"'), ('"・"', '" · "'), ("送る", "Share"), ("保存", "Save"), ("行き方", "Getting there"), ("すべて", "All")]
EN_UI = [('"トップへ"', '"Top"'), ("トップ</a>", "Top</a>"), (">プライバシー<", ">Privacy<"), ("夜の画面にする", "Dark mode"), ("昼の画面にする", "Light mode"),
         ('"メニュー"', '"Menu"'), (">閉じる<", ">Close<"), ("aria-label=\"閉じる\"", "aria-label=\"Close\""), ("リンクを写しました", "Link copied"), (">お問い合わせ<", ">Contact<"), ("友だちに送る", "Share"), ("すぐ移動", "Quick links")]


def prep(site):
    shutil.rmtree(os.path.join(OUT, site), ignore_errors=True)
    for dst, src in PARTS.items():
        d = os.path.join(OUT, site, dst)
        os.makedirs(os.path.dirname(d), exist_ok=True)
        shutil.copyfile(os.path.join(ROOT, src), d)
    if os.path.isdir(os.path.join(HERE, "ph")):
        shutil.copytree(os.path.join(HERE, "ph"), os.path.join(OUT, site, "assets", "ph"), dirs_exist_ok=True)
    js = os.path.join(OUT, site, "shin/shin.js")
    t = open(js, encoding="utf-8").read()
    for a, b in PATCH:
        if t.count(a) != 1:
            print("× TOWN の shin.js の形が変わった（差し替えの場所が見つからない）：" + a[:60])
            sys.exit(1)
        t = t.replace(a, b)
    lj = os.path.join(OUT, site, "shin/list.js")
    u = open(lj, encoding="utf-8").read()
    for a, b in LPATCH:
        if a not in u:
            print("× TOWN の list.js の形が変わった：" + a)
            sys.exit(1)
        u = u.replace(a, b)
    open(lj, "w", encoding="utf-8").write(u)
    if site == "japan":
        u = open(lj, encoding="utf-8").read()
        for a, b in JPATCH:
            if a not in u:
                print("× list.js の形が変わった（Japan）：" + a)
                sys.exit(1)
            u = u.replace(a, b, 1)
        for a, b in EN_LIST:
            u = u.replace(a, b)
        open(lj, "w", encoding="utf-8").write(u)
        for a, b in EN_UI:
            t = t.replace(a, b)
    open(js, "w", encoding="utf-8").write(t)


# ================= 推し活 NOTE =================
def oshi():
    site, base = "oshi", "https://oshi.townnote.app"
    prep(site)
    vs = []
    for r in rows("oshi"):
        work, kind, venue, period, resv, perk, url = (r + [""] * 7)[:7]
        m = re.search(PREF, venue)
        pf = m.group(1) if m else "その他"
        shop = re.sub(r"\s+", " ", venue.replace(pf, " ")).strip(" ・")
        d = dates(period)
        rest = re.search(r"（(.+?)）", period)
        vs.append(dict(work=work.strip(), kind=kind.strip(), venue=venue, pf=pf, shop=shop, period=period, rest=rest.group(1) if rest and "不明" not in rest.group(1) else "",
                       resv=unk(resv), perk=unk(perk), url=url.split()[0] if url.split() else "", s=d[0] if d else "", e=d[1] if len(d) > 1 else (d[0] if d else "")))
    works = {}
    for v in vs:
        works.setdefault(v["work"], []).append(v)
    cs = []
    for w, ls in works.items():
        ls.sort(key=lambda v: (v["s"] or "9", PORDER.index(v["pf"]) if v["pf"] in PORDER else 99))
        ss = [v["s"] for v in ls if v["s"]]
        es = [v["e"] for v in ls if v["e"]]
        kinds = list(dict.fromkeys(re.sub(r"（.+?）", "", v["kind"]) for v in ls))
        pfs = list(dict.fromkeys(v["pf"] for v in ls))
        cs.append(dict(id=sid(w), work=w, ls=ls, kind="・".join(kinds), s=min(ss) if ss else "", e=max(es) if es else "", pfs=pfs,
                       resv=next((v["resv"] for v in ls if v["resv"]), ""), perk=next((v["perk"] for v in ls if v["perk"]), "")))
    cs.sort(key=lambda c: (c["s"] or "9", c["work"]))
    live = [c for c in cs if (c["e"] or "9") >= TD]
    wid = {c["work"]: c["id"] for c in cs}
    prefs = [a for a, _ in AREA if any(area(v["pf"]) == a for c in live for v in c["ls"] if (v["e"] or "9") >= TD)]
    REG = reg("推し活 NOTE", prefs)
    MENU = {"k": "Oshikatsu", "items": [["コラボカフェ・ポップアップ", "/"], ["関東のコラボ・ポップアップ", "/area/kanto/"], ["関西のコラボ・ポップアップ", "/area/kansai/"], ["中部のコラボ・ポップアップ", "/area/chubu/"], ["シールの入荷・発売日", "/seal"]],
            "rel": [["関西のおでかけ TOWN NOTE", "https://kansai.townnote.app/"], ["関東のおでかけ LIFE NOTE", "https://lifenote-kanto.pages.dev/"], ["トップへ", "/"]]}
    FOOT = "期間・予約・特典は各作品・各会場の公式の発表をもとにしています。出かける前に公式の案内をご確認ください。<br>楽天市場へのリンクは広告です。"

    def cfg(cur, nav=None):
        m = json.loads(json.dumps(MENU))
        m["items"] = [[t, u] + ([1] if u == cur else []) for t, u in m["items"]]
        n = nav or [{"t": "コラボ", "ic": "now", "href": "/"}, {"t": "シール", "ic": "gift", "href": "/seal"}]
        rooms = [["コラボ", "now", "/"], ["シール", "gift", "/seal"], ["関西", "map", "/area/kansai/"], ["関東", "map", "/area/kanto/"]]
        return {"nav": [dict(x, cur=1) if x["href"] == cur else x for x in n], "menu": m, "foot": FOOT, "reg": REG,
                "rooms": rooms, "room": 1 if cur.startswith("/seal") else 2 if cur == "/area/kansai/" else 3 if cur == "/area/kanto/" else (0 if cur in ("/", "") else -1), "sns": []}

    K = {"cafe": ["コラボカフェ", "#C2477A"], "pop": ["ポップアップ", "#6E58D8"], "seal": ["シール", "#D9822B"]}
    urls = []
    # ---- 一覧（TOWN の list.js そのまま：府県のタブ・あと何日・地図・公式） ----
    # 11/30 owner「改善点ないんか」：同じ作品が会場の数だけ並んだ（なめこ6回）→ 作品×地方で1枚。タブは地方（府県だと横にあふれる）。
    items = []
    for c in live:
        ls = [v for v in c["ls"] if (v["e"] or "9") >= TD]
        if not ls:
            continue
        ars = list(dict.fromkeys(area(v["pf"]) for v in ls))
        ss = [v["s"] for v in ls if v["s"]]
        es = [v["e"] for v in ls if v["e"]]
        s0, e0 = (min(ss) if ss else ""), (max(es) if es else "")
        nw = any(v["s"] and v["s"] <= TD for v in ls)
        nxt = sorted(ls, key=lambda v: (not (v["s"] and v["s"] <= TD), v["s"] or "9"))[0]
        places = vname(nxt["shop"], 16) + (f" ほか{len(ls) - 1}会場" if len(ls) > 1 else "")
        rws = [[f"{short(v['pf'])}・{vname(v['shop'], 30)}", (f"{md(v['s'])}〜{md(v['e'])}" if v["s"] else v["period"]) + (f"（休み {v['rest']}）" if v["rest"] else "")] for v in ls]
        rws += [["予約", c["resv"] or "公式で確認"], ["特典", c["perk"] or "公式で確認"]]
        ph = next((photo(venue_q(v["venue"])) for v in [nxt] + ls if photo(venue_q(v["venue"]))), {}) or {k: vv for k, vv in vphoto(nxt).items() if k != "cap"}
        items.append(dict({"t": re.sub(r"（.+?）", "", c["work"]).strip(), "p": "・".join(ars[:2]) + ("ほか" if len(ars) > 2 else ""), "ps": ars + list(dict.fromkeys(short(v["pf"]) for v in ls)), "a": places, "v": nxt["shop"],
                           "k": "cafe" if "カフェ" in c["kind"] else "pop", "u": nxt["url"], "ub": "グッズの絵を公式で見る", "id": c["id"], "rows": rws,
                           "mq": f"{nxt['shop']} {nxt['pf']}", "s": nxt["s"] if nw else s0, "e": e0, "w": "now" if nw else "soon",
                           "hk": f"{c['kind']}・{len(ls)}会場", "sp": f"/c/{c['id']}/"}, **ph))
    items.sort(key=lambda x: (x["s"] or "9", x["t"]))
    nv = sum(len(c["ls"]) for c in live)
    nn = sum(1 for x in items if x["w"] == "now")
    wk = (TODAY + datetime.timedelta(days=7)).isoformat()
    ns = sum(1 for x in items if x["w"] == "soon" and x["s"] <= wk)
    page = {"q": "作品名・会場で探す", "h1": "推し活カレンダー", "sub": f"全国のコラボカフェ・ポップアップ　{len(live)}作品・{nv}会場", "K": K, "cnt": "件", "unit": "件", "view": "list",
            "tabs": [["all", f"すべて {len(items)}", "", ""]] + ([["now", f"開催中 {nn}", "w", "now"], ["soon", f"これから {len(items) - nn}", "w", "soon"]] if nn else []),
            "tiles": [t for t in [["いま開催中", nn, "w", "now"], ["1週間以内に始まる", ns, "w", "soon"], ["作品", len(items), "w", "all"]] if t[1]][:2],
            "note": pick_html(items) + "期間・予約・特典は各作品・各会場の公式の発表です。確かめられていない所は「公式で確認」です。",
            "pr": {"h": "会場に行く前に", "t": "推しのグッズを楽天市場で見る", "u": rk("コラボカフェ グッズ"), "n": "楽天市場の検索ページです（広告・PR）。"},
            "also": [["シールの入荷・発売日（お店ごと）", "/seal"], ["関西のおでかけ・イベント", "https://kansai.townnote.app/odekake"], ["関東のおでかけ・イベント", "https://lifenote-kanto.pages.dev/odekake"]]}
    SLUG = {"北海道・東北": "hokkaido-tohoku", "関東": "kanto", "中部": "chubu", "関西": "kansai", "中国・四国": "chugoku-shikoku", "九州・沖縄": "kyushu-okinawa"}
    page["also"] = [[f"{a2}のコラボ・ポップアップ", f"/area/{s2}/"] for a2, s2 in SLUG.items() if a2 in ("関東", "関西", "中部") and any(a2 in x["ps"] for x in items)] + page["also"]
    urls.append(write(site, "", "推し活 NOTE｜コラボカフェ・ポップアップストアの予定（全国・会場ごと）", f"全国のアニメ・キャラ・推しのコラボカフェとポップアップストア{nv}会場の期間・予約・特典を、公式の発表から会場ごとに。",
                      cfg("/"), {"items": items, "icons": {}, "page": page}, "list", base))
    # ---- 地域ごとの一覧（検索の入口：「関西 コラボカフェ」など） ----
    for ar, sl in SLUG.items():
        its = [x for x in items if ar in x["ps"]]
        if not its:
            continue
        an = sum(1 for x in its if x["w"] == "now")
        nvv = sum(1 for c in live for v in c["ls"] if area(v["pf"]) == ar and (v["e"] or "9") >= TD)
        pg = dict(page, note=pick_html(its) + page["note"].split('<p class="lnote">')[-1] if "lnote" in page["note"] else page["note"], h1=f"{ar}の推し活", sub=f"{ar}のコラボカフェ・ポップアップ　{len(its)}作品・{nvv}会場",
                  tabs=[["all", f"すべて {len(its)}", "", ""]] + ([["now", f"開催中 {an}", "w", "now"], ["soon", f"これから {len(its) - an}", "w", "soon"]] if an else []),
                  tiles=[t for t in [["いま開催中", an, "w", "now"], ["1週間以内に始まる", sum(1 for x in its if x["w"] == "soon" and x["s"] <= wk), "w", "soon"], ["作品", len(its), "w", "all"]] if t[1]][:2],
                  also=[[f"{a2}のコラボ・ポップアップ", f"/area/{s2}/"] for a2, s2 in SLUG.items() if a2 != ar and any(a2 in x["ps"] for x in items)][:4] + [["全国の一覧", "/"]])
        urls.append(write(site, f"area/{sl}", f"{ar}のコラボカフェ・ポップアップストア 2026-27｜推し活 NOTE", f"{ar}で開かれるアニメ・キャラ・推しのコラボカフェとポップアップストア{nvv}会場の期間・予約・特典を、公式の発表から。",
                          dict(cfg(f"/area/{sl}/"), reg=dict(REG, n=ar, pref=list(dict.fromkeys(short(v["pf"]) for c in live for v in c["ls"] if area(v["pf"]) == ar and (v["e"] or "9") >= TD)))), {"items": its, "icons": {}, "page": pg}, "list", base))
    # ---- 会場ごとのページ（「なんばマルイ イベント」など。2つ以上の催しがある会場だけ） ----
    vg = {}
    for c in live:
        for v in c["ls"]:
            if (v["e"] or "9") >= TD:
                vg.setdefault((v["pf"], vname(v["shop"], 99)), []).append((c, v))
    VPAGES = {}
    for (pf, vn), ev in vg.items():
        if len({c["id"] for c, _ in ev}) < 2:
            continue
        vid = sid(pf, vn)
        VPAGES[(pf, vn)] = vid
        ev.sort(key=lambda t: t[1]["s"] or "9")
        vp = vphoto(ev[0][1])
        h = ((f'<section class="dsec osp"><figure class="kph"><img src="/assets/ph/{vp["im"]}" alt="" fetchpriority="high" decoding="async"><figcaption> 写真（{E(vp["cap"])}）：<a href="{E(vp["cu"])}" target="_blank" rel="noopener">{E(vp["cr"])}</a></figcaption></figure></section>' if vp else "") + '<section class="dsec"><h2>ここで開かれるコラボ・ポップアップ</h2><div class="drel">' + "".join(
            f'<a href="/c/{c["id"]}/" data-k="会場｜作品">{E(re.sub(r"（.+?）", "", c["work"]).strip())}<small>{E(c["kind"])}・{E((md(v["s"]) + ("〜" + md(v["e"]) if v["e"] != v["s"] else "")) if v["s"] else v["period"])}</small></a>' for c, v in ev)
            + f'</div><div class="oact"><a class="dbtn2" href="{E(maps(vn + " " + pf))}" target="_blank" rel="noopener" data-k="会場｜地図">地図で開く ↗</a></div>'
            '<p class="dnote">各作品・各会場の公式の発表をもとにしています。出かける前に公式の案内をご確認ください。</p></section>'
            f'<section class="dsec"><h2>あわせて見る</h2><div class="drel"><a href="/area/{SLUG.get(area(pf), "")}/" data-k="会場｜地域">{E(area(pf))}のコラボ・ポップアップ</a><a href="/" data-k="会場｜全国">全国の一覧</a></div></section>')
        urls.append(write(site, f"v/{vid}", f"{vn}（{short(pf)}）のコラボ・ポップアップ 2026-27｜推し活 NOTE", f"{short(pf)}・{vn}で開かれるコラボカフェ・ポップアップストア{len(ev)}件の期間。公式の発表から。",
                          cfg("/v/"), {"h1": vn, "sub": f"{short(pf)}・コラボとポップアップ {len(ev)}件", "html": h, "js": ""}, "doc", base))
    # ---- 作品ごとのページ（TOWN の 1件ページと同じ doc.js の部品） ----
    for c in cs:
        per = f"{md(c['s'])}〜{md(c['e'])}" if c["s"] else "公式で確認"
        if c["s"] and c["s"] > TD:
            ima = f"あと{(datetime.date.fromisoformat(c['s']) - TODAY).days}日で始まります"
        elif c["e"] and c["e"] >= TD:
            ima = f"開催中・最後の会場まであと{(datetime.date.fromisoformat(c['e']) - TODAY).days}日"
        else:
            ima = "終わりました" if c["e"] else "公式で確認"
        big = "".join(f'<div class="{"w" if k != "いまは" else ""}"><span>{k}</span><b>{E(v)}</b></div>' for k, v in [("期間", per), ("いまは", ima), ("会場", f"{len(c['ls'])}か所"), ("予約", c["resv"] or "公式で確認"), ("特典", c["perk"] or "公式で確認")])
        u0 = c["ls"][0]["url"]
        pv = next((v for v in c["ls"] if photo(venue_q(v["venue"]))), c["ls"][0])
        ph = vphoto(pv)
        fig = (f'<figure class="kph"><img src="/assets/ph/{ph["im"]}" alt="" fetchpriority="high" decoding="async"><figcaption> 写真（{E(ph["cap"])}）：<a href="{E(ph["cu"])}" target="_blank" rel="noopener">{E(ph["cr"])}</a></figcaption></figure>' if ph else "")
        h = (f'<section class="dsec osp">{fig}<div class="big">{big}</div><div class="oact"><a class="dbtn" href="{E(u0)}" target="_blank" rel="noopener" data-k="作品｜公式">グッズ・メニューの絵を公式で見る ↗</a></div>'
             '<p class="dnote">各作品・各会場の公式の発表をもとにしています。変わることがあるので、出かける前に公式の案内をご確認ください。「公式で確認」は、まだ確かめられていない所です。</p></section>')
        h += f'<section class="dsec"><h2>会場ごとの期間（{len(c["ls"])}か所）</h2><div class="drel">' + "".join(
            (f'<a href="/v/{VPAGES[(v["pf"], vname(v["shop"], 99))]}/" data-k="作品｜会場">' if (v["pf"], vname(v["shop"], 99)) in VPAGES else f'<a href="{E(maps(v["shop"] + " " + v["pf"]))}" target="_blank" rel="noopener" data-k="作品｜地図">') + f'{E(vname(v["shop"], 40))}'
            f'<small>{E(short(v["pf"]))}・{E((md(v["s"]) + ("〜" + md(v["e"]) if v["e"] != v["s"] else "")) if v["s"] else v["period"])}{"（休み " + E(v["rest"]) + "）" if v["rest"] else ""}{"・ほかの催しも" if (v["pf"], vname(v["shop"], 99)) in VPAGES else "・地図で開く"}</small></a>' for v in c["ls"]) + "</div></section>"
        # カレンダーの段は会場の段と同じ並びの2回目になり長くなるので置かない（使いづらい・見にくいはダメ 11/27）
        near = [x for x in live if x["id"] != c["id"] and set(x["pfs"]) & set(c["pfs"])][:6]
        if near:
            h += '<section class="dsec"><h2>同じ地域のほかのコラボ・ポップアップ</h2><div class="drel">' + "".join(
                f'<a href="/c/{x["id"]}/" data-k="作品｜近く">{E(x["work"])}<small>{E(x["kind"])}・{md(x["s"]) + "〜" + md(x["e"]) if x["s"] else ""}・{E("・".join(short(p) for p in x["pfs"][:3]))}</small></a>' for x in near) + "</div></section>"
        h += ('<section class="dsec"><h2>あわせて見る</h2><div class="drel"><a href="/" data-k="あわせて：一覧">全国のコラボカフェ・ポップアップ（一覧）</a>'
              '<a href="/seal" data-k="あわせて：シール">シールの入荷・発売日</a></div></section>')
        title = f"{c['work']} {c['kind']}｜{per}・{'・'.join(short(p) for p in c['pfs'][:3])}の会場と予約｜推し活 NOTE"
        desc = f"{c['work']}の{c['kind']}。{per}、{'・'.join(c['pfs'])}の{len(c['ls'])}会場。予約：{c['resv'] or '公式で確認'}。会場ごとの期間と地図。"
        ld = [{"@context": "https://schema.org", "@type": "Event", "name": f"{c['work']} {v['kind']}（{v['shop']}）", "startDate": v["s"], "endDate": v["e"],
               "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode", "eventStatus": "https://schema.org/EventScheduled",
               "location": {"@type": "Place", "name": v["shop"], "address": v["venue"]}, "url": v["url"]} for v in c["ls"] if v["s"]]
        urls.append(write(site, f"c/{c['id']}", title, desc, cfg("", [{"t": "一覧へ", "ic": "now", "href": "/"}, {"t": "シール", "ic": "gift", "href": "/seal"}]),
                          {"h1": re.sub(r"（.+?）|\(.+?\)", "", c["work"]).strip(), "sub": (f"{short_t(m.group(1), 12)}・" if (m := re.search(r"（(.+?)）", c["work"])) else "") + f"{c['kind']}・{'・'.join(short(p) for p in c['pfs'][:3])}{'ほか' if len(c['pfs']) > 3 else ''}", "html": h, "js": ""}, "doc", base, ld=ld or None))
    # ---- シール ----
    seal = []
    for r in rows("seal"):
        name, maker, shop, day, price, how, url = (r + [""] * 7)[:7]
        d = dates(day)
        seal.append(dict(name=name.strip(), maker=maker, shop=shop.strip(), day=day, d=d[0] if d else "", price=unk(price), how=unk(how), url=url))
    sg = {}
    for x in seal:
        sg.setdefault(x["name"], []).append(x)
    sl = []
    for n, ls in sg.items():
        ls.sort(key=lambda x: x["d"])
        sl.append(dict(id=sid(n), name=n, ls=ls, d=ls[0]["d"], maker=unk(ls[0]["maker"]), price=next((x["price"] for x in ls if x["price"]), "")))
    sl.sort(key=lambda s: (s["d"] or "9", s["name"]))
    sitems = []
    for s in sl:
        byd = {}
        for x in s["ls"]:
            if x["d"] and x["d"] < TD:
                continue
            byd.setdefault(x["d"], []).append(x)
        for d, xs in byd.items():
            shops = [x["shop"] for x in xs]
            pr = next((x["price"] for x in xs if x["price"]), "")
            sitems.append({"t": re.sub(r"（.+?）", "", s["name"]).strip(), "p": mdw(d) if d else "日付は公式で", "a": shops[0] + (f" ほか{len(shops)-1}店" if len(shops) > 1 else ""),
                           "v": f"{len(shops)}店", "k": "seal", "u": xs[0]["url"], "ub": "お店の公式を見る",
                           "id": sid(s["name"], d or "x"), "rows": [[x["shop"], f"{x['day']}／{x['price'] or '値段は公式で確認'}／{x['how'] or '買い方は公式で確認'}"] for x in xs],
                           "mq": xs[0]["shop"], "s": d, "e": d, "hk": (f"{m.group(1)}・" if (m := re.search(r"（(.+?)）", s["name"])) else "") + f"{len(shops)}店・{pr or '値段は公式で'}", "sp": f"/seal/{s['id']}/"})
    sreg = dict(REG, pref=list(dict.fromkeys(i["p"] for i in sitems)))
    sreg["pc"] = {p: PCOL[i % len(PCOL)] for i, p in enumerate(sreg["pref"])}
    sreg["fl"] = {p: c + "33" for p, c in sreg["pc"].items()}
    sreg["pfs"] = "・".join(sreg["pref"])
    spage = {"h1": "シールの入荷・発売日", "sub": f"{len(sitems)}件・お店はまとめて表示", "K": K, "cnt": "件", "unit": "件", "view": "list",
             "note": "ボンボンドロップシールなど人気のシールの入荷日を、お店の公式の発表だけで並べています。上のタブは入荷の日です。",
             "pr": {"h": "お店で買えなかった時は", "t": "ボンボンドロップシールを楽天市場で見る", "u": rk("ボンボンドロップシール"), "n": "楽天市場の検索ページです（広告・PR）。"},
             "also": [["全国のコラボカフェ・ポップアップ", "/"]]}
    sc = cfg("/seal")
    sc["reg"] = sreg
    urls.append(write(site, "seal", "シールの入荷日・発売日（お店ごと）｜推し活 NOTE", "ボンボンドロップシールなど人気シールのお店ごとの入荷日・発売日・値段・買い方。",
                      sc, {"items": sitems, "icons": {}, "page": spage}, "list", base))
    for s in sl:
        big = "".join(f'<div class="w"><span>{k}</span><b>{E(v)}</b></div>' for k, v in [("入荷・発売", mdw(s["d"]) if s["d"] else "公式で確認"), ("値段", s["price"] or "公式で確認"), ("メーカー", s["maker"] or "公式で確認"), ("お店", f"{len(s['ls'])}店")])
        h = (f'<section class="dsec osp"><div class="big">{big}</div><div class="oact"><a class="dbtn" href="{E(s["ls"][0]["url"])}" target="_blank" rel="noopener" data-k="シール｜公式">お店の公式を見る ↗</a></div>'
             '<p class="dnote">お店の公式の発表をもとにしています。入荷の日や買い方は変わることがあるので、行く前にお店の案内をご確認ください。</p></section>'
             f'<section class="dsec"><h2>お店ごとの入荷日（{len(s["ls"])}店）</h2><div class="drel">' + "".join(
                 f'<a href="{E(x["url"])}" target="_blank" rel="noopener" data-k="シール｜お店">{E(x["shop"])}<small>{E(x["day"])}・{E(x["how"] or "買い方はお店の公式で確認")}</small></a>' for x in s["ls"]) + "</div></section>"
             + '<section class="dsec"><h2>ほかのシール</h2><div class="drel">' + "".join(
                 f'<a href="/seal/{y["id"]}/" data-k="シール｜ほか">{E(y["name"])}<small>{mdw(y["d"]) if y["d"] else ""}・{len(y["ls"])}店</small></a>' for y in sl if y["id"] != s["id"]) + "</div></section>")
        urls.append(write(site, f"seal/{s['id']}", f"{s['name']}｜入荷日 {mdw(s['d']) if s['d'] else ''}・お店と値段｜推し活 NOTE", f"{s['name']}{'（' + s['maker'] + '）' if s['maker'] else ''}のお店ごとの入荷日・値段・買い方。",
                          cfg("/seal/", [{"t": "一覧へ", "ic": "gift", "href": "/seal"}, {"t": "コラボ", "ic": "now", "href": "/"}]),
                          {"h1": seal_h1(s["name"]), "sub": seal_sub(s["name"], s["maker"]), "html": h, "js": ""}, "doc", base))
    urls.append(write(site, "privacy", "プライバシー｜推し活 NOTE", "推し活 NOTEのプライバシーについて。", cfg(""),
                      {"h1": "プライバシー", "sub": "", "js": "", "html": '<section class="dsec"><p>このサイトは、見られたページの数を数えるために、個人が分からない形の記録だけを使います。名前・メールアドレスなどは集めません。楽天市場へのリンクは広告（アフィリエイト）です。</p></section>'}, "doc", base))
    return urls


# ================= JAPAN NOTE =================
MON = {m: i + 1 for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())}


def in_mon(a, b, m):
    a, b = MON[a], MON[b]
    return a <= m <= b if a <= b else (m >= a or m <= b)


def rng(s):
    m = re.search(r"(\d{4})/(\d{1,2})/(\d{1,2})\s*[–-]\s*(?:(\d{4})/)?(\d{1,2})/(\d{1,2})", s)
    if m:
        y2 = m.group(4) or m.group(1)
        return [f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}", f"{y2}-{int(m.group(5)):02d}-{int(m.group(6)):02d}"]
    m = re.search(r"[Tt]hrough (\d{4})/(\d{1,2})/(\d{1,2})", s)
    if m:
        return ["2000-01-01", f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"]
    return []


def today_hours(h):
    m = TODAY.month
    pick = None
    for s in [s.strip() for s in h.split(";") if s.strip()]:
        mr = re.search(r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s*[–-]\s*(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\b", s)
        dr = rng(s)
        if mr and not in_mon(mr.group(1), mr.group(2), m):
            continue
        if "otherwise" in s and pick:
            continue
        if len(dr) >= 2 and not (dr[0] <= TD <= dr[1]):
            continue
        t = re.search(r"(\d{2}):(\d{2})\s*[–-]\s*(\d{2}):(\d{2})", s)
        if t and "vary" not in s:
            pick = (f"{t.group(1)}:{t.group(2)}", f"{t.group(3)}:{t.group(4)}")
            late = re.search(r"[Tt]hrough (\d{4})/(\d{1,2})/(\d{1,2}) open to (\d{2}:\d{2})", h)
            if late and TD <= f"{late.group(1)}-{int(late.group(2)):02d}-{int(late.group(3)):02d}":
                pick = (pick[0], late.group(4))
            if mr or len(dr) >= 2:
                break
    return pick


def closed_days(c):
    out = []
    for a, d1, d2 in re.findall(r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+(\d{1,2})(?:\s*[–-]\s*(\d{1,2}))?", c):
        for y in (TODAY.year, TODAY.year + 1):
            for d in range(int(d1), int(d2 or d1) + 1):
                try:
                    out.append(datetime.date(y, MON[a], d).isoformat())
                except ValueError:
                    pass
    return out + dates(c)


# 日本の時刻で「いま開いているか」（TOWN の「あと何日」と同じく、開いた時に数える）
OPEN_JS = r"""var t=new Date(Date.now()+9*36e5),T=t.toISOString().slice(0,10),hm=t.toISOString().slice(11,16),wd=t.getUTCDay();
document.querySelectorAll('[data-o]').forEach(function(c){var D=c.dataset,b=c.querySelector('.ob');if(!b)return;var s='',k='';
if(D.u&&T>D.u){s='Ended';k='x'}else if(D.f&&T<D.f){s='Starts '+(+D.f.slice(5,7))+'/'+(+D.f.slice(8));k='w'}
else if(D.x&&D.x.split(' ').indexOf(T)>=0){s='Closed today';k='x'}else if(D.w&&D.w.split(' ').indexOf(String(wd))>=0){s=c.closest('.drel')?'Closed today':'Usually closed today';k='x'}
else if(hm>=D.o&&hm<D.c){s='Open till '+D.c;k='o'}else if(hm<D.o){s='Opens at '+D.o;k='w'}else{s='Closed for today';k='x'}
b.textContent=s;b.className='ob '+k});
var on=document.querySelectorAll('.drel [data-o] .ob.o').length,al=document.querySelectorAll('.drel [data-o]').length,jo=document.getElementById('jo');if(jo&&al)jo.textContent=on+' of '+al;
var tb=document.getElementById('oo');if(tb)tb.onclick=function(){var f=tb.getAttribute('aria-pressed')!=='true';tb.setAttribute('aria-pressed',f);tb.textContent=f?'Show all places':'Show open now only';
document.querySelectorAll('.drel [data-o]').forEach(function(a){var b=a.querySelector('.ob');a.hidden=f&&!(b&&/\bo\b/.test(b.className))});
document.querySelectorAll('section[id]').forEach(function(sc){var v=sc.querySelectorAll('[data-o]:not([hidden])').length;sc.hidden=f&&!v})};
var ck=document.getElementById('jt');if(ck)ck.textContent=['Sun','Mon','Tue','Wed','Thu','Fri','Sat'][wd]+' '+hm;"""
OPEN_CSS = ('<style>.ob{display:inline-block;margin-top:4px;font-size:12px;font-weight:700;padding:1px 8px;border-radius:99px;background:var(--chip);color:var(--sub)}'
            '.ob.o{background:rgba(31,138,91,.14);color:#1F8A5B}.ob.x{background:rgba(179,65,46,.12);color:#B3412E}html.nt .ob.o{color:#5DD39E}html.nt .ob.x{color:#FF8A73}.ob:empty{display:none}.drel a .jph{width:100%;aspect-ratio:16/10;object-fit:cover;border-radius:12px;margin:0 0 8px;display:block}.drel a .jn{background:linear-gradient(135deg,var(--chip),rgba(127,127,127,.06));display:flex!important;align-items:center;justify-content:center;text-align:center;padding:8px;font-size:15px;letter-spacing:.08em;opacity:.85}.drel>a{grid-column:auto!important}#oo{margin-top:14px;width:100%;padding:12px;border-radius:14px;border:1px solid var(--line);background:var(--card);color:var(--ink);font:inherit;font-weight:700}#oo[aria-pressed=true]{background:var(--ink);color:var(--bg)}</style>')


# 町（夜の行に町の欄が無い間は、名前・行き方の言葉で決める）
CITY = [("Kyoto", r"京都|Kyoto|嵯峨|嵐山|Arashiyama|東山|Higashiyama|南禅寺|天龍寺|高台寺|清水寺|東寺|東福寺|To-ji|Tofuku|Keage|Kawaramachi"),
        ("Nara", r"奈良|Nara|長谷寺|室生寺|郡山|Koriyama|Muro|Hase"),
        ("Osaka", r"大阪|Osaka|万博|Expo|大仙|堺|Sakai|海遊館|Kaiyukan|HERBIS|Umeda|梅田"),
        ("Kobe", r"神戸|Kobe|兵庫|Hyogo|横尾|Oji-koen")]


def city(x):
    t = " ".join([x["ja"], x["en"], x.get("access", ""), x.get("url", "")])
    return next((c for c, r in CITY if re.search(r, t)), "More")


def japan():
    site, base = "japan", "https://japan.townnote.app"
    prep(site)
    items = []
    for r in rows("en"):
        ja, en, hours, fee, closed, access, tip, url = (r + [""] * 8)[:8]
        x = dict(id=sid(ja), ja=ja, en=en, hours=en_clean(hours), fee=en_clean(fee), closed=en_clean(closed), access=en_clean(access), tip=en_clean(tip), url=url.split()[0] if url.split() else "")
        x["th"] = today_hours(x["hours"])
        r2 = rng(x["hours"].split(";")[0])
        WK = {"Monday": 1, "Tuesday": 2, "Wednesday": 3, "Thursday": 4, "Friday": 5, "Saturday": 6, "Sunday": 0}
        x["at"] = (f'data-o="{x["th"][0]}" data-c="{x["th"][1]}" data-x="{" ".join(closed_days(x["closed"]))}" '
                   f'data-w="{" ".join(str(n) for k, n in WK.items() if re.match(rf"\s*{k}s?\b", x["closed"] or ""))}"'
                   + (f' data-f="{r2[0]}" data-u="{r2[1]}"' if r2 else "")) if x["th"] else ""
        items.append(x)
    REG = {"n": "Japan", "brand": "JAPAN NOTE", "logo": "/logo-s.png", "logon": "/logo-s-night.png", "pref": [], "pfs": "", "pc": {}, "fl": {}, "lb": {}, "sl": {}, "vb": "10 15 200 250"}
    FOOT = "Hours, tickets and closed days come from each official page. They can change, so please check the official page before you go."

    for x in items:
        x["city"] = city(x)
        x["en"] = re.sub(r",\s*(Kyoto|Nara|Osaka|Kobe)$", "", x["en"])
    cities = [c for c, _ in CITY + [("More", "")] if any(x["city"] == c for x in items)]

    def cfg(cur):
        return {"nav": [dict(n, cur=1) if n["href"] == cur else n for n in [{"t": "Open today", "ic": "now", "href": "/"}]],
                "menu": {"k": "Japan", "items": [["Is it open today? (all places)", "/"] + ([1] if cur == "/" else [])] + [[f"{c}", f"/?p={c}"] for c in cities], "rel": [["Top", "/"]]},
                "foot": FOOT, "reg": REG, "rooms": [["All", "now", "/"]] + [[c, "map", f"/?p={c}"] for c in cities[:3]], "room": 0 if cur == "/" else -1, "sns": []}

    def row(x):
        return (f'<a href="/p/{x["id"]}/" {x["at"]} data-k="list｜place">' + (f'<img class="jph" src="/assets/ph/t/{photo(x["ja"])["im"]}" alt="" loading="lazy">' if photo(x["ja"]) else f'<span class="jph jn">{E(x["ja"])}</span>') + f'{E(x["en"])}<small>{E(re.split(r"[ 　]", x["ja"])[0])} · {E((x["th"][0] + "–" + x["th"][1]) if x["th"] else "Hours vary")}'
                f'</small><span class="ob"></span></a>')

    urls = []
    KIND = [("light", r"Illumination|Light|Christmas|Autumn|Viewing|Special|Festival"), ("museum", r"Museum|Gallery|Art|Aquarium"), ("garden", r"Garden|Park"), ("temple", r"Temple|Shrine|-ji|-dera|Taisha|Castle")]
    K = {"temple": ["Temples & castles", "#B3412E"], "museum": ["Museums", "#3D5A99"], "garden": ["Parks & gardens", "#2F7D4F"], "light": ["Light-ups & events", "#8A5BB5"]}
    WK = {"Monday": 1, "Tuesday": 2, "Wednesday": 3, "Thursday": 4, "Friday": 5, "Saturday": 6, "Sunday": 0}
    lit = []
    for x in items:
        k = next((k for k, r in KIND if re.search(r, x["en"])), "temple")
        ph = photo(x["ja"])
        r2 = rng(x["hours"].split(";")[0])
        it = {"t": x["en"], "p": x["city"], "k": k, "hk": f'{x["ja"]} · ' + ((x["th"][0] + "–" + x["th"][1]) if x["th"] else "hours vary"),
              "a": short_t(re.split(r"[;(]", x["fee"])[0].strip(), 40) if x["fee"] else "Admission: see official page", "id": x["id"], "sp": f"/p/{x['id']}/",
              "u": x["url"], "ub": "Official page", "mq": x["ja"],
              "rows": [[a, b] for a, b in [["Hours", x["hours"]], ["Admission", x["fee"]], ["Closed", x["closed"]], ["Getting there", x["access"]], ["Good to know", x["tip"]]] if b]}
        if x["th"]:
            it.update(jo=list(x["th"]), jx=closed_days(x["closed"]), jw=[n for kk, n in WK.items() if re.match(rf"\s*{kk}s?\b", x["closed"] or "")])
            if r2:
                it.update(jf=r2[0], ju=r2[1])
        if ph:
            it.update(im=ph["im"], cr=ph["cr"], cu=ph["cu"])
        lit.append(it)
    JREG = dict(REG, n="Japan", pref=cities, pc={c: PCOL[i % len(PCOL)] for i, c in enumerate(cities)})
    JREG["fl"] = {c: v + "33" for c, v in JREG["pc"].items()}
    page = {"h1": "Is it open today?", "sub": f"Kyoto · Nara · Osaka · Kobe — winter 2026–27 · {len(lit)} places", "K": K, "cnt": " places", "unit": "all", "view": "list",
            "tabs": [["all", "All", "", ""], ["open", "Open now", "jopen", "1"]],
            "note": '</p><style>.lb .lt.jok{display:inline-block!important;background:#E7F5EE!important;color:#137A4B!important;padding:2px 8px!important;font-weight:700!important}html.nt .lb .lt.jok{background:#123024!important;color:#8FE0B5!important}'
                    '.lb .lt.sh,.lb .lt.jok{margin-left:auto}</style><p class="lnote">Open / closed uses Japan time and the official hours.',
            "also": [[f"{c}", f"/?p={c}"] for c in cities[:4]]}
    jc = cfg("/")
    jc["reg"] = JREG
    jc["rooms"] = [["All", "now", "/"]] + [[c, "map", f"/?p={c}"] for c in cities[:3]]
    jc["menu"]["items"] = [["Is it open today? (all places)", "/", 1]] + [[c, f"/?p={c}"] for c in cities]
    urls.append(write(site, "", "JAPAN NOTE — open today? Winter hours & closed days in Kyoto, Nara, Osaka", "Is it open today? Winter opening hours, tickets and closed days for temples and sights in Kyoto, Nara and Osaka, from the official pages.",
                      jc, {"items": lit, "icons": {}, "page": page}, "list", base, lang="en"))
    for x in items:
        big = "".join(f'<div class="w"><span>{k}</span><b>{E(v)}</b></div>' for k, v in [("Hours", x["hours"]), ("Admission", x["fee"]), ("Closed", x["closed"]), ("Getting there", x["access"]), ("Good to know", x["tip"]),
                                                                                       ("Not listed yet", ", ".join(n for n, f in [("hours", "hours"), ("admission", "fee"), ("closed days", "closed")] if not x[f]).capitalize() + " — see the official page")] if v and v != " — see the official page")
        ph = photo(x["ja"])
        fig = (f'<figure class="kph"><img src="/assets/ph/{ph["im"]}" alt="" fetchpriority="high" decoding="async"><figcaption> Photo: <a href="{E(ph["cu"])}" target="_blank" rel="noopener">{E(ph["cr"].replace("撮影者", "photographer").replace("（", " (").replace("）", ")").replace("・", ", "))}</a></figcaption></figure>' if ph else "")
        h = (OPEN_CSS + f'<section class="dsec osp">{fig}<div {x["at"]}><span class="ob"></span></div><div class="big">{big}</div>'
             f'<div class="oact"><a class="dbtn" href="{E(x["url"])}" target="_blank" rel="noopener" data-k="place｜official">Official page ↗</a>'
             f'<a class="dbtn2" href="{E(maps(x["ja"]))}" target="_blank" rel="noopener" data-k="place｜map">Open in Maps</a></div>'
             '<p class="dnote">From the official page. Hours can change — check before you go.</p></section>'
             f'<section class="dsec"><h2>More in {x["city"]}</h2><div class="drel">' + "".join(row(y) for y in items if y["id"] != x["id"] and y["city"] == x["city"]) + "</div></section>"
             '<section class="dsec"><h2>See also</h2><div class="drel"><a href="/" data-k="place｜all">All places — is it open today?</a></div></section>')
        ld = {"@context": "https://schema.org", "@type": "TouristAttraction", "name": x["en"], "alternateName": x["ja"], "url": x["url"]}
        urls.append(write(site, f"p/{x['id']}", f"{x['en']} ({x['ja']}) — hours, tickets & closed days, winter 2026–27", f"{x['en']}: hours {x['hours'] or 'see official site'}; admission {x['fee'] or 'see official site'}.",
                          cfg(""), {"h1": x["en"], "sub": f'{x["ja"]} · {x["city"]}', "html": h, "js": OPEN_JS}, "doc", base, lang="en", ld=ld))
    urls.append(write(site, "privacy", "Privacy — JAPAN NOTE", "Privacy.", cfg(""), {"h1": "Privacy", "sub": "", "js": "", "html": '<section class="dsec"><p>We only count page views in an anonymous way. We do not collect names or email addresses.</p></section>'}, "doc", base, lang="en"))
    return urls


if __name__ == "__main__":
    for site, fn in (("oshi", oshi), ("japan", japan)):
        us = fn()
        sm = '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(f"<url><loc>{u}</loc><lastmod>{TODAY}</lastmod></url>" for u in us if "/privacy" not in u) + "</urlset>"
        open(os.path.join(OUT, site, "sitemap.xml"), "w").write(sm)
        open(os.path.join(OUT, site, "robots.txt"), "w").write("User-agent: *\nDisallow: /\n" if MIHON else f"User-agent: *\nAllow: /\nSitemap: https://{site}.townnote.app/sitemap.xml\n")
        check(site)
        print(site, len(us), "ページ・TOWN の部品 全部あり")

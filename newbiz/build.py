# 11/30 新しい事業（20事業の 1推し活・2シール・4英語）のHP。
# 元＝夜が公式で確かめた行（newbiz/data/*.tsv）。出し先＝ newbiz/site/{oshi,japan}/ → Pages「townnote-new」→ 入口 Worker（gate）が
#   oshi.townnote.app → /oshi/ 、 japan.townnote.app → /japan/ に取り次ぐ。
# 決まり：公式に書いてある事だけ・分からない欄は「公式で確認」・お金のリンクは1ページ1本で本文の下（PR の印）。
# 見た目（11/30 owner「いつもと同じだUI/UXを素晴らしいものに」）：TOWN の新しい土台と同じ型。
#   1書体（端末の字）・字の大きさ3つ（13/15/24）・白地に細線・同じ形のカード・色は分野の目印だけ・貼り付く部品は1ページ1本・昼と夜。
#   こだわり1つ：推し活＝「いま開催中・あと何日」をその場で数える／英語＝「いま開いているか」を日本の時刻で出す。
# 11/30 owner「本番じゃないよな？」→ OK が出るまで見本（noindex・robots Disallow）。OK が出たら MIHON=False。
import csv, datetime, hashlib, html, json, os, re, urllib.parse

MIHON = True
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "site")
RK = "https://hb.afl.rakuten.co.jp/hgc/58b50f43.00cd84ff.58b50f44.4872e82d/?pc="
JST = datetime.timezone(datetime.timedelta(hours=9))
TODAY = datetime.datetime.now(JST).date()
E = html.escape
PREF = r"(北海道|東京都|京都府|大阪府|[^\s・]{2,3}県)"
PORDER = "北海道 青森県 岩手県 宮城県 秋田県 山形県 福島県 茨城県 栃木県 群馬県 埼玉県 千葉県 東京都 神奈川県 新潟県 富山県 石川県 福井県 山梨県 長野県 岐阜県 静岡県 愛知県 三重県 滋賀県 京都府 大阪府 兵庫県 奈良県 和歌山県 鳥取県 島根県 岡山県 広島県 山口県 徳島県 香川県 愛媛県 高知県 福岡県 佐賀県 長崎県 熊本県 大分県 宮崎県 鹿児島県 沖縄県".split()
WD = "月火水木金土日"


def rows(name):
    p = os.path.join(HERE, "data", name + ".tsv")
    return [r for r in csv.reader(open(p, encoding="utf-8"), delimiter="\t") if r and not r[0].startswith("#")]


def sid(*xs):
    return hashlib.sha1("|".join(xs).encode()).hexdigest()[:8]


def rk(word):
    return RK + urllib.parse.quote("https://search.rakuten.co.jp/search/mall/" + urllib.parse.quote(word) + "/", safe="")


def unk(s):
    s = (s or "").strip()
    return "" if not s or re.fullmatch(r"(不明|unknown|未確認|—|-|内容は後日)", s, re.I) else s


def en_clean(s):
    # 「walk: unknown」のような分からない部分は出さない
    s = unk(s)
    s = re.sub(r"[;,]?\s*[^;,]*:\s*unknown", "", s, flags=re.I)
    return s.strip(" ;,")


def md(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d.month}/{d.day}"


def mdw(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d.month}/{d.day}（{WD[d.weekday()]}）"


def dates(s):
    return [f"{y}-{int(a):02d}-{int(b):02d}" for y, a, b in re.findall(r"(\d{4})/(\d{1,2})/(\d{1,2})", s)]


def maps(q):
    return "https://www.google.com/maps/search/?api=1&query=" + urllib.parse.quote(q)


def gcal(title, s, e, where, url):
    e2 = (datetime.date.fromisoformat(e) + datetime.timedelta(days=1)).strftime("%Y%m%d")
    return "https://calendar.google.com/calendar/render?" + urllib.parse.urlencode(
        {"action": "TEMPLATE", "text": title, "dates": s.replace("-", "") + "/" + e2, "location": where, "details": "公式：" + url})


CSS = """:root{--bg:#fff;--ink:#111;--sub:#625D58;--mut:#8A847E;--line:#ECE9E5;--card:#fff;--chip:#F4F2EF;--on:#111;--ont:#fff;
--cafe:#D9467A;--pop:#7A5AF0;--seal:#E0892B;--ok:#1F8A5B;--ng:#B3412E;--sky:transparent;
--sans:-apple-system,BlinkMacSystemFont,"Hiragino Sans","Hiragino Kaku Gothic ProN","Noto Sans JP","Noto Sans CJK JP","Yu Gothic",system-ui,sans-serif}
html.nt{--bg:#0A0E18;--ink:#ECE8E1;--sub:#A3ABBA;--mut:#7D8697;--line:#1F2636;--card:#121826;--chip:#161D2C;--on:#ECE8E1;--ont:#0A0E18;
--cafe:#FF7FA8;--pop:#A794FF;--seal:#F2B064;--ok:#5DD39E;--ng:#FF8A73;color-scheme:dark}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
html{background:var(--bg)}
body{margin:0;background:var(--bg);color:var(--ink);font:400 15px/1.65 var(--sans);-webkit-font-smoothing:antialiased;overflow-x:clip;transition:background-color .4s,color .4s}
a{color:inherit;text-decoration:none}button,select{font:inherit;color:inherit}
.w{max-width:760px;margin:0 auto;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}
@media (prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}}
/* 上 */
.top{position:relative;padding-block:14px 0}
.top .w{display:flex;align-items:center;justify-content:space-between;gap:12px}
.brand{display:flex;align-items:center;gap:9px;font-weight:700;letter-spacing:.04em;font-size:15px}
.brand i{width:22px;height:22px;border-radius:7px;background:var(--on);display:grid;place-items:center;color:var(--ont);font-style:normal;font-size:12px}
.tg{width:38px;height:38px;border-radius:50%;border:1px solid var(--line);background:var(--card);display:grid;place-items:center;cursor:pointer}
.tg svg{width:18px;height:18px}.tg .mo{display:none}html.nt .tg .su{display:none}html.nt .tg .mo{display:block}
/* 頭 */
.hero{position:relative;padding-block:26px 18px}
.hero:before{content:"";position:absolute;inset:-60px 0 0;z-index:-1;pointer-events:none;opacity:0;transition:opacity .6s;
background:radial-gradient(1px 1px at 12% 30%,#fff,transparent),radial-gradient(1px 1px at 28% 12%,#fff,transparent),radial-gradient(1.5px 1.5px at 44% 40%,#fff,transparent),radial-gradient(1px 1px at 63% 18%,#fff,transparent),radial-gradient(1px 1px at 78% 36%,#fff,transparent),radial-gradient(1.5px 1.5px at 90% 10%,#fff,transparent),radial-gradient(1px 1px at 6% 62%,#fff,transparent),radial-gradient(1px 1px at 54% 70%,#fff,transparent),radial-gradient(1px 1px at 84% 66%,#fff,transparent)}
html.nt .hero:before{opacity:.55}
.eyebrow{font-size:13px;color:var(--sub);letter-spacing:.06em;margin:0 0 6px}
h1{font-size:24px;line-height:1.4;margin:0 0 8px;font-weight:700;text-wrap:balance;letter-spacing:.01em}
.lead{color:var(--sub);margin:0;font-size:15px;max-width:36em}
.count{display:flex;gap:18px;margin-top:14px;font-size:13px;color:var(--sub)}.count b{color:var(--ink);font-size:15px;margin-right:2px}
/* 貼り付く絞り込み（1ページに1本） */
.bar{position:sticky;top:0;z-index:5;background:var(--bg);border-bottom:1px solid var(--line);padding-block:10px}
.bar .w{display:flex;gap:8px;align-items:center;overflow-x:auto;scrollbar-width:none}.bar .w::-webkit-scrollbar{display:none}
.seg{display:flex;background:var(--chip);border-radius:99px;padding:3px;flex:none}
.seg button{border:0;background:none;padding:7px 14px;border-radius:99px;font-size:13px;color:var(--sub);cursor:pointer;white-space:nowrap}
.seg button[aria-pressed=true]{background:var(--card);color:var(--ink);font-weight:700;box-shadow:0 1px 2px rgba(0,0,0,.08)}
.sel{flex:none;appearance:none;border:1px solid var(--line);background:var(--card);border-radius:99px;padding:8px 30px 8px 14px;font-size:13px;
background-image:linear-gradient(45deg,transparent 50%,var(--sub) 50%),linear-gradient(135deg,var(--sub) 50%,transparent 50%);background-position:calc(100% - 16px) 52%,calc(100% - 11px) 52%;background-size:5px 5px;background-repeat:no-repeat}
.bar a.lk{flex:none;font-size:13px;padding:8px 14px;border:1px solid var(--line);border-radius:99px;white-space:nowrap}
/* カード（同じ形・2列） */
.grid{display:grid;grid-template-columns:1fr 1fr;gap:10px;padding-block:16px 8px}
@media (max-width:359px){.grid{grid-template-columns:1fr}}
.cd{display:flex;flex-direction:column;gap:6px;min-width:0;padding:14px;border:1px solid var(--line);border-radius:14px;background:var(--card);transition:transform .2s}
.cd:active{transform:scale(.985)}
.kd{display:flex;align-items:center;gap:6px;font-size:13px;color:var(--sub)}.kd:before{content:"";width:7px;height:7px;border-radius:50%;background:var(--c,var(--mut));flex:none}
.cd b{font-size:15px;line-height:1.45;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden;overflow-wrap:anywhere}
.cd .mt{font-size:13px;color:var(--sub);margin-top:auto;overflow-wrap:anywhere;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden;white-space:pre-line}
.st{display:inline-flex;align-self:flex-start;white-space:nowrap;font-size:13px;font-weight:700;padding:2px 9px;border-radius:99px;background:var(--chip);color:var(--sub)}
.st.now{background:color-mix(in srgb,var(--ok) 14%,transparent);color:var(--ok)}.st.end{background:color-mix(in srgb,var(--ng) 13%,transparent);color:var(--ng)}
.st:empty{display:none}.vn .st{justify-self:start}
.none{padding:30px 0;text-align:center;color:var(--sub);font-size:15px}
h2{font-size:15px;margin:30px 0 4px;font-weight:700;letter-spacing:.02em}
h2 small{font-weight:400;color:var(--sub);font-size:13px;margin-left:6px}
/* 1件のページ */
.crumb{font-size:13px;color:var(--sub);padding-block:16px 0}.crumb a{text-decoration:underline;text-underline-offset:3px;text-decoration-color:var(--line)}
.dl{display:grid;grid-template-columns:6.5em 1fr;margin:18px 0 0;border-top:1px solid var(--line)}
.dl dt,.dl dd{margin:0;padding:12px 0;border-bottom:1px solid var(--line)}.dl dt{color:var(--sub);font-size:13px;padding-top:14px}.dl dd{min-width:0;overflow-wrap:anywhere}
.vn{list-style:none;padding:0;margin:8px 0 0;border-top:1px solid var(--line)}
.vn li{padding:14px 0;border-bottom:1px solid var(--line);display:grid;gap:4px}
.vn .pf{font-size:13px;color:var(--sub)}.vn b{font-size:15px;overflow-wrap:anywhere}.vn .pd{font-size:13px;color:var(--sub)}
.acts{display:flex;flex-wrap:wrap;gap:8px;margin-top:6px}
.acts a{font-size:13px;padding:6px 12px;border:1px solid var(--line);border-radius:99px;background:var(--card)}
.pr{margin:30px 0 0;padding:14px;border:1px solid var(--line);border-radius:14px;font-size:13px;color:var(--sub)}
.pr small{display:inline-block;font-size:12px;border:1px solid var(--line);border-radius:4px;padding:0 5px;margin-right:8px}.pr a{color:var(--ink);text-decoration:underline;text-underline-offset:3px}
.cta{position:sticky;bottom:0;z-index:5;background:linear-gradient(transparent,var(--bg) 30%);padding-block:18px calc(12px + env(safe-area-inset-bottom,0px))}
.cta a{display:block;text-align:center;padding:15px;border-radius:14px;background:var(--on);color:var(--ont);font-weight:700;font-size:15px}
.note{font-size:13px;color:var(--mut);padding-block:28px 40px;border-top:1px solid var(--line);margin-top:34px}
.note a{text-decoration:underline;text-underline-offset:3px}
.clock{font-size:13px;color:var(--sub);margin-top:12px}.clock b{color:var(--ink)}
"""

JS = r"""(function(){var d=document.documentElement;try{var m=localStorage.getItem('nt')}catch(e){}
if(m==='1'||(m!=='0'&&matchMedia('(prefers-color-scheme: dark)').matches))d.classList.add('nt');
document.addEventListener('click',function(e){var b=e.target.closest('.tg');if(!b)return;var on=d.classList.toggle('nt');try{localStorage.setItem('nt',on?'1':'0')}catch(e){}});
var t=new Date(Date.now()+9*36e5),T=t.toISOString().slice(0,10),EN=d.lang==='en';
function days(a,b){return Math.round((Date.parse(b)-Date.parse(a))/864e5)}
window.__T=T;
document.addEventListener('DOMContentLoaded',function(){
 document.querySelectorAll('[data-s]').forEach(function(c){var s=c.dataset.s,e=c.dataset.e||s,st=c.querySelector('.st');if(!st)return;
  if(e<T){c.dataset.k='end';st.textContent='終了';st.className='st';}
  else if(s<=T){var n=days(T,e);c.dataset.k='now';st.textContent=n===0?'開催中・きょうまで':(n<=7?'開催中・終わりまであと'+n+'日':'開催中');st.className='st '+(n<=7?'end':'now');}
  else{var n=days(T,s);c.dataset.k='soon';st.textContent=n===1?'あすから':('あと'+n+'日で開始');st.className='st';}
 });
 document.querySelectorAll('[data-day]').forEach(function(c){var n=days(T,c.dataset.day),st=c.querySelector('.st');if(!st)return;
  st.textContent=n<0?'過ぎました':n===0?'きょう':n===1?'あす':'あと'+n+'日';st.className='st'+(n<=1&&n>=0?' now':'');if(n<0)c.dataset.k='end';});
 document.querySelectorAll('[data-o]').forEach(function(c){var st=c.querySelector('.st');if(!st)return;var hm=t.toISOString().slice(11,16);
  var D=c.dataset;if(D.u&&T>D.u){st.textContent='Ended';st.className='st end';return}
  if(D.f&&T<D.f){st.textContent='Starts '+(+D.f.slice(5,7))+'/'+(+D.f.slice(8));st.className='st';return}
  if(D.x&&D.x.split(' ').indexOf(T)>=0){st.textContent='Closed today';st.className='st end';return}
  if(D.w&&D.w.split(' ').indexOf(String(t.getUTCDay()))>=0){st.textContent='Usually closed today';st.className='st end';return}
  var o=c.dataset.o,cl=c.dataset.c;if(hm>=o&&hm<cl){st.textContent='Open till '+cl;st.className='st now'}else if(hm<o){st.textContent='Opens at '+o;st.className='st'}else{st.textContent='Closed for today';st.className='st end'}});
 var ck=document.querySelector('.clock b');if(ck){ck.textContent=['Sun','Mon','Tue','Wed','Thu','Fri','Sat'][t.getUTCDay()]+' '+t.toISOString().slice(11,16)}
 var seg=document.querySelector('.seg'),sel=document.querySelector('.sel');
 function run(){var k=seg?seg.querySelector('[aria-pressed=true]').dataset.v:'all',p=sel?sel.value:'',n=0;
  document.querySelectorAll('.grid .cd').forEach(function(c){var ok=c.dataset.k!=='end'&&(k==='all'||c.dataset.k===k)&&(!p||(' '+c.dataset.p+' ').indexOf(' '+p+' ')>=0);c.hidden=!ok;if(ok)n++});
  var no=document.querySelector('.none');if(no)no.hidden=n>0;
  document.querySelectorAll('.grp').forEach(function(g){g.hidden=!g.querySelector('.cd:not([hidden])')});}
 if(seg)seg.addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;seg.querySelectorAll('button').forEach(function(x){x.setAttribute('aria-pressed',x===b)});run()});
 if(sel)sel.addEventListener('change',run);
 run();
});})();"""

SUN = '<svg class="su" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>'
MOON = '<svg class="mo" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z"/></svg>'
BRAND = {"oshi": ("推し活ノート", "推", "https://oshi.townnote.app"), "japan": ("Japan Open Today", "J", "https://japan.townnote.app")}


def page(site, path, title, desc, body, ld=None, lang="ja", tail=""):
    name, mark, base = BRAND[site]
    canon = base + "/" + (path.strip("/") + "/" if path.strip("/") else "")
    full = os.path.join(OUT, site, path.strip("/"), "index.html")
    os.makedirs(os.path.dirname(full), exist_ok=True)
    ldj = '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + "</script>" if ld else ""
    ja = lang == "ja"
    note = ("公式の発表で確かめた事だけを書いています。期間・時間・値段は変わることがあるので、行く前に必ず公式ページを見てください。" if ja else
            "We only list what the official pages say. Hours and prices can change, so always check the official page before you go.")
    sw = "昼と夜を切り替える" if ja else "Switch light and dark"
    open(full, "w", encoding="utf-8").write(
        f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
        + ('<meta name="robots" content="noindex,nofollow">' if MIHON else "")
        + f'<title>{E(title)}</title><meta name="description" content="{E(desc)}"><link rel="canonical" href="{canon}">'
        f'<meta name="theme-color" content="#ffffff"><meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}"><meta property="og:url" content="{canon}"><meta name="twitter:card" content="summary">'
        f"<style>{CSS}</style><script>{JS}</script>{ldj}</head><body>"
        f'<div class="top"><div class="w"><a class="brand" href="/"><i>{mark}</i>{name}</a><button class="tg" type="button" aria-label="{sw}">{SUN}{MOON}</button></div></div>'
        f'{body}<div class="w">{tail}<p class="note">{note}</p></div></body></html>')
    return canon


def card(href, kind, color, title, meta, attrs=""):
    return (f'<a class="cd" href="{href}" style="--c:var({color})" {attrs}><span class="kd">{E(kind)}</span><b>{E(title)}</b>'
            f'<span class="st"></span><span class="mt">{E(meta)}</span></a>')


# ---------------- 推し活ノート ----------------
def oshi():
    base = BRAND["oshi"][2]
    vs = []
    for r in rows("oshi"):
        work, kind, venue, period, resv, perk, url = (r + [""] * 7)[:7]
        m = re.search(PREF, venue)
        pf = m.group(1) if m else "その他"
        shop = re.sub(r"\s+", " ", venue.replace(pf, " ")).strip(" ・")
        d = dates(period)
        rest = re.search(r"（(.+?)）", period)
        vs.append(dict(work=work.strip(), kind=kind.strip(), venue=venue, pf=pf, shop=shop, period=period, rest=rest.group(1) if rest else "",
                       resv=unk(resv), perk=unk(perk), url=url.split()[0] if url.split() else "", s=d[0] if d else "", e=d[1] if len(d) > 1 else (d[0] if d else "")))
    works = {}
    for v in vs:
        works.setdefault(v["work"], []).append(v)
    cs = []
    for w, ls in works.items():
        ls.sort(key=lambda v: (v["s"] or "9", PORDER.index(v["pf"]) if v["pf"] in PORDER else 99))
        ss = [v["s"] for v in ls if v["s"]]
        es = [v["e"] for v in ls if v["e"]]
        kinds = sorted({re.sub(r"（.+?）", "", v["kind"]) for v in ls})
        pfs = []
        for v in ls:
            if v["pf"] not in pfs:
                pfs.append(v["pf"])
        cs.append(dict(id=sid(w), work=w, ls=ls, kind="・".join(kinds), cafe="カフェ" in "".join(kinds), s=min(ss) if ss else "", e=max(es) if es else "", pfs=pfs,
                       resv=next((v["resv"] for v in ls if v["resv"]), ""), perk=next((v["perk"] for v in ls if v["perk"]), "")))
    cs.sort(key=lambda c: (c["s"] or "9", c["work"]))
    live = [c for c in cs if (c["e"] or "9") >= TODAY.isoformat()]

    def pfshort(p):
        return p if p == "北海道" else p.rstrip("都府県")

    def where(c):
        a = "・".join(pfshort(p) for p in c["pfs"][:3])
        return a + (f"ほか" if len(c["pfs"]) > 3 else "") + f"　{len(c['ls'])}会場"

    def ccard(c):
        per = f"{md(c['s'])}–{md(c['e'])}" if c["s"] else ""
        return card(f"/c/{c['id']}/", c["kind"], "--cafe" if c["cafe"] else "--pop", c["work"], f"{per}\n{where(c)}",
                    f'data-s="{c["s"]}" data-e="{c["e"]}" data-p="{" ".join(c["pfs"])}"')

    urls = []
    for c in cs:
        per = f"{mdw(c['s'])} 〜 {mdw(c['e'])}" if c["s"] else "公式で確認"
        dl = "".join(f"<dt>{k}</dt><dd>{E(v)}</dd>" for k, v in [("期間", per + ("（会場で違います）" if len(c["ls"]) > 1 else "")), ("会場", f"{len(c['ls'])}か所（{'・'.join(c['pfs'])}）"),
                                                                ("予約", c["resv"] or "公式で確認"), ("特典", c["perk"] or "公式で確認")])
        vn = "".join(
            f'<li data-s="{v["s"]}" data-e="{v["e"]}"><span class="pf">{E(v["pf"])}</span><b>{E(v["shop"])}</b><span class="pd">{E(mdw(v["s"]) + " 〜 " + mdw(v["e"]) if v["s"] else v["period"])}'
            + (f"・休み {E(v['rest'])}" if v["rest"] and "不明" not in v["rest"] else "") + '</span><span class="st"></span>'
            f'<span class="acts"><a href="{E(maps(v["shop"] + " " + v["pf"]))}" target="_blank" rel="noopener">地図</a>'
            + (f'<a href="{E(gcal(c["work"] + " " + v["kind"], v["s"], v["e"], v["venue"], v["url"]))}" target="_blank" rel="noopener">カレンダーに入れる</a>' if v["s"] else "")
            + (f'<a href="{E(v["url"])}" target="_blank" rel="noopener">この会場の公式</a>' if v["url"] and v["url"] != c["ls"][0]["url"] else "") + "</span></li>" for v in c["ls"])
        near = [x for x in live if x["id"] != c["id"] and set(x["pfs"]) & set(c["pfs"])][:6]
        body = (f'<div class="w"><p class="crumb"><a href="/">コラボ・ポップアップ</a> › {E(c["pfs"][0])}</p>'
                f'<div class="hero" data-s="{c["s"]}" data-e="{c["e"]}"><p class="eyebrow">{E(c["kind"])}</p><h1>{E(c["work"])}</h1><span class="st"></span>'
                f'<dl class="dl">{dl}</dl></div>'
                f'<h2>会場ごとの期間<small>{len(c["ls"])}か所</small></h2><ul class="vn">{vn}</ul>'
                + (f'<h2>近くのほかのコラボ・ポップアップ</h2><div class="grid">' + "".join(ccard(x) for x in near) + "</div>" if near else "")
                + f'<div class="pr"><small>PR</small><a href="{rk(c["work"] + " グッズ")}" rel="sponsored noopener" target="_blank">{E(c["work"])}のグッズを楽天で探す</a></div></div>'
                + (f'<div class="cta"><div class="w"><a href="{E(c["ls"][0]["url"])}" target="_blank" rel="noopener">公式の発表を見る</a></div></div>' if c["ls"][0]["url"] else ""))
        title = f"{c['work']} {c['kind']}｜{per}・{'・'.join(c['pfs'][:3])}の会場と予約"
        desc = f"{c['work']}の{c['kind']}。{per}、{'・'.join(c['pfs'])}の{len(c['ls'])}会場。予約：{c['resv'] or '公式で確認'}。会場ごとの期間と地図。"
        ld = [{"@context": "https://schema.org", "@type": "Event", "name": f"{c['work']} {v['kind']}（{v['shop']}）", "startDate": v["s"], "endDate": v["e"],
               "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode", "eventStatus": "https://schema.org/EventScheduled",
               "location": {"@type": "Place", "name": v["shop"], "address": v["venue"]}, "url": v["url"]} for v in c["ls"] if v["s"]]
        urls.append(page("oshi", f"c/{c['id']}", title, desc, body, ld or None))

    # シール
    seal = []
    for r in rows("seal"):
        name, maker, shop, day, price, how, url = (r + [""] * 7)[:7]
        d = dates(day)
        seal.append(dict(name=name.strip(), maker=maker, shop=shop, day=day, d=d[0] if d else "", price=unk(price), how=unk(how), url=url))
    sg = {}
    for x in seal:
        sg.setdefault(x["name"], []).append(x)
    sl = []
    for n, ls in sg.items():
        ls.sort(key=lambda x: x["d"])
        sl.append(dict(id=sid(n), name=n, ls=ls, d=ls[0]["d"], maker=ls[0]["maker"], price=next((x["price"] for x in ls if x["price"]), "")))
    sl.sort(key=lambda s: (s["d"] or "9", s["name"]))

    def scard(s):
        shops = "・".join(dict.fromkeys(x["shop"] for x in s["ls"]))
        return card(f"/seal/{s['id']}/", "シール", "--seal", s["name"], f"{mdw(s['d']) if s['d'] else ''}\n{shops}", f'data-day="{s["d"]}"')

    for s in sl:
        dl = "".join(f"<dt>{k}</dt><dd>{E(v)}</dd>" for k, v in [("メーカー", s["maker"]), ("値段", s["price"] or "公式で確認"), ("お店", f"{len(s['ls'])}店")])
        vn = "".join(f'<li><span class="pf">{E(x["day"])}</span><b>{E(x["shop"])}</b><span class="pd">買い方：{E(x["how"] or "お店の公式で確認")}</span>'
                     f'<span class="acts"><a href="{E(maps(x["shop"]))}" target="_blank" rel="noopener">地図</a><a href="{E(x["url"])}" target="_blank" rel="noopener">お店の公式</a></span></li>' for x in s["ls"])
        others = [y for y in sl if y["id"] != s["id"]][:6]
        body = (f'<div class="w"><p class="crumb"><a href="/seal/">シールの入荷</a></p><div class="hero" data-day="{s["d"]}"><p class="eyebrow">シールの入荷・発売</p><h1>{E(s["name"])}</h1>'
                f'<span class="st"></span><dl class="dl">{dl}</dl></div><h2>お店ごとの入荷日<small>{len(s["ls"])}店</small></h2><ul class="vn">{vn}</ul>'
                + ('<h2>ほかのシール</h2><div class="grid">' + "".join(scard(y) for y in others) + "</div>" if others else "")
                + f'<div class="pr"><small>PR</small><a href="{rk("ボンボンドロップシール")}" rel="sponsored noopener" target="_blank">ボンボンドロップシールを楽天で探す</a></div></div>'
                f'<div class="cta"><div class="w"><a href="{E(s["ls"][0]["url"])}" target="_blank" rel="noopener">お店の公式ページを見る</a></div></div>')
        urls.append(page("oshi", f"seal/{s['id']}", f"{s['name']}｜入荷日 {mdw(s['d']) if s['d'] else ''}・お店と値段", f"{s['name']}（{s['maker']}）のお店ごとの入荷日・値段・買い方。", body))

    # 入口
    pfs = [p for p in PORDER if any(p in c["pfs"] for c in live)]
    nv = sum(len(c["ls"]) for c in live)
    body = ('<div class="w"><div class="hero"><p class="eyebrow">全国のコラボカフェ・ポップアップ</p><h1>推しに会える場所を、<br>会場ごとに。</h1>'
            '<p class="lead">期間・予約・特典を公式の発表からまとめています。いま開催中のものと、もうすぐ始まるものがすぐ分かります。</p>'
            f'<p class="count"><span><b>{len(live)}</b>件</span><span><b>{nv}</b>会場</span><span><b>{len(sl)}</b>種類のシール</span></p></div></div>'
            '<div class="bar"><div class="w"><div class="seg" role="group" aria-label="期間"><button type="button" data-v="all" aria-pressed="true">すべて</button>'
            '<button type="button" data-v="now" aria-pressed="false">開催中</button><button type="button" data-v="soon" aria-pressed="false">これから</button></div>'
            '<select class="sel" aria-label="都道府県"><option value="">全国</option>' + "".join(f'<option value="{p}">{p}</option>' for p in pfs) + "</select>"
            '</div></div>'
            '<div class="w"><div class="grid">' + "".join(ccard(c) for c in live) + '</div><p class="none" hidden>この条件のコラボは、いまはありません。</p>'
            '<h2>シールの入荷・発売<small><a href="/seal/">すべて見る ›</a></small></h2><div class="grid">' + "".join(scard(s) for s in sl[:4]) + "</div></div>")
    urls.append(page("oshi", "", "推し活ノート｜コラボカフェ・ポップアップストアの予定（全国・会場ごと）", "全国のアニメ・キャラ・推しのコラボカフェとポップアップストアの予定を会場ごとに。期間・予約・特典を公式の発表から。", body))
    groups = {}
    for s in sl:
        groups.setdefault(s["d"], []).append(s)
    body = ('<div class="w"><p class="crumb"><a href="/">コラボ・ポップアップ</a></p><div class="hero"><p class="eyebrow">シールの入荷・発売</p><h1>人気のシールが、<br>どのお店にいつ入るか。</h1>'
            '<p class="lead">お店の公式の発表だけを、入荷の日の順に並べています。取り置きや整理券の決まりも、お店ごとに書いています。</p></div>'
            + "".join(f'<section class="grp"><h2>{mdw(d) if d else "日付は公式で確認"}</h2><div class="grid">' + "".join(scard(s) for s in ls) + "</div></section>" for d, ls in groups.items())
            + f'<div class="pr"><small>PR</small><a href="{rk("ボンボンドロップシール")}" rel="sponsored noopener" target="_blank">ボンボンドロップシールを楽天で探す</a></div></div>')
    urls.append(page("oshi", "seal", "シールの入荷日・発売日（お店ごと）｜推し活ノート", "ボンボンドロップシールなど人気シールのお店ごとの入荷日・発売日・値段・買い方。", body))
    return urls


# ---------------- Japan Open Today ----------------
MON = {m: i + 1 for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())}


def in_mon(a, b, m):
    a, b = MON[a], MON[b]
    return a <= m <= b if a <= b else (m >= a or m <= b)


def today_hours(h):
    """きょう（日本の日付）に当てはまる「開く–閉まる」。自信が無ければ None（バッジを出さない）。"""
    m = TODAY.month
    segs = [s.strip() for s in re.split(r";", h) if s.strip()]
    pick = None
    for s in segs:
        mr = re.search(r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s*[–-]\s*(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\b", s)
        dr = rng(s)
        if mr and not in_mon(mr.group(1), mr.group(2), m):
            continue
        if "otherwise" in s and pick:
            continue
        if len(dr) >= 2 and not (dr[0] <= TODAY.isoformat() <= dr[1]):
            continue
        t = re.search(r"(\d{2}):(\d{2})\s*[–-]\s*(\d{2}):(\d{2})", s)
        if t and ("vary" not in s):
            pick = (f"{t.group(1)}:{t.group(2)}", f"{t.group(3)}:{t.group(4)}")
            # 「through 2026/12/13 open to 22:00」＝その期間だけ遅くまで（別の区切りに書いてある）
            late = re.search(r"[Tt]hrough (\d{4})/(\d{1,2})/(\d{1,2}) open to (\d{2}:\d{2})", h)
            if late and TODAY.isoformat() <= f"{late.group(1)}-{int(late.group(2)):02d}-{int(late.group(3)):02d}":
                pick = (pick[0], late.group(4))
            if mr or len(dr) >= 2:
                break
    return pick


def rng(s):
    """「2026/10/31–12/13」「2026/11/20–2027/01/12」「Through 2026/12/20」→ [始め, 終わり]（無ければ []）"""
    m = re.search(r"(\d{4})/(\d{1,2})/(\d{1,2})\s*[–-]\s*(?:(\d{4})/)?(\d{1,2})/(\d{1,2})", s)
    if m:
        y2 = m.group(4) or m.group(1)
        return [f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}", f"{y2}-{int(m.group(5)):02d}-{int(m.group(6)):02d}"]
    m = re.search(r"[Tt]hrough (\d{4})/(\d{1,2})/(\d{1,2})", s)
    if m:
        return ["2000-01-01", f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"]
    return []


def closed_days(c):
    out = []
    for a, d1, d2 in re.findall(r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+(\d{1,2})(?:\s*[–-]\s*(\d{1,2}))?", c):
        for y in (TODAY.year, TODAY.year + 1):
            for d in range(int(d1), int(d2 or d1) + 1):
                try:
                    out.append(datetime.date(y, MON[a], d).isoformat())
                except ValueError:
                    pass
    for d in dates(c):
        out.append(d)
    return out


def japan():
    items = []
    for r in rows("en"):
        ja, en, hours, fee, closed, access, tip, url = (r + [""] * 8)[:8]
        x = dict(id=sid(ja), ja=ja, en=en, hours=en_clean(hours), fee=en_clean(fee), closed=en_clean(closed), access=en_clean(access), tip=en_clean(tip), url=url.split()[0] if url.split() else "")
        x["th"] = today_hours(x["hours"])
        r2 = rng(x["hours"].split(";")[0])  # 期間のある催しだけ（1つ目の区切り）
        x["fu"] = f'data-f="{r2[0]}" data-u="{r2[1]}"' if r2 else ""
        WK = {"Monday": 1, "Tuesday": 2, "Wednesday": 3, "Thursday": 4, "Friday": 5, "Saturday": 6, "Sunday": 0}
        x["wk"] = " ".join(str(n) for k, n in WK.items() if re.match(rf"\s*{k}s?\b", x["closed"] or ""))
        x["cl"] = " ".join(closed_days(x["closed"])) if x["closed"] and "open at" not in x["closed"].lower()[:8] else ""
        items.append(x)

    def jcard(x):
        meta = (x["th"][0] + "–" + x["th"][1] if x["th"] else x["hours"][:60]) + (("\n" + re.split(r"[;(]", x["fee"])[0].strip()) if x["fee"] else "")
        at = (f'data-o="{x["th"][0]}" data-c="{x["th"][1]}" data-x="{x["cl"]}" data-w="{x["wk"]}" ' + x["fu"]) if x["th"] else ""
        return card(f"/p/{x['id']}/", x["ja"], "--pop", x["en"], meta, at)

    urls = []
    for x in items:
        dl = "".join(f"<dt>{k}</dt><dd>{E(v)}</dd>" for k, v in [("Hours", x["hours"] or "Check the official page"), ("Admission", x["fee"] or "Check the official page"),
                                                                ("Closed", x["closed"] or "Check the official page"), ("Getting there", x["access"]), ("Good to know", x["tip"])] if v)
        at = (f'data-o="{x["th"][0]}" data-c="{x["th"][1]}" data-x="{x["cl"]}" data-w="{x["wk"]}" ' + x["fu"]) if x["th"] else ""
        others = [y for y in items if y["id"] != x["id"]][:6]
        body = (f'<div class="w"><p class="crumb"><a href="/">All places</a></p><div class="hero" {at}><p class="eyebrow">{E(x["ja"])}</p><h1>{E(x["en"])}</h1><span class="st"></span>'
                f'<p class="clock">Japan time now: <b></b>{" · based on the listed hours" if x["th"] else ""}</p><dl class="dl">{dl}</dl></div>'
                '<h2>More places</h2><div class="grid">' + "".join(jcard(y) for y in others) + "</div></div>"
                + (f'<div class="cta"><div class="w"><a href="{E(x["url"])}" target="_blank" rel="noopener">Official page</a></div></div>' if x["url"] else ""))
        ld = {"@context": "https://schema.org", "@type": "TouristAttraction", "name": x["en"], "alternateName": x["ja"], "url": x["url"]}
        urls.append(page("japan", f"p/{x['id']}", f"{x['en']} ({x['ja']}) — hours, tickets & closed days, winter 2026–27", f"{x['en']}: hours {x['hours'] or 'see official site'}; admission {x['fee'] or 'see official site'}.", body, ld, lang="en"))
    body = ('<div class="w"><div class="hero"><p class="eyebrow">Kyoto · Nara · Osaka</p><h1>Is it open today?</h1>'
            '<p class="lead">Winter hours, tickets and closed days for temples, shrines and sights, checked against each official page. Open / closed is worked out from Japan time.</p>'
            f'<p class="clock">Japan time now: <b></b></p><p class="count"><span><b>{len(items)}</b>places</span></p></div>'
            '<div class="grid">' + "".join(jcard(x) for x in items) + "</div></div>")
    urls.append(page("japan", "", "Japan Open Today — winter hours & closed days in Kyoto, Nara, Osaka", "Is it open today? Winter opening hours, tickets and closed days for temples and sights in Kyoto, Nara and Osaka, from the official pages.", body, lang="en"))
    return urls


if __name__ == "__main__":
    import shutil
    shutil.rmtree(OUT, ignore_errors=True)
    for site, fn in (("oshi", oshi), ("japan", japan)):
        us = fn()
        sm = '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(f"<url><loc>{u}</loc><lastmod>{TODAY}</lastmod></url>" for u in us) + "</urlset>"
        open(os.path.join(OUT, site, "sitemap.xml"), "w").write(sm)
        open(os.path.join(OUT, site, "robots.txt"), "w").write("User-agent: *\nDisallow: /\n" if MIHON else f"User-agent: *\nAllow: /\nSitemap: {BRAND[site][2]}/sitemap.xml\n")
        print(site, len(us), "ページ")

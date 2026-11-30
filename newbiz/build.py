# 11/30 新しい事業（20事業の 1推し活・2シール・4英語）の1件ページを作る。
# 元＝夜が公式で確かめた行（newbiz/data/*.tsv）。出し先＝ newbiz/site/{oshi,japan}/ → Pages「townnote-new」→ 入口 Worker（gate）が
#   oshi.townnote.app → /oshi/ 、 japan.townnote.app → /japan/ に取り次ぐ。
# 決まり：公式に書いてある事だけ・分からない欄は「未確認」・お金のリンクは1ページ1本で本文の下（PR の印）。
import csv, datetime, hashlib, html, json, os, re, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "site")
RK = "https://hb.afl.rakuten.co.jp/hgc/58b50f43.00cd84ff.58b50f44.4872e82d/?pc="
TODAY = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).date()
E = html.escape
PREF = r"(北海道|東京都|京都府|大阪府|[^\s・]{2,3}県)"


def rows(name):
    p = os.path.join(HERE, "data", name + ".tsv")
    return [r for r in csv.reader(open(p, encoding="utf-8"), delimiter="\t") if r and not r[0].startswith("#")]


def sid(*xs):
    return hashlib.sha1("|".join(xs).encode()).hexdigest()[:8]


def rk(word):
    return RK + urllib.parse.quote("https://search.rakuten.co.jp/search/mall/" + urllib.parse.quote(word) + "/", safe="")


def unk(s):
    s = (s or "").strip()
    return s if s and not re.fullmatch(r"(不明|unknown|未確認|—|-)", s) else ""


CSS = """:root{--bg:#fff;--ink:#111114;--sub:#6e6e76;--line:#e6e6ea;--ac:#c2185b;--card:#fafafb}
@media (prefers-color-scheme:dark){:root{--bg:#0b0b0e;--ink:#f2f2f5;--sub:#a0a0aa;--line:#26262c;--ac:#ff6fa5;--card:#141418;color-scheme:dark}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font-family:-apple-system,BlinkMacSystemFont,"Hiragino Sans","Noto Sans JP","Yu Gothic",sans-serif;line-height:1.7;-webkit-font-smoothing:antialiased}
.w{max-width:720px;margin:0 auto;padding:20px max(16px,env(safe-area-inset-left)) 60px}
header{display:flex;align-items:center;justify-content:space-between;padding:6px 0 18px;border-bottom:1px solid var(--line);margin-bottom:22px}
header a{color:inherit;text-decoration:none;font-weight:700;letter-spacing:.06em}header small{color:var(--sub);font-size:12px}
h1{font-size:24px;line-height:1.4;margin:0 0 8px;text-wrap:balance}.lead{color:var(--sub);margin:0 0 20px;font-size:14px}
.tag{display:inline-block;font-size:11px;letter-spacing:.08em;color:var(--ac);border:1px solid currentColor;border-radius:99px;padding:1px 9px;margin-bottom:10px}
dl{display:grid;grid-template-columns:7em 1fr;gap:0;margin:0 0 24px;border-top:1px solid var(--line)}
dt,dd{margin:0;padding:12px 0;border-bottom:1px solid var(--line);font-size:15px}dt{color:var(--sub);font-size:13px}dd{min-width:0;overflow-wrap:anywhere}
a{color:var(--ac)}.btn{display:block;text-align:center;padding:14px;border-radius:12px;background:var(--ac);color:#fff;text-decoration:none;font-weight:700;margin:0 0 28px}
h2{font-size:16px;margin:30px 0 10px}ul.l{list-style:none;padding:0;margin:0}ul.l li{border-bottom:1px solid var(--line)}
ul.l a{display:block;padding:12px 2px;color:inherit;text-decoration:none}ul.l b{display:block;font-size:15px}ul.l span{font-size:13px;color:var(--sub)}
.pr{margin:28px 0;padding:14px;border:1px solid var(--line);border-radius:12px;background:var(--card);font-size:14px}.pr small{color:var(--sub);font-size:11px;margin-right:6px}
.note{font-size:12px;color:var(--sub);margin-top:30px}.chips{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 18px}.chips a{font-size:13px;padding:6px 12px;border:1px solid var(--line);border-radius:99px;color:inherit;text-decoration:none}"""


def page(site, path, title, desc, body, canon, ld=None, lang="ja"):
    full = os.path.join(OUT, site, path.strip("/"), "index.html") if not path.endswith(".html") else os.path.join(OUT, site, path.strip("/"))
    os.makedirs(os.path.dirname(full), exist_ok=True)
    brand = {"oshi": ("推し活ノート", "https://oshi.townnote.app/"), "japan": ("Japan Open Today", "https://japan.townnote.app/")}[site]
    ldj = '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + "</script>" if ld else ""
    open(full, "w", encoding="utf-8").write(
        f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
        f"<meta name=\"robots\" content=\"noindex,nofollow\"><title>{E(title)}</title><meta name=\"description\" content=\"{E(desc)}\"><link rel=\"canonical\" href=\"{canon}\">"
        f'<meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}"><meta property="og:url" content="{canon}"><meta name="twitter:card" content="summary">'
        f"<style>{CSS}</style>{ldj}</head><body><div class=\"w\"><header><a href=\"/\">{brand[0]}</a><small>{'更新' if lang == 'ja' else 'Updated'} {TODAY:%Y/%m/%d}</small></header>{body}"
        f'<p class="note">{"公式の発表で確かめた事だけを書いています。行く前に必ず公式ページで最新の情報を見てください。" if lang == "ja" else "We only list what the official pages say. Always check the official page before you go."}</p></div></body></html>')
    return canon


def per(s):
    m = re.findall(r"(\d{4})/(\d{1,2})/(\d{1,2})", s)
    return [f"{y}-{int(a):02d}-{int(b):02d}" for y, a, b in m]


def oshi():
    base = "https://oshi.townnote.app"
    items = []
    for r in rows("oshi"):
        work, kind, venue, period, resv, perk, url = (r + [""] * 7)[:7]
        m = re.search(PREF, venue)
        pf = m.group(1) if m else "その他"
        shop = re.sub(r"\s+", " ", venue.replace(pf, " ")).strip(" ・")
        d = per(period)
        items.append(dict(id=sid(work, kind, venue), work=work, kind=kind, venue=venue, pf=pf, shop=shop, period=period, resv=unk(resv), perk=unk(perk), url=url, start=d[0] if d else "", end=d[-1] if len(d) > 1 else (d[0] if d else "")))
    items.sort(key=lambda x: (x["start"] or "9", x["work"]))
    urls = []
    for x in items:
        same = [y for y in items if y["work"] == x["work"] and y["id"] != x["id"]]
        near = [y for y in items if y["pf"] == x["pf"] and y["work"] != x["work"]][:8]
        title = f"{x['work']} {x['kind']}（{x['shop']}）｜期間 {x['period']}・予約と特典"
        desc = f"{x['work']}の{x['kind']}が{x['pf']}の{x['shop']}で{x['period']}。予約：{x['resv'] or '公式で確認'}。公式の発表をもとにまとめています。"
        dl = "".join(f"<dt>{k}</dt><dd>{E(v)}</dd>" for k, v in [("期間", x["period"]), ("会場", x["venue"]), ("予約", x["resv"] or "公式で確認"), ("特典", x["perk"] or "公式で確認")])
        li = lambda ys: '<ul class="l">' + "".join(f'<li><a href="/e/{y["id"]}/"><b>{E(y["work"])} {E(y["kind"])}</b><span>{E(y["pf"])} {E(y["shop"])}・{E(y["period"])}</span></a></li>' for y in ys) + "</ul>"
        body = (f'<span class="tag">{E(x["kind"])}・{E(x["pf"])}</span><h1>{E(x["work"])} {E(x["kind"])}<br><small style="font-size:16px;font-weight:400">{E(x["shop"])}</small></h1>'
                f'<p class="lead">{E(x["period"])}</p><dl>{dl}</dl><a class="btn" href="{E(x["url"])}" target="_blank" rel="noopener">公式の発表を見る</a>'
                + (f"<h2>{E(x['work'])}のほかの会場</h2>" + li(same) if same else "") + (f"<h2>{E(x['pf'])}のほかのコラボ・ポップアップ</h2>" + li(near) if near else "")
                + f'<div class="pr"><small>PR</small><a href="{rk(x["work"] + " グッズ")}" rel="sponsored noopener" target="_blank">{E(x["work"])}のグッズを楽天で見る</a></div>')
        ld = {"@context": "https://schema.org", "@type": "Event", "name": f"{x['work']} {x['kind']}", "startDate": x["start"], "endDate": x["end"], "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode",
              "location": {"@type": "Place", "name": x["shop"], "address": x["venue"]}, "url": x["url"]}
        urls.append(page("oshi", f"e/{x['id']}", title, desc, body, f"{base}/e/{x['id']}/", ld if x["start"] else None))
    # シール
    seal = []
    for r in rows("seal"):
        name, maker, shop, day, price, how, url = (r + [""] * 7)[:7]
        seal.append(dict(id=sid(name, shop, day), name=name, maker=maker, shop=shop, day=day, price=unk(price), how=unk(how), url=url))
    for x in seal:
        others = [y for y in seal if y["id"] != x["id"]]
        title = f"{x['name']}｜{x['shop']}の入荷日 {x['day']}・値段と買い方"
        desc = f"{x['name']}（{x['maker']}）が{x['shop']}に{x['day']}。{x['price']}。買い方：{x['how'] or '店の公式で確認'}。"
        dl = "".join(f"<dt>{k}</dt><dd>{E(v)}</dd>" for k, v in [("入荷・発売", x["day"]), ("お店", x["shop"]), ("メーカー", x["maker"]), ("値段", x["price"] or "公式で確認"), ("買い方", x["how"] or "公式で確認")])
        body = (f'<span class="tag">シールの入荷</span><h1>{E(x["name"])}</h1><p class="lead">{E(x["shop"])}・{E(x["day"])}</p><dl>{dl}</dl>'
                f'<a class="btn" href="{E(x["url"])}" target="_blank" rel="noopener">お店の公式ページを見る</a>'
                + '<h2>ほかのお店の入荷</h2><ul class="l">' + "".join(f'<li><a href="/seal/{y["id"]}/"><b>{E(y["name"])}</b><span>{E(y["shop"])}・{E(y["day"])}</span></a></li>' for y in others) + "</ul>"
                + f'<div class="pr"><small>PR</small><a href="{rk("ボンボンドロップシール")}" rel="sponsored noopener" target="_blank">ボンボンドロップシールを楽天で見る</a></div>')
        urls.append(page("oshi", f"seal/{x['id']}", title, desc, body, f"{base}/seal/{x['id']}/"))
    # 入口
    pfs = sorted({x["pf"] for x in items}, key=lambda p: -sum(1 for x in items if x["pf"] == p))
    up = [x for x in items if (x["end"] or "9") >= TODAY.isoformat()]
    body = ('<h1>コラボカフェ・ポップアップの予定</h1><p class="lead">全国のアニメ・キャラ・推しのコラボカフェとポップアップストアを、会場ごとに。予約の要不要と期間も1ページで。</p>'
            '<div class="chips">' + "".join(f'<a href="#{E(p)}">{E(p)}</a>' for p in pfs) + '<a href="/seal/">シールの入荷</a></div>'
            + "".join(f'<h2 id="{E(p)}">{E(p)}</h2><ul class="l">' + "".join(f'<li><a href="/e/{x["id"]}/"><b>{E(x["work"])} {E(x["kind"])}</b><span>{E(x["shop"])}・{E(x["period"])}</span></a></li>' for x in up if x["pf"] == p) + "</ul>" for p in pfs))
    urls.append(page("oshi", "", "推し活ノート｜コラボカフェ・ポップアップストアの予定（全国・会場ごと）", "全国のアニメ・キャラ・推しのコラボカフェとポップアップストアの予定を会場ごとに。期間・予約・特典を公式の発表から。", body, base + "/"))
    body = ('<h1>シールの入荷・発売日</h1><p class="lead">ボンボンドロップシールなど人気のシールが、どのお店にいつ入るか。お店の公式の発表だけを並べています。</p><ul class="l">'
            + "".join(f'<li><a href="/seal/{x["id"]}/"><b>{E(x["name"])}</b><span>{E(x["shop"])}・{E(x["day"])}</span></a></li>' for x in sorted(seal, key=lambda x: x["day"])) + "</ul>")
    urls.append(page("oshi", "seal", "シールの入荷日・発売日（お店ごと）｜推し活ノート", "ボンボンドロップシールなど人気シールのお店ごとの入荷日・発売日・値段・買い方。", body, base + "/seal/"))
    return urls


def japan():
    base = "https://japan.townnote.app"
    items = []
    for r in rows("en"):
        ja, en, hours, fee, closed, access, tip, url = (r + [""] * 8)[:8]
        items.append(dict(id=sid(ja), ja=ja, en=en, hours=unk(hours), fee=unk(fee), closed=unk(closed), access=unk(access), tip=unk(tip), url=url))
    urls = []
    for x in items:
        title = f"{x['en']} ({x['ja']}) — opening hours, tickets & closed days (winter 2026–27)"
        desc = f"{x['en']} in Japan: hours {x['hours'] or 'see official site'}; admission {x['fee'] or 'see official site'}; closed {x['closed'] or 'see official site'}."
        dl = "".join(f"<dt>{k}</dt><dd>{E(v)}</dd>" for k, v in [("Hours", x["hours"] or "Check the official page"), ("Admission", x["fee"] or "Check the official page"), ("Closed", x["closed"] or "Check the official page"), ("Access", x["access"] or "Check the official page"), ("Tip", x["tip"])] if v)
        others = [y for y in items if y["id"] != x["id"]]
        body = (f'<span class="tag">Kyoto · Nara · Osaka</span><h1>{E(x["en"])}<br><small style="font-size:16px;font-weight:400">{E(x["ja"])}</small></h1><dl>{dl}</dl>'
                f'<a class="btn" href="{E(x["url"])}" target="_blank" rel="noopener">Official page</a><h2>More places</h2><ul class="l">'
                + "".join(f'<li><a href="/p/{y["id"]}/"><b>{E(y["en"])}</b><span>{E(y["hours"][:60])}</span></a></li>' for y in others) + "</ul>")
        ld = {"@context": "https://schema.org", "@type": "TouristAttraction", "name": x["en"], "alternateName": x["ja"], "url": x["url"]}
        urls.append(page("japan", f"p/{x['id']}", title, desc, body, f"{base}/p/{x['id']}/", ld, lang="en"))
    body = ('<h1>Is it open today?</h1><p class="lead">Winter opening hours, tickets and closed days for temples, shrines and sights in Kyoto, Nara and Osaka — checked against the official pages.</p><ul class="l">'
            + "".join(f'<li><a href="/p/{x["id"]}/"><b>{E(x["en"])}</b><span>{E(x["hours"][:70])}</span></a></li>' for x in items) + "</ul>")
    urls.append(page("japan", "", "Japan Open Today — winter hours & closed days in Kyoto, Nara, Osaka", "Is it open today? Winter opening hours, tickets and closed days for temples and sights in Kyoto, Nara and Osaka, from the official pages.", body, base + "/", lang="en"))
    return urls


if __name__ == "__main__":
    import shutil
    shutil.rmtree(OUT, ignore_errors=True)
    for site, fn in (("oshi", oshi), ("japan", japan)):
        us = fn()
        sm = '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(f"<url><loc>{u}</loc><lastmod>{TODAY}</lastmod></url>" for u in us) + "</urlset>"
        open(os.path.join(OUT, site, "sitemap.xml"), "w").write(sm)
        open(os.path.join(OUT, site, "robots.txt"), "w").write("User-agent: *\nDisallow: /\n")  # 11/30 owner「本番じゃないよな？」→ 仕上げてOKが出るまで見本（検索に載せない）
        print(site, len(us), "ページ")

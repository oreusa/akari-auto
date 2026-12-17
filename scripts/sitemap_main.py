# 強いページだけのサイトマップ（11/12）。全部入りの sitemap.xml はそのまま残す。
# 似た形で数の多いページ（街・実家・スポット1件ずつ）を外し、入口・まとめ・市の補助・ランキングを先に Google へ見せる。
# 使い方: python3 tools/seo/sitemap_main.py <sitemap.xml> <出力> [外す頭 ...]
import re, sys
src, out = sys.argv[1], sys.argv[2]
skip = tuple(sys.argv[3:]) or ("machi/", "jikka/", "o/")
s = open(src, encoding="utf-8").read()
urls = re.findall(r"<url>.*?</url>", s, flags=re.S)
def path(u):
    m = re.search(r"<loc>https?://[^/]+/([^<]*)</loc>", u)
    return m.group(1) if m else ""
keep = [u for u in urls if path(u) in skip or not path(u).startswith(skip)]  # まとめの入口（machi/ など）は残す
# 12/13 Google が読む量が週1枚まで絞られている → 開店の1店は「14日前に開いた〜60日先に開く」店だけを強いページに（古い開店は sitemap.xml の全部入りにだけ残す）
import datetime as _dt
_t = _dt.datetime.now(_dt.timezone(_dt.timedelta(hours=9))).date()
def _near(u):
    m = re.match(r"kaiten/(\d{8})-", path(u))
    if not m: return True
    try: d = _dt.datetime.strptime(m.group(1), "%Y%m%d").date()
    except ValueError: return True
    return -14 <= (d - _t).days <= 60
keep = [u for u in keep if _near(u)]
# 並び：入口 → ランキング → 市の補助 → そのほか
def rank(u):
    p = path(u)
    return 0 if p == "" else 1 if "ranking" in p else 2 if p.startswith("kaitai") else 3
keep.sort(key=rank)
# 12/17 月（夜の提案808・関西 #2264 と同じ考え）：関東の lastmod は毎回きょう＝Google が日付を信じない。
#   ページの中身の指紋（日付の印を除く）を前回の公開分 sitemap-dates.json と比べ、変わった日だけ進める。
#   site/ はリポジトリに残らないので、前回の表は公開中のサイトから読む（読めなければ今回の日付で始める）。
import os, json, hashlib, urllib.request
_site = os.path.dirname(os.path.abspath(src))
_base = os.environ.get("LIFE_BASE", "https://kanto.townnote.app").rstrip("/")
try:
    _db = json.loads(urllib.request.urlopen(_base + "/sitemap-dates.json", timeout=15).read().decode())
except Exception:
    _db = {}
def _fp(p):
    for c in ([os.path.join(_site, "index.html")] if p == "" else [os.path.join(_site, p.rstrip("/") + ".html"), os.path.join(_site, p.rstrip("/"), "index.html")]):
        if os.path.exists(c):
            h = open(c, encoding="utf-8", errors="ignore").read()
            h = re.sub(r'<meta property="article:modified_time"[^>]*>|"dateModified":\s*"[^"]*"|\d{4}年\d{1,2}月\d{1,2}日\s*更新|<script>\(function\(\)\{.*?sendBeacon.*?</script>', "", h, flags=re.S)
            return hashlib.sha1(h.encode()).hexdigest()[:16]
    return None
_today = _t.isoformat(); _new = dict(_db); _moved = 0
def _lm(u):
    global _moved
    p = path(u); h = _fp(p)
    if h is None: return u
    old = _db.get(p)
    if not old or old[0] != h:
        _new[p] = [h, _today]; _moved += 1
    else:
        _new[p] = old
    d = _new[p][1]
    return re.sub(r"<lastmod>[^<]*</lastmod>", f"<lastmod>{d}</lastmod>", u) if "<lastmod>" in u else u.replace("</loc>", f"</loc><lastmod>{d}</lastmod>", 1)
keep = [_lm(u) for u in keep]
try:
    json.dump(_new, open(os.path.join(_site, "sitemap-dates.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
except Exception:
    pass
print("sitemap-main lastmod: 前回の表", len(_db), "件・きょう変わった", _moved)
open(out, "w", encoding="utf-8").write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(keep) + "\n</urlset>\n")
print("sitemap-main:", len(keep), "/", len(urls))

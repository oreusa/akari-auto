"""サイトマップの更新日（lastmod）を、本当に中身が変わった日にする（12/24。関西の tools/sitemap_dates.py と同じ考え）。
前は1,488枚が毎日ぜんぶ「今日」で、Google が更新日を信じられない形だった。
前の指紋は、いま出ている本番の /assets/sitemap-hi.json から読み、新しい指紋と日付を site/assets/ に書く（公開と一緒に出る）。
初めて見るページの日付は分からないので書かない（うその日付を書かない）。前からあるページの後から増えた物は「今日」。
使い方：python3 scripts/sitemap_hi.py <site> <ホスト>　（usuku_kisetsu.py の最後から呼ばれる）"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sitemap_naka import shimon

R, HOST = sys.argv[1], sys.argv[2]
TODAY = (datetime.now(timezone.utc) + timedelta(hours=9)).strftime("%Y-%m-%d")
NAME = "assets/sitemap-hi.json"


def mae():
    """本番に出ている前の記録。まだ無ければ {}（404）、読めない時は None"""
    for i in range(3):
        try:
            q = urllib.request.Request(f"https://{HOST}/{NAME}?t={int(time.time())}", headers={"User-Agent": "Mozilla/5.0"})
            return json.loads(urllib.request.urlopen(q, timeout=20).read())
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return {}
        except Exception:
            pass
        time.sleep(3)
    return None


def fairu(path):
    for f in ([f"{path}.html", f"{path}/index.html"] if path else ["index.html"]):
        p = os.path.join(R, f.replace(".html.html", ".html"))
        if os.path.isfile(p):
            return p


old = mae()
if old is None:
    print("!! 更新日：本番の前の記録が読めない → 今回は更新日を書かない")
new, n = {}, {"今日": 0, "前の日": 0, "まだ分からない": 0}


def hi(path):
    if path in new:
        return new[path][1]
    p = fairu(path)
    if not p:
        return ""
    h = shimon(open(p, encoding="utf-8", errors="ignore").read())
    if not old:
        d = ""
    elif path in old and old[path][0] == h:
        d = old[path][1]
    else:
        d = TODAY
    new[path] = [h, d]
    n["今日" if d == TODAY else "前の日" if d else "まだ分からない"] += 1
    return d


def naosu(m):
    path = re.sub(r"^https?://[^/]+/?", "", m.group(1))
    d = hi(path)
    x = re.sub(r"\s*<lastmod>[^<]*</lastmod>", "", m.group(0))
    return x.replace("</loc>", f"</loc><lastmod>{d}</lastmod>", 1) if d else x


for f in sorted(os.listdir(R)):
    if re.fullmatch(r"sitemap[\w-]*\.xml", f):
        p = os.path.join(R, f)
        s = open(p, encoding="utf-8").read()
        if "<urlset" in s:
            open(p, "w", encoding="utf-8").write(re.sub(r"<url>\s*<loc>([^<]+)</loc>.*?</url>", naosu, s, flags=re.S))
os.makedirs(os.path.join(R, "assets"), exist_ok=True)
json.dump(new, open(os.path.join(R, NAME), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print("更新日：", "・".join(f"{k} {v}枚" for k, v in n.items()))

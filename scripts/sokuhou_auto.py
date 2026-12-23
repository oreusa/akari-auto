# 関東：開店の速報を機械で出す（関西 usagi tools/book/sokuhou_auto.py と同じ考え・12/13 基本スレッドの頼み・オーナー「なるべく頼む」：開店の1店ページが新しく出たら1時間以内に X・Threads へ）。
# book.yml（30分〜2時間おき）で予約の前に動く。data/kaiten.json の開店で、
#   ・この2日に足された（added）・開店がきょう〜14日以内・1店ページ site/kaiten/<slug>.html がある
#   ・この7日の schedule/*.json に同じ店名が無い・まだ機械で出していない（state/sokuhou_auto.json）
# を1本だけ選び、きょうの schedule/D.json の posts に「開店速報」として足す（絵は card_head から photo_auto.py が作る）（文は kansai.json の公式の事実だけで組む）。
# 1時間に1本・1日6本（12/14 から3→6）・07:30〜21:30・ほかの X と Threads の枠の前後20分はあける（dasu.md ②）。
# 選ぶ順：大きな施設・駅（モール・駅ビル・百貨店）→ 開店が近い順（基本スレッド：大きな店・14日以内が先）。
# 絵は card_head から photo_auto.py が作る。
# 使い方：python3 tools/book/sokuhou_auto.py [--need] [--dry] [--now 2026-12-13T10:00]
import hashlib, json, os, re, sys
from datetime import datetime, timedelta, timezone

if __name__ == "__main__":  # 予約の前に main の最新を取り込む（二重の起動の時、前の回の記録を見るため）
    from saishin import saishin
    saishin()
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JST = timezone(timedelta(hours=9))
SITE = "https://kanto.townnote.app/kaiten/"
WD = "月火水木金土日"
BIG = re.compile(r"イオン|ららぽーと|ルミネ|アトレ|ペリエ|エキュート|グランスタ|渋谷|新宿|池袋|銀座|丸の内|東京駅|ミッドタウン|ヒルズ|パルコ|高島屋|三越|伊勢丹|大丸|西武|東武|そごう|モール|駅|アウトレット|テラス|マルイ")
FOOD = re.compile(r"食堂|カフェ|ラーメン|らーめん|焼肉|寿司|鮨|ベーカリー|パン|レストラン|キッチン|ダイニング|そば|うどん|チキン|バーガー|スイーツ|ケーキ|居酒屋|酒場|イタリアン|中華|カレー|定食|珈琲|コーヒー|ピザ|餃子|とんかつ|焼鳥|ハンバーグ|喫茶")
SLOP = re.compile(r"魅力満載|魅力たっぷり|話題の|必見|楽しめます|ぜひ|いかがでしょうか|いかがでしたか|大人気|行列必至|絶景|￥")
# 店名に関西の外の地名が入る・場所が市の名前だけ → 出さない（dasu.md 12/11 18:40 の決まり。12/13 上海の店が 大阪 で入っていた）
SOTO = re.compile(r"上海|北京|台北|台湾|香港|ソウル|韓国|シンガポール|バンコク|ニューヨーク|パリ|ロンドン|大阪|梅田|難波|なんば|京都|神戸|名古屋|福岡|博多|札幌|仙台|広島|岡山|金沢|静岡|沖縄|那覇")
# 12/14 基本スレッド：買取の小さな新店（おたからや等）は速報にしない
KAITORI = re.compile(r"おたからや|買取|大吉|なんぼや|ブランドオフ|銀蔵|エコリング|ゴールドプラザ")
PREF = {"東京", "神奈川", "埼玉", "千葉", "茨城", "栃木", "群馬"}
STATE = os.path.join(R, "state", "sokuhou_auto.json")



def live_page(s):
    """本番 https://kanto.townnote.app/kaiten/<slug> が 200 で開くか（届かない時は出さない側に倒す）"""
    import urllib.request
    try:
        req = urllib.request.Request(f"https://kanto.townnote.app/kaiten/{s}", method="GET",
                                     headers={"User-Agent": "townnote-sokuhou-check"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status == 200
    except Exception:
        return False

def load(p, d):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return d


def slug(x):
    if x.get("slug"):  # 12/24 アドレスを固定した店（kaiten.py slug() と同じ）
        return x["slug"]
    return x["d"].replace("-", "") + "-" + hashlib.sha1((x["n"] + "|" + x["u"]).encode()).hexdigest()[:6]


def mins(hhmm):
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def hhmm(m):
    return f"{m // 60:02d}:{m % 60:02d}"


def area(pl):
    """住所から X の頭の「市・町」を作る（例：豊中市本町1-13 → 豊中・本町）。施設名だけの時は施設名。"""
    s = re.sub(r"^(東京都|神奈川県|埼玉県|千葉県|茨城県|栃木県|群馬県)\s*", "", pl or "")
    m = re.match(r"(.+?[市区])(.+?区)?(.+?(町|丁目|通|条))?", s)
    if not m or re.match(r".+?市役所", s):  # 「京都市役所…」を「京都・役所…」と切っていた（12/22）
        return (s.split()[0] if s.split() else "")[:14]
    city = m.group(1)
    if city in ("横浜市", "川崎市", "相模原市", "さいたま市", "千葉市") and m.group(2):
        city = m.group(2)
    city = re.sub(r"市$", "", city) if not city.endswith("区") else city
    town = re.sub(r"[0-9０-９\-－丁目]+.*$", "", (m.group(3) or ""))
    return f"{city}・{town}" if town else city


def md(d):
    t = datetime.strptime(d, "%Y-%m-%d")
    return f"{t.month}/{t.day}（{WD[t.weekday()]}）", f"{t.month}月{t.day}日（{WD[t.weekday()]}）"


def recent_names(today):
    out = ""
    for i in range(0, 8):
        d = (today - timedelta(days=i)).strftime("%Y-%m-%d")
        for r in load(os.path.join(R, "schedule", f"{d}.json"), {}).get("posts", []):
            out += json.dumps(r.get("x") or [], ensure_ascii=False) + json.dumps(r.get("threads") or [], ensure_ascii=False) + (r.get("name") or "")
    return out


def pick(now, posts, sent):
    today = now.date()
    items = load(os.path.join(R, "data", "kaiten.json"), {}).get("items", [])
    seen = recent_names(today)
    cands = []
    for x in items:
        if x.get("k") != "open" or not x.get("n") or not x.get("u") or not x.get("d") or x.get("fuzzy"):
            continue
        if KAITORI.search(x["n"]):
            continue
        # 12/16 基本スレッド：「リニューアル」だけの発表は kaiten.py が1店ページを作らない（site/kaiten に古い出力が残っていても本番は404）→ 速報にしない
        _pt = re.sub(r"\s", "", x.get("pt") or "")
        if "リニューアル" in _pt and not re.search(r"オープン|開店|出店|開業|OPEN", _pt):
            continue
        # 12/14 夜：調べた人が「新店に含めない」「改装再開」と書いた行・住所が「県」などの切れ端で始まる行は出さない（関東 まいばすけっと青葉台 が「県横浜」で出た）
        if re.search(r"含めない|改装再開|リニューアル再開|移転のみ|要確認", (x.get("pl") or "") + (x.get("pt") or "") + (x.get("note") or "")):
            continue
        if re.match(r"^[県府都道]", x.get("pl") or ""):
            continue
        # 12/17 オーナー「この間違いはダメだろ」：鶏笑 秦野渋沢店は同じ住所に前から店があった再オープンだった（発表は「オープン」だけ）。
        # 再オープン・移転の印がある行は出さない。チェーンの「〇〇店」は、夜の開店確認（kaiten_kakunin）で shinki が付いた行だけ出す。
        if x.get("sub") == "再" or x.get("mae") or re.search(r"再オープン|移転|建て替え|建替", (x.get("pt") or "") + (x.get("note") or "")):
            continue
        if re.search(r"店$", re.sub(r"[\s）)]+$", "", x["n"])) and x.get("shinki") != "新規":
            continue
        if x.get("p") not in PREF or SOTO.search(x["n"] + (x.get("pl") or "")):
            continue
        plc = re.sub(r"^(東京都|神奈川県|埼玉県|千葉県|茨城県|栃木県|群馬県)\s*", "", x.get("pl") or "")
        if len(plc) < 6 or re.fullmatch(r".{1,5}[市町村区]", plc):
            continue
        try:
            dd = datetime.strptime(x["d"], "%Y-%m-%d").date()
            ad = datetime.strptime(x.get("added", "2000-01-01"), "%Y-%m-%d").date()
        except Exception:
            continue
        # 12/14 基本スレッド（Google にほぼ載らない→1店ページへ X・Threads から送る）：12/15〜1/5 に開く店は足された日を問わない
        hot = "2026-12-15" <= x["d"] <= "2027-01-05"
        if not (0 <= (dd - today).days <= 14) or ((today - ad).days > 2 and not hot):
            continue
        s = slug(x)
        if s in sent or not os.path.exists(os.path.join(R, "site", "kaiten", s + ".html")):
            continue
        # 12/19 投稿スレッド：site/kaiten に古いファイルが残っていても本番は404のことがある（18:40 大空間の平屋展示場・yep's と同じ形）
        # → 本番の1店ページが開くか（200）で見る。開かない店は速報にしない
        if not live_page(s):
            print(f"本番に1店ページが無いので出さない：/kaiten/{s}")
            continue
        if "/kaiten/" + s in seen or x["n"] in seen or x["n"].split()[0] in seen:
            continue
        if SLOP.search(x["n"] + (x.get("pt") or "")):
            continue
        big = 1 if BIG.search(x["n"] + (x.get("pl") or "")) else 0
        cands.append((-big, (dd - today).days, x["n"], x))
    cands.sort(key=lambda c: c[:3])
    return cands[0][3] if cands else None


def free_time(now, posts):
    start = max(mins("07:30"), now.hour * 60 + now.minute + 15)
    start = (start + 4) // 5 * 5
    taken = [mins(r["slot"]) for r in posts if re.match(r"^\d\d:\d\d$", r.get("slot") or "")]
    t = start
    while t <= mins("21:30"):
        if all(abs(t - u) >= 20 for u in taken):
            return t
        t += 5
    return None


def totonoe(pl, pt):
    """場所と一言を投稿の文に使える形に直す。12/21「大阪市・【針中野駅から徒歩1分に…」「の好立地。」が出た"""
    pl = re.sub(r"[【】\[\]■◆●★☆]", "", pl or "").strip()
    pl = re.sub(r"^((?:大阪|京都|神戸|堺)市)・(?=\S+駅)", r"\1 ", pl)
    pt = re.sub(r"[【】■◆●★☆]", "", pt or "").strip()
    pt = "・".join(w for w in pt.split("・") if not re.search(r"新店予定|出店予定|オープン予定", w))
    if re.match(r"^(の|を|が|に|は|で|と|へ|も|や|から|まで|して|した|、|，|・|）|\))(?!もの|んぶ)", pt):
        pt = ""  # 文の途中から切れた一言は使わない
    return pl, pt


def texts(x, n_slot, mmdd):
    md_s, md_l = md(x["d"])
    today_open = x["d"] == datetime.now(JST).strftime("%Y-%m-%d")
    pl = (x.get("pl") or "").strip()
    pt = re.sub(r"\s+", " ", (x.get("pt") or "").strip()).replace("！", "。").replace("!", "。")
    pt = pt.split("。")[0].strip()
    pl, pt = totonoe(pl, pt)
    if len(pt) > 40 or x["n"] in pt or "「" in pt:
        pt = ""  # 発表の題をそのまま使うと長い・店名の繰り返しになる → 書かない（事実は返信のリンク先にある）
    tm = (x.get("tm") or "").strip()
    raw = x["n"] + (x.get("pt") or "")
    verb = "リニューアルオープン" if re.search(r"リニューアル|新装", raw) else "オープン"
    q = "開いたら、何を頼んでみたいですか？" if FOOD.search(x["n"] + pt) else "開いたら、行ってみたいですか？"
    a = area(pl)
    city_tag = re.sub(r"[・\s].*$", "", a)
    if city_tag.endswith(("区", "市役所")) or not city_tag:
        city_tag = x["p"]
    when = "きょう" + md_s if today_open else md_s
    xl = [f"{a}に「{x['n']}」が{when}{verb}"]
    if pt and pt != x["n"]:
        xl.append(pt[:46])
    if tm:
        xl.append(tm)
    xl += [q, f"#{city_tag}"]
    th = [xl[0]]  # 関東の門（check.py）：X と Threads の1行目は同じ
    if pt and pt != x["n"]:
        th.append(pt + "。")
    if tm:
        th.append(f"時間は{tm}です。")
    th.append(q)
    src_name = x["n"]
    x_thread = [f"{src_name}のお知らせです（{mmdd[:2].lstrip('0')}/{mmdd[2:].lstrip('0')}時点）\n{x['u']}\n\n場所・日にち・時間は：{SITE}{slug(x)}?f=x-sokuhou-{mmdd}s{n_slot}"]
    th_thread = [f"{src_name}のお知らせです（{mmdd[:2].lstrip('0')}/{mmdd[2:].lstrip('0')}時点）\n{x['u']}\n\n場所と時間は\n{SITE}{slug(x)}?f=th-dekiru-{mmdd}s{n_slot}"]
    return "\n".join(xl), x_thread, "\n".join(th), th_thread


def main(argv):
    now = datetime.now(JST)
    if "--now" in argv:
        now = datetime.strptime(argv[argv.index("--now") + 1], "%Y-%m-%dT%H:%M").replace(tzinfo=JST)
    D = now.strftime("%Y-%m-%d")
    p = os.path.join(R, "schedule", f"{D}.json")
    doc = load(p, None)
    posts = (doc or {}).get("posts")
    state = load(STATE, {})
    why = None
    nowm = now.hour * 60 + now.minute
    mine = [r for r in (posts or []) if r.get("series") == "開店速報"]
    if posts is None:
        why = "きょうの予定表がまだ無い"
    elif not (mins("07:15") <= nowm <= mins("21:10")):
        why = "07:30〜21:30 の外"
    elif len(mine) >= 6:
        why = "きょうの速報6本は使い切った"
    else:
        for r in mine:
            if abs(mins(r["slot"]) - nowm) < 60:
                why = f"1時間に1本（{r['slot']}）"
    x = None if why else pick(now, posts, state)
    if not why and not x:
        why = "出す新しい開店なし"
    if why:
        print("速報なし：" + why)
        if "--need" in argv:
            print("no")
        return 0
    if "--need" in argv:
        print("yes")
        return 0
    t = free_time(now, posts)
    if t is None:
        print("速報なし：空いた時刻が無い")
        return 0
    n_slot = str(len(mine) + 1)
    mmdd = now.strftime("%m%d")
    x_text, x_thread, th_text, th_thread = texts(x, n_slot, mmdd)
    if SLOP.search(x_text + th_text):
        print("速報なし：機械っぽい言葉")
        return 0
    if "--dry" in argv:
        print(hhmm(t), "\n" + x_text, "\n", x_thread, "\n" + th_text, "\n", th_thread)
        return 0
    nm = x["n"]
    a, _, b = nm.partition(" ")
    head = (a + "<br><em>" + b + "</em>") if b and len(a) <= 16 else nm
    posts.append({"slot": hhmm(t), "topic": x["p"], "place": "-", "series": "開店速報", "name": nm, "start": x["d"],
                  "card_head": head, "x": [x_text] + x_thread, "threads": [th_text] + th_thread})
    posts.sort(key=lambda r: r.get("slot") or "")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    state[slug(x)] = {"day": D, "slot": hhmm(t), "n": nm}
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=1)
    print(f"速報を足した：{hhmm(t)} {nm}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

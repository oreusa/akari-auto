"""投稿の表紙（GLOW の形・post_news2.js）に渡す中身を、予定表の1枠から作る。photo_auto.py が使う。

12/27 owner「hpとSNSもだけど、改善点ありそう？」で見つけた穴：関東の自動の表紙だけ前の空の形のままで、
題が「東京」だけ・始まる日に「まで」・「31.2円」が「31/2円」になっていた。
ここでは予定表の name / place / start / ends だけから日付の言葉を決め、本文に出てこない日付は絵に出さない。
"""
import json
import os
import re
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEEKDAY = "月火水木金土日"
MAX_HEAD = 13      # 見出し1行の字数（全角）
MAX_FACT = 21      # 事実の箱1つの字数（全角）
SHOP_SERIES = ("できる・開く", "開店速報")


def load(rel, default):
    try:
        with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def width(text):
    """全角を1、半角を0.55として数える"""
    return sum(0.55 if ord(c) < 0x2000 else 1 for c in text)


def texts_of(post):
    return "\n".join((post.get("threads") or []) + (post.get("x") or []))


def split_words(text):
    """見出しを折ってよい所で分ける（かっこ・空白・「・」・字の種類の変わり目）"""
    def kind(c):
        if re.match(r"[ァ-ヶー]", c):
            return "kana"
        if re.match(r"[A-Za-z0-9.,'’&!?×+-]", c):
            return "latin"
        if re.match(r"[ぁ-ん]", c):
            return "hira"
        return "kanji"

    words, cur = [], ""
    for i, c in enumerate(text):
        prev = text[i - 1] if i else ""
        if cur and (
            prev in " 　・、。！？」』）)】"
            or c in "「『（(【 　"
            or (kind(prev) != kind(c) and kind(c) != "hira" and c not in "・、。！？」』）)】ー々"
                and prev not in "「『（(【")
        ):
            words.append(cur)
            cur = ""
        cur += c
    return words + [cur] if cur else words


def wrap(text, limit=MAX_HEAD, lines=3):
    out = [""]
    for w in split_words(text.strip()):
        if out[-1] and width((out[-1] + w).strip()) > limit:
            out.append("")
        out[-1] += w
    out = [o.strip(" 　") for o in out if o.strip(" 　")]
    return out if len(out) <= lines and all(width(o) <= limit + 3 for o in out) else []


def head_of(post):
    if post.get("card_head"):
        return post["card_head"]
    name, place = post.get("name") or "", post.get("place") or ""
    short = re.sub(r"[（(][^）)]*[）)]", "", name).strip()
    if place and place != "-" and short.startswith(place) and len(short) - len(place) >= 4:
        short = short[len(place):].strip(" 　・")
    for limit in (MAX_HEAD, 16, 18):
        lines = wrap(short, limit)
        if lines:
            return "<em>" + lines[0] + "</em>" + "".join("<br>" + ln for ln in lines[1:])
    return ""


def parse_day(value):
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def said(d, text):
    """その日付が本文に書いてあるか（書いていない日付は絵に出さない）"""
    return bool(d) and bool(re.search(rf"(?<!\d){d.month}/{d.day}(?!\d)", text))


def when(post, day):
    """(札の英字, 札の日本語, 大きい日付, 日付の後ろの言葉)"""
    text = texts_of(post)
    first = ((post.get("threads") or post.get("x") or [""])[0].split("\n") or [""])[0]
    today = date.fromisoformat(day)
    start, end = parse_day(post.get("start")), parse_day(post.get("ends"))
    if not end:  # ends が無い枠は、1行目の「M/D（曜）まで」を終わりの日にする
        m = re.findall(r"(\d{1,2})/(\d{1,2})(?:（[^）]*）)?まで", first)
        if m and not re.search(r"休み|休業", first):
            month, dom = map(int, m[-1])
            end = parse_day(f"{today.year + (month < today.month)}-{month:02d}-{dom:02d}")
    closing = re.search(r"閉店|閉館(?!後)|閉園(?!後)|休館前|営業終了|営業を終え|営業は|見納め|閉じます|で終わります", first)
    shop = post.get("series") in SHOP_SERIES or (
        not end and re.search(r"オープン|開店|開業|開きま|開き直|できます|できました|戻ってき|townnote\.app/kaiten/", first + text))

    def md(d):
        return f"{d.month}/{d.day}"

    def wd(d):
        return f"（{WEEKDAY[d.weekday()]}）"

    if closing:
        last = end or start
        ok = last and re.search(rf"(?<!\d){last.month}/{last.day}(?!\d)[^\n]{{0,8}}(?:まで|閉店|閉館|最後|休館前|で営業|で終わ|）で)", text)
        return ("LAST DAY", "きょうまで" if ok and last == today else "もうすぐ終わり",
                md(last) if ok else "", wd(last) + "まで" if ok else "")
    if start and start >= today:
        word = "オープン" if shop else "から"
        tag = "NEW OPEN" if shop else "EVENT"
        if start == today:
            return tag, "きょう" + word, md(start) if said(start, text) else "", wd(start) + word
        return tag, "あす" + word if (start - today).days == 1 else "これから", md(start) if said(start, text) else "", wd(start) + word
    if end and end >= today:
        if end == today:
            return "LAST DAY", "きょうまで", md(end) if said(end, text) else "", wd(end) + "まで"
        return "EVENT", "開催中" if said(end, text) else str(post.get("topic") or ""), md(end) if said(end, text) else "", wd(end) + "まで"
    if start and shop and said(start, text):
        return "NEW OPEN", "開いたばかり", md(start), wd(start) + "オープン"
    return ("NEW OPEN" if shop else "EVENT"), str(post.get("topic") or ""), "", ""


def fact_lines(post, limit):
    """X の文の2行目から後ろで、日付のくり返しではない短い事実。[見出し, 中身] で返す"""
    out = []
    for ln in (post.get("x") or [""])[0].split("\n")[1:]:
        ln = ln.strip()
        if (len(ln) < 4 or width(ln) > MAX_FACT or ln.startswith(("#", "http", "PR", "場所は"))
                or re.search(r"[？?もにがを]$|まで$|から$|^\d{1,2}/\d{1,2}|オープン$|発表|より）", ln)):
            continue
        label = "時間" if re.match(r"\d{1,2}[:時]", ln) else "料金" if re.search(r"無料|\d円", ln) else "メモ"
        if label not in [o[0] for o in out] or label == "メモ":
            out.append([label, ln])
    return out[:limit]


def hp_photo(post):
    """HP で使っている会場の写真。data/post_photo.json に目で見て選んだ会場だけ"""
    place = post.get("place") or ""
    row = load("data/venue_photos.json", {}).get(place)
    if not row or place not in load("data/post_photo.json", {}).get("items", []):
        return None
    rel = os.path.join("site", "assets", "ph", row.get("img", ""))
    if not row.get("cr") or not os.path.exists(os.path.join(ROOT, rel)):
        return None
    return {"im": rel, "cr": row["cr"], "k": "会場の写真"}


def shop_address(post):
    name = re.sub(r"\W", "", post.get("name") or "").lower()
    if len(name) < 3:
        return None
    for row in load("data/kaiten.json", {}).get("items") or []:
        if re.sub(r"\W", "", row.get("n") or "").lower() == name and row.get("pl"):
            return row["pl"]
    return None


def locate(address):
    """国土地理院の住所検索。番地まで引けない・外につながらない時は None（地図なしの形になる）"""
    if not address or not re.search(r"\d", address):
        return None
    import post_geo
    try:
        hit = post_geo.look(address, {})
    except (OSError, ValueError, KeyError):
        return None
    if not hit or not re.search(r"[0-9０-９一二三四五六七八九十]", hit[2]):
        return None
    return hit[:2]


def source_of(post):
    """返信の1行目「〇〇のお知らせです（12/27時点）」から出典を作る"""
    for part in ((post.get("threads") or [])[1:2] + (post.get("x") or [])[1:2]):
        m = re.match(r"(.+?)(?:の)?(?:お知らせ|ページ|発表|表|一覧)?です（(\d{1,2}/\d{1,2})時点）", part.split("\n")[0])
        if m:
            name = re.sub(r"の(?:お知らせ|ページ|発表)$", "", m.group(1)).split("「")[0].strip()
            return f"出典：{name}（{m.group(2)}時点）" if 2 <= width(name) <= 16 else f"出典：公式（{m.group(2)}時点）"
    return ""


def number_spec(post, base):
    """路線の順位・家・くらべた話：絵の見出しの中の数字を大きく。順位は本文の1〜3位を棒に"""
    head = post.get("card_head") or ""
    if not head:
        first = ((post.get("threads") or [""])[0].split("\n") or [""])[0].rstrip("。")
        lines = wrap(first, 15)
        if not lines:
            return None
        head = "<br>".join(lines)
    plain = re.sub(r"<[^>]+>", " ", head)
    text = (post.get("threads") or [""])[0]
    num = r"([+＋−-]?\d[\d,]*(?:\.\d+)?)(%s)"
    money, other = num % "%|％|万円|円", num % "人|か所|件|倍"
    first = text.split("\n")[0]
    m = re.search(money, plain) or re.search(other, plain) or re.search(money, first) or re.search(other, first)
    spec = dict(base, nw="data", head=head)
    if m:
        spec.update(big=m.group(1).replace("＋", "+"), unit=m.group(2).replace("％", "%"))
    if str(post.get("series", "")).startswith("路線") and m:
        rows = [(1, w, v) for w, v in re.findall(r"上がったのは、?([^、。の]{2,8}?)の([+−-]\d[\d.]*%)", text)[:1]]
        rows += [(int(n), w, v) for n, w, v in re.findall(r"([23])位は?、?([^、。の]{2,8}?)の([+−-]\d[\d.]*%)", text)]
        rows += [(3, w, v) for w, v in re.findall(r"3位は?、?([^、。の]{2,8}?)の([+−-]\d[\d.]*%)", text)
                 if not any(r[0] == 3 for r in rows)]
        if len(rows) >= 2 and rows[0][0] == 1:
            spec["rows"] = [[f"{n}位 {w}", v] + ([1] if n == 1 else []) for n, w, v in rows[:3]]
    if not spec.get("rows"):
        spec["kv"] = fact_lines(post, 3)
    return spec


def build(post, day, slot):
    """post_news2.js に順に試させる spec の並び（先頭ほど良い形）"""
    base = {"name": f"auto-{day[5:].replace('-', '')}-{slot.replace(':', '')}", "src": source_of(post)}
    series = str(post.get("series") or "")
    if not post.get("name"):
        home = series.startswith(("路線", "実家", "家の道"))
        base.update(tag="DATA" if series.startswith("路線") else "HOME" if home else "NOTE",
                    tagjp=str(post.get("topic") or ""), go="家と土地" if home else "おかいもの" if "くらべ" in series else "おでかけ",
                    kind="data" if series.startswith("路線") else "ie" if home else "data")
        spec = number_spec(post, base)
        return [spec] if spec else []

    head = head_of(post)
    if not head:
        return []
    tag, tagjp, big, unit = when(post, day)
    shop = tag == "NEW OPEN"
    place = "" if post.get("place") in (None, "-") else str(post["place"])
    plain_head = re.sub(r"<[^>]+>", "", head)
    facts = []
    town = re.match(r"(?:東京都|.{2,3}県)?(.+?[市区町村](?:.+?区(?!画))?)", shop_address(post) or "") if shop else None
    if place and width(place) <= MAX_FACT and place not in plain_head and place != post.get("name"):
        facts.append(["場所", place])
    elif town and width(town.group(1)) <= 9:
        facts.append(["場所", town.group(1)])
    elif post.get("topic"):
        facts.append(["場所", str(post["topic"])])
    start, end = parse_day(post.get("start")), parse_day(post.get("ends"))
    if start and end and end > start and start.isoformat() >= day and said(start, texts_of(post)) and said(end, texts_of(post)):
        facts.append(["期間", f"{start.month}/{start.day}〜{end.month}/{end.day}"])
    if not big:
        unit = ""
    extra = fact_lines(post, 2)
    common = dict(base, kind="open" if shop else "event", tag=tag, tagjp=tagjp, head=head, go="開店閉店" if shop else "おでかけ")
    event = dict(common, nw="data", big=big, unit=unit, kv=(facts + extra)[:3])
    out = []
    photo = hp_photo(post)
    if photo:
        out += [dict(event, photo=photo), dict(event, photo=photo, kv=event["kv"][:2])]
    elif shop and big:
        point = locate(shop_address(post))
        if point:
            shop_map = dict(common, nw="map", ll=point, pin=f"{big} OPEN", big=big, wd=unit[1:2], place=facts[0][1] if facts else "",
                            time="", timek="")
            short = next((e for e in extra if width(e[1]) <= 12), None)
            if short:
                shop_map.update(timek=short[0], time=short[1])
            rest = [e[1] for e in extra if e is not short]
            out += [dict(shop_map, cap=rest[0])] if rest else []
            out.append(shop_map)
    return out + [event, dict(event, kv=event["kv"][:1])]

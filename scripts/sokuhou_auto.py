# 関東：開店の速報を機械で出す（関西 usagi tools/book/sokuhou_auto.py と同じ考え・12/13 基本スレッドの頼み・オーナー「なるべく頼む」：開店の1店ページが新しく出たら1時間以内に X・Threads へ）。
# book.yml（30分〜2時間おき）で予約の前に動く。data/kaiten.json の開店で、
#   ・この2日に足された（added）・開店がきょう〜14日以内・1店ページが本番で開く
#   ・この7日の schedule/*.json に同じ店名が無い・まだ機械で出していない（state/sokuhou_auto.json）
# を1本だけ選び、きょうの schedule/D.json の posts に「開店速報」として足す（絵は card_head から photo_auto.py が作る）（文は kansai.json の公式の事実だけで組む）。
# 1時間に1本・1日6本（12/14 から3→6）・07:30〜21:30・ほかの X と Threads の枠の前後20分はあける（dasu.md ②）。
# 選ぶ順：知られた名前の店（YUMEI）→ 大きな施設・駅 → 開店が近い順。知られた名前でない店は1日1本まで（12/27）。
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
SOTO = re.compile(r"上海|北京|台北|台湾|香港|ソウル|韓国|シンガポール|バンコク|ニューヨーク|パリ|ロンドン|大阪|梅田|難波|なんば|(?<!東)京都|神戸|名古屋|福岡|博多|札幌|仙台|広島|岡山|金沢|静岡|沖縄|那覇")
# 12/14 基本スレッド：買取の小さな新店（おたからや等）は速報にしない
KAITORI = re.compile(r"おたからや|買取|大吉|なんぼや|ブランドオフ|銀蔵|エコリング|ゴールドプラザ")
PREF = {"東京", "神奈川", "埼玉", "千葉", "茨城", "栃木", "群馬"}
KEN = r"東京都|神奈川県|埼玉県|千葉県|茨城県|栃木県|群馬県"
# 12/27 基本スレッド：関東の速報40本（12/10〜25）は X の真ん中33（ほかの投稿65）。みんなが知っている名前の店は約65、知られていない店は約28。
# → 葬儀場・モデルハウス・貸し会議室などは出さない。知られている名前の店を先に選び、名前も大きな施設も無い店は1日1本まで
YOWAI = re.compile(r"葬|セレモニー|斎場|霊園|墓|モデルハウス|モデル店|モデルルーム|展示場|分譲|エクラシア|ニュータウン|カンファレンス|会議室|脱毛|整体|整骨|接骨|クリニック|歯科|学習塾|リフォーム|塗替え|塗り替え|外壁")
YUMEI = re.compile(r"ちいかわ|サンリオ|ポケモン|ガシャポン|ジブリ|どんぐり共和国|ディズニー|スヌーピー|ガンダム|ニンテンドー|任天堂|SQUARE ENIX|ジャンプ|アニメイト|チームラボ|POP MART|LABUBU|レゴ|"
                   r"マクドナルド|ケンタッキー|バーガーキング|ウェンディーズ|モスバーガー|サブウェイ|スターバックス|スタバ|タリーズ|コメダ|ドトール|ゴンチャ|ミスタードーナツ|クリスピー|サーティワン|シャトレーゼ|成城石井|久世福|"
                   r"松屋|すき家|吉野家|丸亀製麺|はなまる|餃子の王将|サイゼリヤ|ガスト|びっくりドンキー|鳥貴族|スシロー|くら寿司|はま寿司|杉玉|麺屋武蔵|一蘭|一風堂|魁力屋|しんぱち食堂|いきなりステーキ|ペッパーランチ|資さんうどん|かっぱ寿司|眼鏡市場|東横INN|"
                   r"ユニクロ|GU |ジーユー|無印良品|ニトリ|しまむら|西松屋|ダイソー|セリア|スリーコインズ|3COINS|ドン・?キホーテ|ロフト|ハンズ|コストコ|イケア|IKEA|ワークマン|OWNDAYS|Zoff|JINS|"
                   r"ロピア|オーケー|ヤマダストアー|業務スーパー|まいばすけっと|トライアル|ライフ |万代|ベルク|ヤオコー|カルディ|セカンドストリート|ハードオフ|ブックオフ|ココトク|タイトー|ラウンドワン")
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
    """住所から X の頭の場所を作る（豊中市本町1-13 → 豊中・本町／大阪市北区天神橋4 → 大阪・北区／目黒区上目黒1 → 目黒区・上目黒）。施設名だけの時は施設名。
    12/27：「目黒区・上」「新宿区・新宿三」「中央区（千葉市の）」と出ていた → 町名は数字の前まで・大きな市は市の名前も書く"""
    s = (pl or "").strip()
    k = re.search(KEN, s)
    if k:
        s = s[k.end():].strip()
    m = re.match(r"([^\s・（(0-9０-９]{1,6}?市)(?!役所)([^\s・（(0-9０-９]{1,4}?区)?|([^\s・（(0-9０-９]{1,4}?区)", s)
    if not m:
        g = re.match(r"(?:[^\s・（(0-9０-９]{1,5}?郡)?([^\s・（(0-9０-９]{1,5}?[町村])", s)
        if g:
            return g.group(1)
        return (s.split()[0] if s.split() else "")[:14]
    if m.group(1) and m.group(2):
        return f"{m.group(1)[:-1]}・{m.group(2)}"
    city = m.group(1)[:-1] if m.group(1) else m.group(3)
    t = re.match(r"[^\s・（(）)0-9０-９\-－−‐]*", s[m.end():]).group(0)
    t = re.sub(r"^大?字|(?<=町)字.*$|[一二三四五六七八九十]*丁目?.*$", "", t)
    return f"{city}・{t}" if 2 <= len(t) <= 6 else city


def md(d):
    t = datetime.strptime(d, "%Y-%m-%d")
    return f"{t.month}/{t.day}（{WD[t.weekday()]}）", f"{t.month}月{t.day}日（{WD[t.weekday()]}）"


def recent_names(today, days=8):
    out = ""
    for i in range(0, days):
        d = (today - timedelta(days=i)).strftime("%Y-%m-%d")
        for r in load(os.path.join(R, "schedule", f"{d}.json"), {}).get("posts", []):
            out += json.dumps(r.get("x") or [], ensure_ascii=False) + json.dumps(r.get("threads") or [], ensure_ascii=False) + (r.get("name") or "")
    return out


def pick(now, posts, sent):
    today = now.date()
    items = load(os.path.join(R, "data", "kaiten.json"), {}).get("items", [])
    seen = recent_names(today)
    seen_today = recent_names(today, 1)
    cands = []
    # きょう機械で出した、知られた名前ではない店の数
    hosoi = sum(1 for v in sent.values() if isinstance(v, dict) and v.get("day") == today.strftime("%Y-%m-%d") and not YUMEI.search((v.get("n") or "") + " "))
    for x in items:
        if x.get("k") != "open" or not x.get("n") or not x.get("u") or not x.get("d") or x.get("fuzzy"):
            continue
        if KAITORI.search(x["n"]) or YOWAI.search(x["n"]):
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
        if x.get("p") not in PREF or SOTO.search(("" if YUMEI.search(x["n"] + " ") else x["n"]) + (x.get("pl") or "")):  # 名前に地名が入る有名な店（京都北白川 ラーメン魁力屋）は通す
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
        if s in sent:  # ページがあるかは下の live_page（本番）だけで見る。リポジトリの書き出しは古いことがある（12/27）
            continue
        # 12/19 投稿スレッド：site/kaiten に古いファイルが残っていても本番は404のことがある（18:40 大空間の平屋展示場・yep's と同じ形）
        # → 本番の1店ページが開くか（200）で見る。開かない店は速報にしない
        if not live_page(s):
            print(f"本番に1店ページが無いので出さない：/kaiten/{s}")
            continue
        if "/kaiten/" + s in seen or x["n"] in seen:
            continue
        # 同じ名前の別の店：ふつうは7日あける。知られたチェーン（ケンタッキー 〇〇店 など）は町がちがえば別の知らせなので、同じ日に2本出さないだけ（12/27：5店が出せずにいた）
        head = x["n"].split()[0]
        if head in (seen_today if YUMEI.search(x["n"] + " ") else seen):
            continue
        if SLOP.search(x["n"] + (x.get("pt") or "")):
            continue
        # 強さ：3＝知られた名前で大きな施設・2＝知られた名前・1＝大きな施設か駅の店・0＝どちらでもない
        big = 1 if BIG.search(x["n"] + (x.get("pl") or "")) else 0
        yumei = 1 if YUMEI.search(x["n"] + " ") else 0
        if not yumei and hosoi >= 1:
            continue
        cands.append((-(2 * yumei + big), (dd - today).days, x["n"], x))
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
    if len(pt) > 40 or x["n"] in pt or "「" in pt or x["n"].split()[0] in pt or re.search(r"新しい(お)?店|新規出店$|新店$", pt):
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
    # 12/28 公式のURLは予約の時（book.py の hp_saki）に外れるのに、予定表には残り、同じ発表の別の店を続けて出すと点検が「同じページ」で止まった → 出る文と同じ形で書く。元は moto に残す
    x_thread = [f"{src_name}の発表から（{mmdd[:2].lstrip('0')}/{mmdd[2:].lstrip('0')}時点）\n場所・日にち・時間は：{SITE}{slug(x)}?f=x-sokuhou-{mmdd}s{n_slot}"]
    th_thread = [f"{src_name}の発表から（{mmdd[:2].lstrip('0')}/{mmdd[2:].lstrip('0')}時点）\n場所と時間は\n{SITE}{slug(x)}?f=th-dekiru-{mmdd}s{n_slot}"]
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
                  "card_head": head, "moto": x["u"], "x": [x_text] + x_thread, "threads": [th_text] + th_thread})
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

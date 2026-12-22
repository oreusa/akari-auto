"""関東おでかけリストの地図（site/townnotes/map.js。作り方は月の usagi-fudosan-media tools/townnotes/build_akari.py）。
1) カードの場所を緯度・経度にする  2) 地図つきの試作ページ site/townnotes/index.html を作る  3) 本番の / にも地図を入れる（live()）
page.py のあとに動かす（GitHub Actions。作業環境からは地図の検索サービスにつなげないため）。
- 読む: site/index.html のカード（「地図」ボタンの探す言葉）
- 覚え: data/townnotes-geo.json {探す言葉: [lat, lon, どれで取れたか]}（一度調べた場所は二度と調べない）
- 書く: site/townnotes/geo.json {カード名: [lat, lon, どれで取れたか]}（地図が読む）
取れなかったカードは地図にピンを出さないだけ（リストはそのまま）。"""
import html, json, os, re, sys, time, urllib.parse, urllib.request

SRC = 'site/index.html'
KOYO = 'site/koyo.html'  # 11/2 紅葉ライトアップのページにも地図（オーナー「紅葉、地図動かない」）
ILLUMI = 'site/illumination.html'  # 関東イルミネーションのページ（scripts/illumi.py）。同じ geo.json にピンの場所を足す
CACHE = 'data/townnotes-geo.json'
OUT = 'site/townnotes/geo.json'
# 都県の大まかな範囲（南, 北, 西, 東）。外れた答えは使わない
BOX = {'東京': (35.48, 35.92, 138.92, 139.93), '神奈川': (35.12, 35.68, 138.91, 139.80), '埼玉': (35.75, 36.29, 138.71, 139.91),
       '千葉': (34.89, 36.11, 139.73, 140.88), '茨城': (35.73, 36.96, 139.68, 140.86), '栃木': (36.19, 37.16, 139.32, 140.30),
       '群馬': (35.98, 37.06, 138.39, 139.68), '': (34.89, 37.16, 138.39, 140.88)}
FULL = {'東京': '東京都', '神奈川': '神奈川県', '埼玉': '埼玉県', '千葉': '千葉県', '茨城': '茨城県', '栃木': '栃木県', '群馬': '群馬県'}
UA = {'User-Agent': 'usagi-life-notes-map/0.1 (github.com/oreusa/akari-auto)'}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20) as r:
        return json.load(r)


def nomi(q):
    time.sleep(1.1)  # 決まり：1秒に1回まで
    try:
        r = get('https://nominatim.openstreetmap.org/search?format=json&limit=3&countrycodes=jp&q=' + urllib.parse.quote(q))
    except Exception as e:
        print('nominatim err', q, e)
        return []
    return [(float(x['lat']), float(x['lon'])) for x in r]


def photon(q):
    """名前でさがす（店・施設の名前に強い）"""
    time.sleep(0.5)
    try:
        r = get('https://photon.komoot.io/api/?limit=3&q=' + urllib.parse.quote(q))
    except Exception as e:
        print('photon err', q, e)
        return []
    return [(f['geometry']['coordinates'][1], f['geometry']['coordinates'][0]) for f in r.get('features', [])]


def gsi(q):
    try:
        r = get('https://msearch.gsi.go.jp/address-search/AddressSearch?q=' + urllib.parse.quote(q))
    except Exception as e:
        print('gsi err', q, e)
        return []
    return [(x['geometry']['coordinates'][1], x['geometry']['coordinates'][0]) for x in r[:3]]


# 12/17 夜 C-3：小田原の「神奈川県立生命の星・地球博物館」が神奈川県庁（横浜）の場所になり、「横浜から2.7km・約20分」と出ていた。
# 「県立〇〇」を地図で引くと県庁が返ることがある → 都県庁の場所に落ちた答えは、言葉に「庁」が無ければ使わない
CHOU = [(35.44774, 139.64253), (35.6895, 139.69171), (35.85694, 139.64889), (35.60472, 140.12333), (36.34139, 140.44667), (36.56583, 139.88361), (36.39111, 139.06083)]


def chou(ll, q=''):
    return '庁' not in (q or '') and any(abs(ll[0] - a) < 0.0004 and abs(ll[1] - b) < 0.0004 for a, b in CHOU)


# 12/22 月：箱根園の「近くの宿 0.4km」が9km離れた箱根湯本の宿だった。国土地理院は知らない施設名を引くと市役所・町役場の点を返す
# （関東54か所：さいたま水族館・草津温泉湯畑・箱根の美術館など）→ 市区町村だけで引いた点（data/muni_center.json）と同じ答えは、役所の催しでなければ使わない
try:
    CENTER = list(json.load(open('data/muni_center.json', encoding='utf-8')).values())
except Exception as e:
    print('muni_center err', e)
    CENTER = []


def yakusho(ll, q=''):
    return not re.search('役所|役場|庁舎', q or '') and any(abs(ll[0] - a) < 0.0003 and abs(ll[1] - b) < 0.0003 for a, b in CENTER)


def addr(place, pref):
    """場所の言葉に番地まで書いてあれば、その住所だけを返す（施設名と一緒に引くと役所の点に落ちるため、先に番地で引く）"""
    m = re.search(r'(?:%s)?([^\s｜（(]*?[市区町村][^\s｜（()）]*?\d+(?:[-−‐ー丁目番地号\d]*\d+)?)' % FULL.get(pref, '@@'), place or '')
    return FULL.get(pref, '') + m.group(1) if m and not re.search(r'\d+(?:階|F)', m.group(1)) else ''


def inside(p, ll):
    b = BOX.get(p)
    return b and b[0] <= ll[0] <= b[1] and b[2] <= ll[1] <= b[3]


# 11/7 夜#80・81・122：都県の四角は隣の県と重なるため、日光（栃木）が群馬・羽生（埼玉）が群馬・旭市が成田市として通っていた
# → 国土地理院の「緯度経度→市区町村」で、都県と（場所に書いた）市区町村が合うかを確かめる
PCODE = {'東京': 13, '神奈川': 14, '埼玉': 11, '千葉': 12, '茨城': 8, '栃木': 9, '群馬': 10}
CHECKED = 'data/townnotes-geo-checked.json'  # 確かめ済みの {探す言葉: "lat,lon"}
_MUNI = None


def muni():
    """市区町村コード → 名前（国土地理院 muni.js）。読めなければ {}"""
    global _MUNI
    if _MUNI is None:
        _MUNI = {}
        try:
            with urllib.request.urlopen(urllib.request.Request('https://maps.gsi.go.jp/js/muni.js', headers=UA), timeout=20) as r:
                t = r.read().decode('utf-8')
            for c, name in re.findall(r"MUNI_ARRAY\[\"(\d+)\"\]\s*=\s*'\d+,[^,]*,\d+,([^']*)'", t):
                _MUNI[int(c)] = name.replace('\u3000', '').replace(' ', '')
        except Exception as e:
            print('muni err', e)
    return _MUNI


def town_of(place, pref):
    """場所の言葉から市区町村の名前を取る（muni.js にある名前だけ）"""
    names = set()
    for n in muni().values():
        names.add(n)
        m = re.match(r'(.+?郡)(.+)', n)
        if m:
            names.add(m.group(2))
        m = re.match(r'(.+?市)(.+区)', n)
        if m:
            names.add(m.group(1))
            names.add(m.group(2))
    out = []
    for w in re.split(r'[\s｜]+', place or ''):
        w = w.replace(FULL.get(pref, '@@'), '')
        for n in sorted(names, key=len, reverse=True):
            if len(n) >= 2 and w.endswith(n):
                out.append(n)
                break
    return out


def verify(pref, place, ll):
    """True=合う False=合わない None=確かめられない"""
    try:
        r = get('https://mreversegeocoder.gsi.go.jp/reverse-geocoder/LonLatToAddress?lat=%s&lon=%s' % (ll[0], ll[1]))
        code = int(r['results']['muniCd'])
    except Exception:
        return None
    if pref in PCODE and code // 1000 != PCODE[pref]:
        return False
    towns = town_of(place, pref) if muni() else []
    if towns:
        name = muni().get(code, '')
        if name and not any(t in name for t in towns):
            # 境目の施設（恵比寿ガーデンプレイス・川・渓谷など）は隣の区市に出ることがある → 1.5km まわりに書いた市区町村があれば合う
            d = 1.5 / 111
            for a, b in ((d, 0), (-d, 0), (0, d * 1.25), (0, -d * 1.25)):
                try:
                    r2 = get('https://mreversegeocoder.gsi.go.jp/reverse-geocoder/LonLatToAddress?lat=%s&lon=%s' % (ll[0] + a, ll[1] + b))
                    if any(t in muni().get(int(r2['results']['muniCd']), '') for t in towns):
                        return True
                except Exception:
                    pass
            return False
    return True


def text(s):
    return html.unescape(re.sub(r'<[^>]+>', '', s))


def cards(h):
    """(カード名の鍵, 都県, 探す言葉, 名前)。鍵は地図の key()（.t の文字から空白を抜いた物）と同じ"""
    for m in re.finditer(r'<div class="card it" data-pref="([^"]*)"[^>]*>(.*?)<svg class="arw"', h, re.S):
        pref, body = html.unescape(m.group(1)), m.group(2)
        t = re.search(r'<div class="t">(.*?)</div>', body, re.S)
        if not t:
            continue
        name = text(t.group(1))
        k = re.sub(r'\s+', '', name)
        q = re.search(r'class="mp" href="[^"]*?query=([^"&]*)', body)
        place = urllib.parse.unquote(html.unescape(q.group(1))) if q else ''
        yield k, pref, place.strip(), name.strip()


def illumi_cards(h):
    """イルミのページのカード（li.it の data-p が都県、.nm が名前、a.mp の query が探す言葉）"""
    # 11/2 紅葉のカード（class="it ky"・style が先の物）も読む
    for m in re.finditer(r'<li\b([^>]*\bclass="it[ "][^>]*)>(.*?)</li>', h, re.S):
        dp = re.search(r'data-p="([^"]*)"', m.group(1))
        if not dp:
            continue
        pref, body = html.unescape(dp.group(1)), m.group(2)
        t = re.search(r'<span class="nm">(.*?)</span>', body, re.S)
        if not t:
            continue
        name = text(t.group(1))
        q = re.search(r'class="mp" href="[^"]*?query=([^"&]*)', body)
        place = urllib.parse.unquote(html.unescape(q.group(1))) if q else ''
        yield re.sub(r'\s+', '', name), pref, place.strip(), name.strip()


def all_cards():
    yield from cards(open(SRC, encoding='utf-8').read())
    if os.path.exists(ILLUMI):
        yield from illumi_cards(open(ILLUMI, encoding='utf-8').read())
    if os.path.exists(KOYO):
        yield from illumi_cards(open(KOYO, encoding='utf-8').read())


def lookup(pref, place, name):
    """場所を1つ調べる → [緯度, 経度, どれで取れたか] か None（town＝会場は分からず市区町村の役所あたり。宿までの距離には使わない）"""
    got = None
    full = FULL.get(pref, '')
    # 12/22：前は「 東京」をただ消していたので「オリナス 東京都墨田区」が「オリナス都墨田区」になり、鉄道博物館や上野東照宮まで見つからず区役所の点になっていた → 言葉の区切りで外す
    ws = [w for w in (place or '').split() if w not in (pref, full)]
    base = ' '.join(ws)
    towns = [w for w in ws if re.sub('^' + full, '', w) in town_of(w, pref)]
    core = ' '.join(w for w in ws if w not in towns)  # 施設の名前だけ
    core = re.sub(r'^(?:東京都|神奈川県|埼玉県|千葉県|茨城県|栃木県|群馬県)立\s*', '', re.sub(r'\s*(?:地下)?\d+階.*$', '', core))  # 12/17「県立」と「2階…入口」を外した名前でも引く
    c1 = re.split(r'[・、,（(]|(?<=.)(?:敷地内|周辺|ほか|前広場|のまわり)', core)[0].strip()  # 「A・B・Cほか」は最初の1つ
    c2 = re.sub(r'(?<=駅)(?:前|東口|西口|南口|北口).*$', '', c1)
    c3 = core.split(' ')[0]
    t0 = re.sub('^' + full, '', towns[0]) if towns else ''
    tries = [('place', gsi, addr(place, pref)), ('place', nomi, core), ('place', nomi, (core + ' ' + t0) if t0 else '')]
    tries += [('place', nomi, c) for c in dict.fromkeys((c1, c2, c3)) if len(c) >= 3 and c != core]
    tries += [('place', gsi, base), ('name', nomi, (name + ' ' + full).strip()), ('place', photon, core), ('place', photon, c1)]
    seen = set()
    for kind, fn, q in tries:
        if not q or (fn, q) in seen:
            continue
        seen.add((fn, q))
        rs = fn(q)
        if fn is gsi and rs and yakusho(rs[0], place or name):
            continue  # 施設名を知らない時の答え。2つ目からも名前の似た別の場所なので全部使わない
        ll = next((x for x in rs if inside(pref, x) and not chou(x, q) and not yakusho(x, place or name) and verify(pref, place or name, x) is not False), None)
        if ll:
            got = [round(ll[0], 5), round(ll[1], 5), kind]
            break
    # 11/12 燈：施設の名前つきでは3つの地図のどれにも出ない物が43件残った（JR上尾駅・北上尾駅周辺 上尾市 など）
    # → 最後に、場所に書いた市区町村だけで国土地理院を引き、その市区町村の役所あたりにピンを立てる（kind は 'town'）
    if not got and muni():
        for t in town_of(place or name, pref)[:1]:
            ll = next((x for x in gsi(FULL.get(pref, '') + t) if inside(pref, x)), None)
            if ll and verify(pref, place or name, ll) is not False:
                got = [round(ll[0], 5), round(ll[1], 5), 'town']
    return got


def main():
    cache = json.load(open(CACHE, encoding='utf-8')) if os.path.exists(CACHE) else {}
    out, new = {}, 0
    checked = json.load(open(CHECKED, encoding='utf-8')) if os.path.exists(CHECKED) else {}
    # 11/2 新しい場所が一度に多いと調べるのに10分を超え、公開まで止まった → 1回に調べるのは4分まで。残りは次の回（調べた分は保存されて続きから）
    stop = time.time() + 240
    for k, pref, place, name in all_cards():
        if k in out:
            continue
        ck = pref + '｜' + (place or name)
        today = time.strftime('%Y-%m-%d')
        # 11/3 月：取れなかった場所を毎日調べ直すと1回4分かかり、燈の GitHub の無料枠（月2,000分）を使い切る → 7日に1回だけ調べ直す
        if ck in cache and cache[ck][0] is None and (cache[ck] + [''])[3] <= time.strftime('%Y-%m-%d', time.gmtime(time.time() - 7 * 86400)):
            del cache[ck]
        c0 = cache.get(ck)
        if c0 and c0[0] is not None and c0[2] != 'manual' and chou(c0, ck):
            print('都県庁の場所に落ちていた→調べ直す', ck, c0); del cache[ck]; checked.pop(ck, None); c0 = None
        if c0 and c0[0] is not None and c0[2] not in ('manual', 'town') and yakusho(c0, ck) and time.time() < stop:
            print('役所の場所に落ちていた→調べ直す', ck, c0); del cache[ck]; checked.pop(ck, None); c0 = None
        if c0 and c0[0] is not None and c0[2] != 'manual' and checked.get(ck) != '%s,%s' % (c0[0], c0[1]) and time.time() < stop:
            v = verify(pref, place or name, c0)
            if v is False:
                print('場所が都県・市区町村と合わない→調べ直す', ck, c0)
                del cache[ck]
            elif v:
                checked[ck] = '%s,%s' % (c0[0], c0[1])
        if ck not in cache and time.time() > stop:
            out[k] = [None, None, 'later']
            continue
        if ck not in cache:
            got = lookup(pref, place, name)
            cache[ck] = got or [None, None, 'none', today]
            new += 1
            print(ck, cache[ck])
        out[k] = cache[ck][:3]
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    json.dump(cache, open(CACHE, 'w', encoding='utf-8'), ensure_ascii=False, indent=0, sort_keys=True)
    json.dump(checked, open(CHECKED, 'w', encoding='utf-8'), ensure_ascii=False, indent=0, sort_keys=True)
    ok = sum(1 for v in out.values() if v[0] is not None)
    print(f'地図の場所: {ok}/{len(out)} 件（新しく調べた {new} 件）')


def preview():
    """試作ページ：本番と同じ中身に地図を足しただけ。/townnotes/ で見られる（数えない・検索に出さない）"""
    h = open(SRC, encoding='utf-8').read()
    h = re.sub(r'(src|href)="(?!https?:|#|/|data:|mailto:)([^"]+)"', r'\1="../\2"', h)
    h = h.replace('if(!a||!navigator.sendBeacon)return;', 'return;')  # 試作で押しても数えない
    h = re.sub(r'<title>([^<]*)</title>', r'<title>\1（地図つき試作）</title><meta name="robots" content="noindex">', h, 1)
    v = __import__('hashlib').sha1(open('site/townnotes/map.js', 'rb').read()).hexdigest()[:8]
    badge = ('<div style="position:fixed;top:8px;left:8px;z-index:50;font-family:Jost,sans-serif;font-size:10px;letter-spacing:.2em;'
             'background:#2B2622;color:#fff;padding:2px 8px;pointer-events:none">PROTOTYPE</div>')
    h = h.replace('</body>', badge + '<script src="map.js?v=' + v + '" defer></script></body>', 1)
    assert 'src="map.js?v=' in h
    # 11/1 試作は役目を終えた（地図は本番に入った）。古い見た目を人目に出さないよう、本番の / へ送る
    open('site/townnotes/index.html', 'w', encoding='utf-8').write('<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="robots" content="noindex"><meta http-equiv="refresh" content="0;url=/"><link rel="canonical" href="/"><title>関東おでかけリスト</title><script>location.replace("/")</script></head><body></body></html>')


def live():
    """本番のページ（/）に地図を入れる（10/29 オーナー「本番にして燈にバトンタッチ」）。
    外すときはここを呼ばないだけ。map.js が変わるたびに ?v= が変わるので、スマホに古い地図が残らない"""
    h = open(SRC, encoding='utf-8').read()
    if '/townnotes/map.js' in h:
        return
    v = __import__('hashlib').sha1(open('site/townnotes/map.js', 'rb').read()).hexdigest()[:8]
    h = h.replace('</body>', '<script src="/townnotes/map.js?v=' + v + '" defer></script></body>', 1)
    assert '/townnotes/map.js?v=' in h
    open(SRC, 'w', encoding='utf-8').write(h)


def live_illumi():
    """イルミのページにも地図（10/31 オーナー「燈にも」）。本体は同じで、ページとのつなぎだけ違う map-illumi.js"""
    js = 'site/townnotes/map-illumi.js'
    if not os.path.exists(js):
        return
    v = __import__('hashlib').sha1(open(js, 'rb').read()).hexdigest()[:8]
    # 11/2 紅葉のページにも同じ地図（月の /koyo と同じ）。入っていても ?v= は今の中身にそろえる
    for f in (ILLUMI, KOYO):
        if not os.path.exists(f):
            continue
        h = open(f, encoding='utf-8').read()
        if '/townnotes/map-illumi.js' in h:
            h = re.sub(r'/townnotes/map-illumi\.js\?v=[0-9a-f]+', '/townnotes/map-illumi.js?v=' + v, h)
        else:
            h = h.replace('</body>', '<script src="/townnotes/map-illumi.js?v=' + v + '" defer></script></body>', 1)
        open(f, 'w', encoding='utf-8').write(h)


if __name__ == '__main__':
    try:
        main()
        preview()
        live()
        live_illumi()
    except Exception as e:  # 地図の場所が取れなくても、ページの公開は止めない
        print('townnotes_geo: しっぱい（ページはそのまま公開）', e)
        sys.exit(0)

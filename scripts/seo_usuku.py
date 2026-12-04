"""12/4 検索の表示が 11/22 から ほぼ0（Google 11月のコアアップデート：同じ型を何百枚も繰り返すページが落ちた）。関西 usagi tools/seo/usuku.py と同じ考え。
関東の実家ノート /jikka/<街> のうち、その市だけの欄（空き家バンク BANK・市の補助 CITY・この街の数字）が無い物＝どの街も同じ文 → noindex,follow・サイトマップから外す。
ページは残す（人は今まで通り開ける）。欄が入れば次の page.yml で自動で戻る。街の値段 /machi は検索に出ているので触らない。"""
import os, re, sys
S = sys.argv[1] if len(sys.argv) > 1 else 'site'
META = '<meta name="robots" content="noindex,follow">'
T = []
for base in (os.path.join(S, 'jikka'), os.path.join(S, 'shin', 'jikka')):
    if not os.path.isdir(base): continue
    for f in sorted(os.listdir(base)):
        if not re.match(r'^[a-z]+-\d+\.html$', f): continue
        p = os.path.join(base, f); s = open(p, encoding='utf-8').read()
        # 12/5 shin_kanto.py が印（mk3）と h2 の class を消すので、見出しの字で見る（前は消えた後に見て全部 noindex にしていた）
        thin = not re.search(r'mk3">(BANK|CITY|NUMBERS)|>この街の数字</h2>|の空き家バンク</h2>|の解体の補助</h2>', s)
        if thin:
            T.append('jikka/' + f[:-5])
            if 'name="robots"' not in s: open(p, 'w', encoding='utf-8').write(s.replace('</head>', META + '</head>', 1))
        elif META in s:
            open(p, 'w', encoding='utf-8').write(s.replace(META, ''))
# 12/4 開店・閉店の1店（/kaiten/<日付>-<id>）とおでかけ1件（/o/<id>）：作る係（kaiten.py・spot_pages.py）が noindex にしたページ
# （開店から45日より前で中身が薄い店・終わった催し）は、どのサイトマップにも残さない
K = 0
for d in ('kaiten', 'o'):
    base = os.path.join(S, d)
    if not os.path.isdir(base): continue
    for f in sorted(os.listdir(base)):
        if not f.endswith('.html'): continue
        h = open(os.path.join(base, f), encoding='utf-8').read(20000)
        h = h[:h.find('<body')] if '<body' in h else h
        if re.search(r'<meta name="robots" content="noindex', h):
            T.append(d + '/' + f[:-5]); K += d == 'kaiten'
T = sorted(set(T)); rm = 0
for sm in ('sitemap.xml', 'sitemap-all.xml', 'sitemap-main.xml'):
    p = os.path.join(S, sm)
    if not os.path.exists(p): continue
    x = open(p, encoding='utf-8').read(); y = x
    for u in T:
        y = re.sub(r'<url>\s*<loc>https://[^<]*/' + re.escape(u) + r'(\.html)?</loc>.*?</url>\s*', '', y, flags=re.S)
    if y != x: rm += x.count('<url>') - y.count('<url>'); open(p, 'w', encoding='utf-8').write(y)
print(f'関東 薄いページ {len(T)}枚（うち開店・閉店の1店 {K}枚）noindex・サイトマップから {rm}行外した')

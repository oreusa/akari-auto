"""独自ドメイン townnote.app を両方のHPにつなぐ（11/15 オーナーが購入。関西 kansai.townnote.app＝Pages townnote、関東 kanto.townnote.app＝Pages lifenote-kanto）。
鍵は CLOUDFLARE_API_TOKEN。鍵の中身・ID は出さない。足りない権限があれば、その名前だけ出す。"""
import json, os, sys, urllib.request, urllib.error
T = os.environ.get('CLOUDFLARE_API_TOKEN', '')
if not T: sys.exit('鍵がない')
ZONE = 'townnote.app'
MAP = [('kansai.townnote.app', 'townnote'), ('kanto.townnote.app', 'lifenote-kanto')]
DO = os.environ.get('DO', 'status')
HOST = os.environ.get('HOST', '').strip()  # 12/7 move/back は1つのアドレスだけ（例 kansai.townnote.app）


def api(path, method='GET', body=None):
    r = urllib.request.Request('https://api.cloudflare.com/client/v4' + path, method=method,
                               data=json.dumps(body).encode() if body is not None else None,
                               headers={'Authorization': 'Bearer ' + T, 'Content-Type': 'application/json'})
    try:
        b = urllib.request.urlopen(r, timeout=60).read()
        return json.loads(b) if b.strip() else {'success': True}
    except urllib.error.HTTPError as e:
        try: return json.loads(e.read())
        except Exception: return {'success': False, 'errors': [{'message': f'HTTP {e.code}'}]}


def err(j): return '／'.join(f"{x.get('code','')} {x.get('message','')}" for x in j.get('errors', []))


acc = api('/accounts')
if not acc.get('success'): sys.exit('アカウントを読めない：' + err(acc))
print('アカウント数', len(acc['result']))
A = acc['result'][0]['id']
z = api('/zones?name=' + ZONE)
zid = z['result'][0]['id'] if z.get('success') and z.get('result') else ''
print('ゾーン', ZONE, '見える' if zid else '見えない（鍵にゾーンの権限がない）', (z['result'][0].get('status') if zid else err(z)))
if DO == 'perm':
    for path in ['/user/tokens/verify', f'/accounts/{A}/workers/scripts', f'/accounts/{A}/workers/domains', f'/zones/{zid}/workers/routes', f'/zones/{zid}/settings/ssl']:
        j = api(path); print('権限', path.replace(A, 'A').replace(zid or 'x', 'Z'), 'OK' if j.get('success') else err(j))

# 12/7 関西の切替（owner 12/6 10:13 OK）：gate Worker の入口を外し、Pages に直接つなぐ（move）／戻す（back）。HOST の1つだけ。
if DO in ('move', 'back'):
    import time
    if not HOST or HOST not in dict(MAP): sys.exit('HOST が無い／違う')
    proj = dict(MAP)[HOST]
    wd = [x for x in (api(f'/accounts/{A}/workers/domains').get('result') or []) if x.get('hostname') == HOST]
    if DO == 'move':
        for x in wd:
            r = api(f'/accounts/{A}/workers/domains/{x["id"]}', 'DELETE'); print('Worker の入口を外す', HOST, 'OK' if r.get('success') else err(r))
        time.sleep(15)
        for x in (api(f'/zones/{zid}/dns_records?name={HOST}').get('result') or []):
            if x['type'] in ('AAAA', 'A') and x['content'] in ('100::', '192.0.2.1'):
                r = api(f'/zones/{zid}/dns_records/{x["id"]}', 'DELETE'); print('古い DNS を消す', x['type'], x['content'], 'OK' if r.get('success') else err(r))
        r = api(f'/accounts/{A}/pages/projects/{proj}/domains', 'POST', {'name': HOST}); print('Pages に足す', HOST, 'OK' if r.get('success') else err(r))
        have = [x for x in (api(f'/zones/{zid}/dns_records?name={HOST}').get('result') or [])]
        if not any(x['type'] == 'CNAME' for x in have):
            c = api(f'/zones/{zid}/dns_records', 'POST', {'type': 'CNAME', 'name': HOST, 'content': proj + '.pages.dev', 'proxied': True, 'ttl': 1}); print('DNS CNAME', 'OK' if c.get('success') else err(c))
    else:
        r = api(f'/accounts/{A}/pages/projects/{proj}/domains/{HOST}', 'DELETE'); print('Pages から外す', HOST, 'OK' if r.get('success') else err(r))
        for x in (api(f'/zones/{zid}/dns_records?name={HOST}').get('result') or []):
            if x['type'] == 'CNAME':
                r = api(f'/zones/{zid}/dns_records/{x["id"]}', 'DELETE'); print('CNAME を消す', 'OK' if r.get('success') else err(r))
        time.sleep(5)
        r = api(f'/accounts/{A}/workers/domains', 'PUT', {'environment': 'production', 'hostname': HOST, 'service': 'townnote-gate', 'zone_id': zid}); print('Worker の入口を戻す', HOST, 'OK' if r.get('success') else err(r))
    time.sleep(20)
    for x in (api(f'/accounts/{A}/pages/projects/{proj}/domains').get('result') or []):
        print('  Pages ドメイン', x.get('name'), x.get('status'))
    print('  DNS', [(x['type'], x['content'], x.get('proxied')) for x in (api(f'/zones/{zid}/dns_records?name={HOST}').get('result') or [])])
    print('  Worker の入口', [x.get('hostname') for x in (api(f'/accounts/{A}/workers/domains').get('result') or [])])
    sys.exit(0)

for host, proj in MAP:
    p = api(f'/accounts/{A}/pages/projects/{proj}')
    print('Pages', proj, 'ある' if p.get('success') else 'ない：' + err(p))
    if not p.get('success'): continue
    # 12/11 gate の出し直しで、Pages に直接つないだ関西（12/7 move）まで外れて約8分止まった → 入口（gate/wrangler.toml の routes）に書いてあるアドレスだけ外す
    if DO == 'gate' and ('"' + host + '"') in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'gate', 'wrangler.toml')).read():  # Pages に足したドメインは DNS が書けず止まるので外す（Worker の入口に替える）
        for x in (api(f'/accounts/{A}/pages/projects/{proj}/domains').get('result') or []):
            if x.get('name') == host:
                r = api(f'/accounts/{A}/pages/projects/{proj}/domains/{host}', 'DELETE'); print('  Pages から外す', host, 'OK' if r.get('success') else err(r))
    if DO == 'add':
        r = api(f'/accounts/{A}/pages/projects/{proj}/domains', 'POST', {'name': host})
        print('  追加', host, 'OK' if r.get('success') else err(r))
    d = api(f'/accounts/{A}/pages/projects/{proj}/domains')
    for x in d.get('result') or []:
        print('  ドメイン', x.get('name'), x.get('status'), (x.get('validation_data') or {}).get('status', ''), (x.get('verification_data') or {}).get('status', ''))
    if zid:
        rec = api(f'/zones/{zid}/dns_records?name={host}')
        have = rec.get('result') or []
        print('  DNS', host, [(x['type'], x['content'], x.get('proxied')) for x in have] if have else 'なし', '' if rec.get('success') else err(rec))
        if DO == 'add' and not have:
            c = api(f'/zones/{zid}/dns_records', 'POST', {'type': 'CNAME', 'name': host, 'content': proj + '.pages.dev', 'proxied': True, 'ttl': 1})
            print('  DNS 作成', 'OK' if c.get('success') else err(c))

if DO in ('gate', 'status', 'perm'):
    w = api(f'/accounts/{A}/workers/domains')
    for x in w.get('result') or []:
        print('Worker の入口', x.get('hostname'), x.get('service'))

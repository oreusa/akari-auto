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
# 12/23 関西の公開（Pages の組み立て）が 17:22 から進まず、GitHub の印だけでは理由が見えなかった。どこで止まっているか・今月の回数（無料は月500回まで）を数える。読むだけ。
if DO in ('usage', 'status'):
    import datetime as _d
    for _h, _p in MAP:
        rows, page = [], 1
        month = _d.datetime.utcnow().strftime('%Y-%m')
        while page <= 80:
            r = api(f'/accounts/{A}/pages/projects/{_p}/deployments?per_page=25&page={page}')
            got = r.get('result') or []
            if not r.get('success'): print('公開の記録', _p, '読めない：' + err(r)); break
            rows += got
            if DO != 'status' or not got or got[-1]['created_on'][:7] < month: break  # 毎時は新しい25件だけ
            page += 1
        for x in rows[:4]:
            st = x.get('latest_stage') or {}
            print('公開の記録', _p, x['created_on'][:19], ((x.get('deployment_trigger') or {}).get('metadata') or {}).get('commit_hash', '')[:8], st.get('name'), st.get('status'), str(st.get('started_on'))[:19])
        if DO == 'status': print('公開の回数', _p, month, sum(x['created_on'][:7] == month for x in rows))

# 12/23 組み立てが25分より長く同じ所で動かない時（いつもは3〜4分）だけ、その1件を取りやめて次を進める。本番に出ている物・終わった物には触らない。
if DO == 'tomari':
    import datetime as _d
    for _h, _p in MAP:
        live = ((api(f'/accounts/{A}/pages/projects/{_p}').get('result') or {}).get('canonical_deployment') or {}).get('id')
        for x in (api(f'/accounts/{A}/pages/projects/{_p}/deployments?per_page=25').get('result') or []):
            st = x.get('latest_stage') or {}
            if x['id'] == live or st.get('name') == 'queued' or st.get('status') != 'active' or not st.get('started_on'): continue
            age = (_d.datetime.utcnow() - _d.datetime.strptime(st['started_on'][:19], '%Y-%m-%dT%H:%M:%S')).total_seconds() / 60
            if age < 25: continue
            r = api(f'/accounts/{A}/pages/projects/{_p}/deployments/{x["id"]}/cancel', 'POST')
            print('止まった組み立てを取りやめる', _p, x['created_on'][:19], st['name'], f'{age:.0f}分', 'OK' if r.get('success') else err(r))
    sys.exit(0)

# 12/11 無料の上限（Worker＋Pages Functions 合わせて1日10万回）に当たっていないかを日ごとに数える。読むだけ。
if DO == 'usage':
    import datetime
    t = datetime.datetime.utcnow(); s0 = (t - datetime.timedelta(days=29)).strftime('%Y-%m-%dT00:00:00Z'); e0 = t.strftime('%Y-%m-%dT%H:%M:%SZ')
    def gql(q):
        r = urllib.request.Request('https://api.cloudflare.com/client/v4/graphql', data=json.dumps({'query': q}).encode(), headers={'Authorization': 'Bearer ' + T, 'Content-Type': 'application/json'})
        try: return json.loads(urllib.request.urlopen(r, timeout=60).read())
        except urllib.error.HTTPError as e: return {'errors': [{'message': f'HTTP {e.code} ' + e.read().decode()[:200]}]}
    tot = {}
    for nm, ds, dim in (('Worker', 'workersInvocationsAdaptive', 'scriptName'), ('Pages', 'pagesFunctionsInvocationsAdaptiveGroups', 'scriptName')):
        q = '{viewer{accounts(filter:{accountTag:"%s"}){%s(limit:5000,filter:{datetime_geq:"%s",datetime_leq:"%s"},orderBy:[date_ASC]){sum{requests errors} dimensions{date %s status}}}}}' % (A, ds, s0, e0, dim)
        j = gql(q)
        if j.get('errors'): print(nm, '読めない', str(j['errors'])[:300]); continue
        rows = j['data']['viewer']['accounts'][0][ds]
        for x in rows:
            d = x['dimensions']; k = d['date']
            tot.setdefault(k, {}); tot[k][nm + ':' + d[dim]] = tot[k].get(nm + ':' + d[dim], 0) + x['sum']['requests']
            if d.get('status') not in ('success', None): tot[k]['x:' + nm + ':' + str(d.get('status'))] = tot[k].get('x:' + nm + ':' + str(d.get('status')), 0) + x['sum']['requests']
    for k in sorted(tot):
        v = tot[k]; al = sum(n for kk, n in v.items() if not kk.startswith('x:'))
        print(k, '合計', al, '!! 上限' if al >= 95000 else '', ' '.join(f'{kk}={n}' for kk, n in sorted(v.items(), key=lambda z: -z[1])[:8]))
    # 12/23 8万回を超えた時に「誰が・どのページを」読んでいるかが分からなかった → この24時間の内わけを、読む相手の種類・ページの種類・時間ごとに出す（IP は出さない）
    if zid and not os.environ.get('ALARM'):
        s1 = (t - datetime.timedelta(hours=23, minutes=50)).strftime('%Y-%m-%dT%H:%M:%SZ')
        for nm, dim in (('相手', 'userAgent'), ('ページ', 'clientRequestPath'), ('時', 'datetimeHour')):
            for h, _ in MAP:
                q = '{viewer{zones(filter:{zoneTag:"%s"}){httpRequestsAdaptiveGroups(limit:3000,filter:{datetime_geq:"%s",datetime_leq:"%s",clientRequestHTTPHost:"%s"},orderBy:[count_DESC]){count dimensions{%s}}}}}' % (zid, s1, e0, h, dim)
                j = gql(q)
                if j.get('errors'): print('内わけ', nm, h, '読めない', str(j['errors'])[:200]); continue
                c = {}
                for x in j['data']['viewer']['zones'][0]['httpRequestsAdaptiveGroups']:
                    k = x['dimensions'][dim]
                    if dim == 'clientRequestPath':
                        if k.startswith(('/shin/', '/assets/', '/townnotes/')): k = '（静かな部品）'
                        else: k = '/' + k.split('/')[1] + ('/…' if k.count('/') > 1 else '')
                    elif dim == 'datetimeHour': k = k[5:13]
                    else: k = k[:90] or '（名のらない）'
                    c[k] = c.get(k, 0) + x['count']
                L = sorted(c.items()) if dim == 'datetimeHour' else sorted(c.items(), key=lambda z: -z[1])[:16]
                print('内わけ', nm, h, '／'.join(f'{a} {b}' for a, b in L))
    # 毎時の見張り（jougen.yml）：きょうの分が8万回を超えたら × にする（10万回で HP が止まる）
    kyo = t.strftime('%Y-%m-%d'); n = sum(v for kk, v in tot.get(kyo, {}).items() if not kk.startswith('x:'))
    print('きょう', kyo, n, '回／上限 100000')
    if os.environ.get('ALARM') and n >= 80000: sys.exit(f'!! 無料の上限まで残り {100000 - n} 回（きょう {n} 回）')
    sys.exit(0)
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

"""Workers AI の使った量（Neurons）を時間ごとに出す。枠が0の時の原因を調べる用。"""
import json, os, urllib.request, urllib.error, datetime as D
T = os.environ['CLOUDFLARE_API_TOKEN'].strip(); A = os.environ['CF_ACCOUNT_ID'].strip()
now = D.datetime.utcnow(); s = (now - D.timedelta(hours=48)).strftime('%Y-%m-%dT%H:00:00Z'); e = now.strftime('%Y-%m-%dT%H:%M:%SZ')
q = '{viewer{accounts(filter:{accountTag:"%s"}){aiInferenceAdaptiveGroups(limit:200,filter:{datetime_geq:"%s",datetime_leq:"%s"},orderBy:[datetimeHour_ASC]){count sum{totalNeurons} dimensions{datetimeHour modelId}}}}}' % (A, s, e)
r = urllib.request.Request('https://api.cloudflare.com/client/v4/graphql', data=json.dumps({'query': q}).encode(), headers={'Authorization': 'Bearer ' + T, 'Content-Type': 'application/json'})
try: d = json.loads(urllib.request.urlopen(r, timeout=60).read())
except urllib.error.HTTPError as x: d = {'http': x.code, 'body': x.read()[:500].decode('utf8', 'replace')}
out = []
try:
    for g in d['data']['viewer']['accounts'][0]['aiInferenceAdaptiveGroups']:
        out.append(f"{g['dimensions']['datetimeHour']} {g['dimensions']['modelId']} n={g['count']} neurons={g['sum']['totalNeurons']}")
except Exception: out.append(json.dumps(d, ensure_ascii=False)[:1500])
os.makedirs('shots/ai-art', exist_ok=True); open('shots/ai-art/usage.txt', 'w').write('\n'.join(out)); print('\n'.join(out))

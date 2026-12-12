"""Build true matchday numbers (RD: 'H-A' -> round) for L2 (futboltotal round pages) and Federación
(from federacio/actes/cache.json), and write them into the app as /*RDX*/const RDX={...};/*RDX*/.
Usage: python3 -I rd_build.py <app.html> <ft-ids.json> <fed cache.json> [maxround_L2]"""
import json, re, sys, time, html as H, urllib.request, unicodedata, difflib, subprocess
app, idsf, cachef = sys.argv[1:4]; MAXR = int(sys.argv[4]) if len(sys.argv) > 4 else -1
s = open(app, encoding='utf-8').read()
i = s.find('const DATA={'); j = s.find('\n/*', i)
js = s[i:j] + '\nconsole.log(JSON.stringify(Object.fromEntries(Object.entries(DATA).map(([k,d])=>[k,{T:d.T,RES0:d.RES0,FX:d.FX}]))))'
DATA = json.loads(subprocess.run(['node', '-e', js], capture_output=True, text=True, check=True).stdout)
ids = json.load(open(idsf)); UA = 'Mozilla/5.0 (compatible; Claude-User)'; last = [0.0]
def get(u):
    w = 5.2 - (time.time() - last[0])
    if w > 0: time.sleep(w)
    last[0] = time.time()
    with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': UA}), timeout=60) as r: return r.read().decode('utf-8', 'ignore')
def norm(x):
    x = unicodedata.normalize('NFKD', x).encode('ascii', 'ignore').decode().lower()
    x = re.sub(r'\b(cf|fc|cd|rcd|rc|ud|sd|ad|real|club|c\.f\.|f\.c\.|de|ii|b)\b', ' ', x)
    return re.sub(r'[^a-z0-9]+', ' ', x).strip()
RDX = {}
if '/*RDX*/const RDX=' in s:
    a0 = s.find('/*RDX*/const RDX=') + 17; RDX = json.loads(s[a0:s.find(';/*RDX*/', a0)])
# L2
T = DATA['L2']['T']; pairs = {(r[0], r[1]) for r in DATA['L2']['RES0']}
def code(tid, name):
    k = f'L2:{tid}'
    if k in ids: return ids[k]
    best, sc = None, 0
    for c in T:
        r = max(difflib.SequenceMatcher(None, norm(name), norm(T[c][0])).ratio(), difflib.SequenceMatcher(None, norm(name), norm(T[c][1])).ratio())
        if r > sc: best, sc = c, r
    if sc >= 0.6: ids[k] = best; return best
rd = {}; maxr = MAXR if MAXR >= 0 else max(m[0] for m in DATA['L2']['FX'])
for r in range(1, maxr + 1):
    p = get(f'https://futboltotal.futbol/league/segunda-division/round/regular-season-{r}')
    nft = 0
    for m in re.finditer(r'<a\s[^>]*href="https://futboltotal\.futbol/partido/[^"]*"[^>]*data-status="([A-Z0-9]+)"[^>]*>', p):
        body = p[m.end():p.find('</a>', m.end())]
        tids = list(dict.fromkeys(re.findall(r'teams/(\d+)_', body)))
        hn = re.search(r'home-name">([^<]+)<', body); an = re.search(r'away-name">([^<]+)<', body)
        if len(tids) < 2 or not hn or not an: continue
        h = code(tids[0], H.unescape(hn.group(1).strip())); a = code(tids[1], H.unescape(an.group(1).strip()))
        if h and a and (h, a) in pairs: rd[f'{h}-{a}'] = r; nft += 1
    print('L2 round', r, nft, flush=True)
    if nft == 0 and r > 3: break
miss = [f'{h}-{a}' for h, a in pairs if f'{h}-{a}' not in rd]
print('L2 matched', len(rd), 'of', len(pairs), 'missing', miss[:10])
if not miss and rd: RDX['L2'] = rd
# Federación from crawler cache
fx = json.load(open(cachef))['fx']
for lg in DATA:
    if lg[0] != 'F': continue
    pr = {(r[0], r[1]) for r in DATA[lg]['RES0']}
    T = DATA[lg]['T']; d = {}
    for v in fx.values():
        if v[0] != lg: continue
        if v[2] != v[3]:
            if (v[2], v[3]) in pr: d[f'{v[2]}-{v[3]}'] = v[1]
            continue  # a direct row never goes through the slug guess
        # older cache rows hold the home id twice: take the away team from the url slug
        slug = re.sub(r'-(primera|segunda)-rfef-g\d+-\d+$', '', v[4].rsplit('/', 1)[1]); aw = slug.split('-vs-')[-1].replace('-', ' ')
        cand = [p[1] for p in pr if p[0] == v[2]]
        if not cand: continue
        best = max(cand, key=lambda c: max(difflib.SequenceMatcher(None, norm(aw), norm(T[c][0])).ratio(), difflib.SequenceMatcher(None, norm(aw), norm(T[c][1])).ratio()))
        d.setdefault(f'{v[2]}-{best}', v[1])
    miss = [p for p in pr if f'{p[0]}-{p[1]}' not in d]
    print(lg, len(d), 'of', len(pr), 'missing', len(miss))
    if not miss:
        seen = {}
        for kk, r in d.items():
            for t in kk.split('-'): seen[(r, t)] = seen.get((r, t), 0) + 1
        bad = [x for x, n in seen.items() if n > 1]
        if bad: print(lg, 'NOT written: a team plays twice in one round', bad[:5])
        else: RDX[lg] = d
json.dump(ids, open(idsf, 'w'))
blk = '/*RDX*/const RDX=' + json.dumps(RDX, separators=(',', ':')) + ';/*RDX*/'
if '/*RDX*/' in s:
    a = s.find('/*RDX*/'); b = s.find('/*RDX*/', a + 7) + 7; s = s[:a] + blk + s[b:]
else:
    k = s.find('\n/*FINS*/'); s = s[:k + 1] + blk + '\n' + s[k + 1:]
open(app, 'w', encoding='utf-8').write(s); print('RDX', {k: len(v) for k, v in RDX.items()})

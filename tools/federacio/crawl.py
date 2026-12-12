"""Crawl futboltotal match pages for 1a/2a Federación and keep goal events.
Resumable: state in cache.json (rounds seen, matches parsed). 5 s between requests (crawl-delay).
Usage: python3 -I crawl.py [max_minutes]"""
import json, os, re, sys, time, html, urllib.request
D = os.path.dirname(os.path.abspath(__file__)); C = os.path.join(D, 'cache.json')
UA = 'Mozilla/5.0 (compatible; Claude-User)'
GROUPS = [('F1G1','primera-division-rfef',1),('F1G2','primera-division-rfef',2)] + [(f'F2G{g}','segunda-division-rfef',g) for g in range(1,6)]
st = json.load(open(C)) if os.path.exists(C) else {'rounds': {}, 'fx': {}, 'ev': {}}
end = time.time() + 60 * float(sys.argv[1] if len(sys.argv) > 1 else 9)
last = [0.0]
def get(u):
    w = last[0] + 5 - time.time()
    if w > 0: time.sleep(w)
    last[0] = time.time()
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': UA}), timeout=40)
        return r.read().decode('utf-8', 'ignore')
    except Exception as e:
        print('ERR', u, e, flush=True); return None
def save():
    tmp = C + '.tmp'; json.dump(st, open(tmp, 'w'), ensure_ascii=False); os.replace(tmp, C)
A = re.compile(r'<a[^>]*href="(https://futboltotal\.futbol/partido/[^"]*)"[^>]*id="fixture-(\d+)"[^>]*data-status="([A-Z]+)"[^>]*>(.*?)</a>', re.S)
# 1) round pages: find finished fixtures
for lg, base, g in GROUPS:
    r = st['rounds'].get(lg, 0)
    while time.time() < end:
        r1 = r + 1
        s = get(f'https://futboltotal.futbol/league/{base}/grupo-{g}/round/group-{g}-{r1}')
        if s is None: break
        found = A.findall(s); ft = [x for x in found if x[2] in ('FT', 'AET', 'PEN')]
        for url, fid, stt, body in ft:
            ids = list(dict.fromkeys(re.findall(r'teams/(\d+)_', body)))
            if len(ids) >= 2: st['fx'][fid] = [lg, r1, 't' + ids[0], 't' + ids[1], url]
        if not ft: break  # nothing played yet in this round: stop
        if len(ft) == len(found) and st['rounds'].get(lg, 0) == r1 - 1: st['rounds'][lg] = r1  # contiguous complete rounds are not re-read
        r = r1; save()
    save()
print('fixtures', len(st['fx']), 'rounds', st['rounds'], flush=True)
# 2) match pages
def parse(s):
    t = re.sub(r'<script.*?</script>|<style.*?</style>', '', s, flags=re.S)
    t = html.unescape(re.sub(r'<[^>]+>', '|', t)); t = re.sub(r'\s*\|[\s|]*', '|', t)
    i = t.find('Cronología del partido'); j = t.find('Final del partido', i)
    if i < 0: return None
    seg = t[i:j if j > 0 else i + 20000].split('|'); out = []
    for k, x in enumerate(seg):
        if x.startswith('¡GOL!'):
            mn = seg[k - 2]; team = seg[k - 1]; txt = seg[k + 2] if k + 2 < len(seg) else ''
            out.append([mn, team, txt])
    m = re.search(r'\|([^|]+?) (\d+)-(\d+) ([^|]+?): resultado', t)
    return {'h': m.group(1) if m else '', 'a': m.group(4) if m else '', 'g': out, 'raw': '|'.join(seg)}
todo = [f for f in st['fx'] if f not in st['ev']]
print('todo', len(todo), flush=True)
n = 0
for fid in todo:
    if time.time() > end: break
    s = get(st['fx'][fid][4])
    if s is None: continue
    p = parse(s)
    if p is None: p = {'h': '', 'a': '', 'g': [], 'raw': '', 'none': 1}  # page has no chronology: don't retry
    st['ev'][fid] = p; n += 1
    if n % 10 == 0: save()
save(); print('parsed', n, 'total', len(st['ev']), 'left', len([f for f in st['fx'] if f not in st['ev']]), flush=True)

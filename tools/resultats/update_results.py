"""Fetch finished results for the current rounds of every league in the app from futboltotal.futbol
and write them into the app as `const FINS={...}` (between /*FINS*/ markers).
Usage: python3 update_results.py <app.html> [state.json]
Honours futboltotal's 5 s crawl-delay. Matches not yet in FINS are only added when status is FT/AET/PEN."""
import re, json, sys, time, subprocess, unicodedata, difflib, html as H, os, urllib.request
from datetime import datetime

APP = sys.argv[1]
STATE = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ft-ids.json')
UA = "Mozilla/5.0 (compatible; ysi-results/1.0)"
s = open(APP, encoding='utf-8').read()

# --- read DATA from the app with node
i = s.find('const DATA={'); j = s.find('\n/*', i)
js = s[i:j].replace('const DATA=', 'DATA=', 1)
out = subprocess.run(['node', '-e', js + '\nprocess.stdout.write(JSON.stringify(Object.fromEntries(Object.entries(DATA).map(([k,d])=>[k,{FX:d.FX,T:Object.fromEntries(Object.entries(d.T).map(([c,v])=>[c,[v[0],v[1]]]))}]))))'],
                     capture_output=True, text=True, check=True).stdout
DATA = json.loads(out)

m0 = re.search(r'/\*FINS\*/const FINS=(\{.*?\});/\*FINS\*/', s, flags=re.S)
k0 = re.search(r'/\*KO\*/const KO=(\{.*?\});/\*KO\*/', s, flags=re.S)
KO = json.loads(k0.group(1)) if k0 else {}
FINS = json.loads(m0.group(1)) if m0 else {}
ids = json.load(open(STATE)) if os.path.exists(STATE) else {}

def url(lg, r):
    if lg == 'L1': return f'https://futboltotal.futbol/league/la-liga/round/regular-season-{r}'
    if lg == 'L2': return f'https://futboltotal.futbol/league/segunda-division/round/regular-season-{r}'
    g = int(lg[3:]); base = 'primera-division-rfef' if lg.startswith('F1') else 'segunda-division-rfef'
    return f'https://futboltotal.futbol/league/{base}/grupo-{g}/round/group-{g}-{r}'

last = [0.0]
def get(u):
    w = 5.2 - (time.time() - last[0])
    if w > 0: time.sleep(w)
    last[0] = time.time()
    req = urllib.request.Request(u, headers={'User-Agent': UA})
    try:
        with urllib.request.urlopen(req, timeout=60) as r: return r.read().decode('utf-8', 'ignore')
    except Exception as e:
        print('fetch failed', u, e, file=sys.stderr); return ''

def ld_starts(page):
    """url -> kickoff (unix seconds) from the page's schema.org SportsEvent blocks."""
    out = {}
    for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, flags=re.S):
        try: d = json.loads(b)
        except Exception: continue
        for e in (d if isinstance(d, list) else d.get('@graph', [d]) if isinstance(d, dict) else []):
            if isinstance(e, dict) and e.get('@type') == 'SportsEvent' and e.get('url') and e.get('startDate'):
                try: out[e['url']] = int(datetime.fromisoformat(e['startDate']).timestamp())
                except Exception: pass
    return out

REFS = []  # (time printed on a card, its real UTC kickoff) from every page read in this run

def printed_to_utc(t):
    """Card times are printed in the visitor's time zone (it changes with the server's IP), so read the offset
    from the closest match whose exact time is known. None when there is no such match within 14 days."""
    near = min(REFS, key=lambda x: abs(x[0] - t), default=None)
    return t + near[1] - near[0] if near and abs(near[0] - t) <= 14 * 86400 else None

def parse(page):
    res = []
    ko = ld_starts(page)
    for m in re.finditer(r'<a\s[^>]*href="https://futboltotal\.futbol/partido/([^"]*?)-(\d+)"[^>]*>', page):
        st = re.search(r'data-status="([A-Z0-9]+)"', m.group(0))
        if not st: continue
        body = page[m.end():page.find('</a>', m.end())]
        tids = list(dict.fromkeys(re.findall(r'teams/(\d+)_', body)))
        hn = re.search(r'home-name">([^<]+)<', body); an = re.search(r'away-name">([^<]+)<', body)
        alts = list(dict.fromkeys(re.findall(r'alt="(?:Escudo de )?([^"]+)"', body)))
        sc = re.findall(r'score"><span[^>]*>(\d+)<', body)
        href = re.search(r'href="([^"]+)"', m.group(0)).group(1)
        kt = ko.get(href); pt = None
        dh = re.findall(r'<time datetime="(\d{4}-\d{2}-\d{2})"', page[max(0, m.start() - 20000):m.start()])
        tm = re.search(r'(?:mobile|desktop)-time">\s*(\d{1,2}):(\d{2})\s*<', body)
        if dh and tm:
            try: pt = int(datetime.fromisoformat(f'{dh[-1]}T{int(tm.group(1)):02d}:{tm.group(2)}:00+00:00').timestamp())
            except Exception: pass
        if kt and pt: REFS.append((pt, kt))
        res.append(dict(ko=kt, pt=pt, st=st.group(1), hid=tids[0] if tids else None, aid=tids[1] if len(tids) > 1 else None,
                        hn=H.unescape((hn.group(1) if hn else (alts[0] if alts else '')).strip()),
                        an=H.unescape((an.group(1) if an else (alts[1] if len(alts) > 1 else '')).strip()),
                        hg=int(sc[0]) if len(sc) >= 2 else None, ag=int(sc[1]) if len(sc) >= 2 else None))
    for x in res:
        if not x['ko'] and x['pt']: x['ko'] = printed_to_utc(x['pt'])  # still None: the app keeps the time it had
    return res

def norm(x):
    x = unicodedata.normalize('NFKD', x).encode('ascii', 'ignore').decode().lower()
    x = re.sub(r'\b(cf|fc|cd|rcd|rc|ud|sd|ad|real|club|c\.f\.|f\.c\.|de|ii|b)\b', ' ', x)
    return re.sub(r'[^a-z0-9]+', ' ', x).strip()

def code_for(lg, tid, name, cand, T):
    if lg[0] == 'F': return 't' + tid if tid and ('t' + tid) in T else None
    key = f'{lg}:{tid}'
    if key in ids: return ids[key]
    best, sc = None, 0
    for c in cand:
        r = max(difflib.SequenceMatcher(None, norm(name), norm(T[c][0])).ratio(),
                difflib.SequenceMatcher(None, norm(name), norm(T[c][1])).ratio())
        if r > sc: best, sc = c, r
    if best and sc >= 0.6:
        ids[key] = best; return best
    return None

FT = {'FT', 'AET', 'PEN'}
added = 0
for lg, d in DATA.items():
    fx = d['FX']; T = d['T']; n = len(T)
    fin = FINS.setdefault(lg, {}); kol = KO.setdefault(lg, {})
    cnt = {}
    for r, h, a in fx:
        if f'{h}-{a}' not in fin: cnt[r] = cnt.get(r, 0) + 1
    rounds = []
    ks = sorted(cnt)
    for i, r in enumerate(ks):
        rounds.append(r)
        if cnt[r] >= n // 2:
            if i + 1 < len(ks): rounds.append(ks[i + 1])  # also the round after, for its kickoff times
            break
    for r in rounds:
        pend = [(h, a) for rr, h, a in fx if rr == r and f'{h}-{a}' not in fin]
        if not pend: continue
        page = get(url(lg, r))
        pairs = {(h, a) for rr, h, a in fx if rr == r}; rteams = {x for p in pairs for x in p}
        for m in parse(page):
            if m['ko']:
                h = code_for(lg, m['hid'], m['hn'], rteams, T); a = code_for(lg, m['aid'], m['an'], rteams, T)
                if (h, a) in pairs: kol[f'{h}-{a}'] = m['ko']
            if m['st'] not in FT or m['hg'] is None: continue
            teams = {x for p in pend for x in p}
            h = code_for(lg, m['hid'], m['hn'], teams, T); a = code_for(lg, m['aid'], m['an'], teams, T)
            if (h, a) in pend and f'{h}-{a}' not in fin:
                fin[f'{h}-{a}'] = [m['hg'], m['ag']]; added += 1
                print(lg, f'J{r}', h, a, m['hg'], m['ag'])

kblk = '/*KO*/const KO=' + json.dumps(KO, separators=(',', ':'), ensure_ascii=False) + ';/*KO*/'
if k0: s = s[:k0.start()] + kblk + s[k0.end():]
elif m0: s = s[:m0.start()] + kblk + '\n' + s[m0.start():]
blk = '/*FINS*/const FINS=' + json.dumps(FINS, separators=(',', ':'), ensure_ascii=False) + ';/*FINS*/'
m0 = re.search(r'/\*FINS\*/const FINS=(\{.*?\});/\*FINS\*/', s, flags=re.S)
if m0: s = s[:m0.start()] + blk + s[m0.end():]
else:
    j = s.find('\nconst LG=DATA[LG0]'); s = s[:j + 1] + blk + '\n' + s[j + 1:]
open(APP, 'w', encoding='utf-8').write(s)
json.dump(ids, open(STATE, 'w'), indent=1, ensure_ascii=False)
print('added', added, '· kickoffs', sum(len(v) for v in KO.values()))

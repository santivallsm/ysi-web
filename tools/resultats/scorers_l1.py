"""Scorers per team for 1a (LaLiga) from futboltotal's estadisticas pages (source API-Sports).
Writes /*SCL1*/const SCL1={code:[[name,goals,assists,pens],...]};/*SCL1*/ into the app. 5 s crawl-delay."""
import re, sys, json, time, html, urllib.request, subprocess, unicodedata, difflib
APP = sys.argv[1]; UA = "Mozilla/5.0 (compatible; ysi-results/1.0)"
s = open(APP, encoding='utf-8').read()
i = s.find('const DATA={'); j = s.find('\n/*FINS*/')
T = json.loads(subprocess.run(['node', '-e', s[i:j].replace('const DATA=', 'DATA=', 1) + '\nprocess.stdout.write(JSON.stringify(DATA.L1.T))'], capture_output=True, text=True, check=True).stdout)
def norm(x):
    x = unicodedata.normalize('NFKD', x).encode('ascii', 'ignore').decode().lower()
    x = re.sub(r'\b(cf|fc|cd|rcd|rc|ud|sd|ad|ca|club|c\.f\.|f\.c\.|de|rc\.d\.)\b', ' ', x)
    return re.sub(r'[^a-z0-9]+', ' ', x).strip()
cache = {}
def code(team):
    if team in cache: return cache[team]
    n = norm(team)
    for k, v in {'coruna': 'DEP', 'alaves': 'ALA', 'atletico': 'ATM', 'athletic': 'ATH', 'betis': 'BET', 'rayo': 'RAY', 'racing': 'RAC'}.items():
        if k in n: cache[team] = v; return v
    best, sc = None, 0
    for c, v in T.items():
        r = max(difflib.SequenceMatcher(None, norm(team), norm(v[0])).ratio(), difflib.SequenceMatcher(None, norm(team), norm(v[1])).ratio())
        if r > sc: best, sc = c, r
    cache[team] = best if sc >= 0.55 else None
    return cache[team]
out = {}; page = 1; last = 0
while page <= 15:
    time.sleep(max(0, 5.2 - (time.time() - last))); last = time.time()
    u = 'https://futboltotal.futbol/league/la-liga/estadisticas' + (f'?players_page={page}' if page > 1 else '')
    t = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': UA}), timeout=60).read().decode('utf-8', 'ignore')
    t = re.sub(r'<script.*?</script>|<style.*?</style>', '', t, flags=re.S); t = re.sub(r'<[^>]+>', '|', t); t = html.unescape(re.sub(r'\|+\s*', '|', t))
    a = t.find('Ataque y creación|Participación'); b = t.find('|Mostrando', a)
    seg = t[a:b].split('|'); k = seg.index('Valoración') + 1; rows = seg[k:]
    n0 = 0
    for r in range(0, len(rows) - 12, 13):
        name, team, pj, mins, g, ast = rows[r:r + 6]; pens = rows[r + 10]
        try: g = int(g)
        except ValueError: g = 0
        try: ast = int(ast)
        except ValueError: ast = 0
        try: pens = int(pens)
        except ValueError: pens = 0
        if g == 0: n0 += 1; continue
        c = code(team.strip())
        if c: out.setdefault(c, []).append([name.strip(), g, ast, pens])
    print('page', page, 'rows', len(rows) // 13, 'zero-goal', n0, flush=True)
    if n0 >= 5 or len(rows) < 13 * 10: break
    page += 1
for c in out: out[c].sort(key=lambda x: (-x[1], -x[2], x[0]))
blk = '/*SCL1*/const SCL1=' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ';/*SCL1*/'
m = re.search(r'/\*SCL1\*/.*?/\*SCL1\*/', s, flags=re.S)
s = s[:m.start()] + blk + s[m.end():] if m else s.replace('\n/*FINS*/', '\n' + blk + '\n/*FINS*/', 1)
open(APP, 'w', encoding='utf-8').write(s)
print({c: sum(x[1] for x in v) for c, v in out.items()}, 'unmatched', [k for k, v in cache.items() if not v])

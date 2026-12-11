#!/usr/bin/env python3
"""Hard-rule checks for Mount Mirvu puzzles. Usage: python3 tools/check_puzzles.py [--from N] [index.html]
Exit code 1 if any ERROR. WARN lines need a human/reviewer look. Checks only puzzles with index >= N (default 0);
duplicate-answer check always runs across the whole file."""
import re, sys, subprocess, tempfile, collections
args = sys.argv[1:]; start = 0; path = 'index.html'
while args:
    a = args.pop(0)
    if a == '--from': start = int(args.pop(0))
    else: path = a
s = open(path, encoding='utf-8').read()
errs, warns = [], []
lab = s[s.index('var LABELS'):s.index('};', s.index('var LABELS'))]
keys = set(re.findall(r"(\w+): '", lab))
body = s[s.index('var PUZZLES'):]
ps = re.findall(r"\{ (?:(?:theme: '\w+'|note: \{(?:[^{}']|'(?:[^'\\]|\\.)*')*\}), )*words: \[(.*?)\],\s*edges: \[(.*?)\] \}", body, re.S)
BRIT = 'colour armour theatre harbour centre grey favour honour neighbour flavour labour odour metre litre fibre'.split()
allw = []
for n, (w, e) in enumerate(ps):
    rows = re.findall(r"\['([A-Z]+)', (null|'(?:[^'\\]|\\.)*'), 2, (\d)\]", w)
    ans = [r[0] for r in rows]; allw += ans
    if n < start: continue
    E = lambda m: errs.append('ERROR #%d %s: %s' % (n, '>'.join(ans), m))
    W = lambda m: warns.append('WARN  #%d %s: %s' % (n, '>'.join(ans), m))
    if len(rows) != 6: E('needs 6 words'); continue
    if [int(r[2]) for r in rows] != list(range(6)): E('rows must be 0..5 in order')
    clues = []
    for a, c, r in rows:
        r = int(r)
        if r in (0, 5):
            if c != 'null': E('%s is an end word, clue must be null' % a)
        else:
            if c == 'null': E('%s needs a clue' % a); continue
            c = c[1:-1].replace("\\'", "'"); clues.append((a, c))
            if c.count(', or ') != 1: E('%s clue needs exactly one ", or ": %s' % (a, c))
        if not (3 <= len(a) <= 11): E('%s length %d outside 3-11' % (a, len(a)))
    if sum('?' in c for _, c in clues) > 1: E('more than one question mark')
    ed = re.findall(r"\['([A-Z]+)','([A-Z]+)','(\w+)'\]", e)
    if len(ed) != 5: E('needs 5 edges')
    for i, (x, y, k) in enumerate(ed):
        if i < 5 and (x, y) != (ans[i], ans[i + 1]): E('edge %d should link %s>%s' % (i, ans[i], ans[i + 1]))
        if k not in keys: E('unknown link label %s' % k)
    for a, c in clues:
        toks = re.findall(r"[a-z]+", c.lower())
        for b in ans:
            bl = b.lower()
            for t in toks:
                if len(bl) >= 3 and t.startswith(bl): E('%s clue contains answer/stem %s: %s' % (a, b, c))
                elif len(t) >= 4 and bl.startswith(t) and len(t) >= len(bl) - 3: W('%s clue may leak stem of %s: %s' % (a, b, c))
        for t in toks:
            if t in BRIT: W('%s clue uses British spelling %s' % (a, t))
dups = [w for w, c in collections.Counter(allw).items() if c > 1]
if dups: errs.append('ERROR duplicate answer words across file: %s' % dups)
m = max(re.findall(r'<script>(.*?)</script>', s, re.S), key=len)
f = tempfile.NamedTemporaryFile('w', suffix='.js', delete=False); f.write(m); f.close()
r = subprocess.run(['node', '--check', f.name], capture_output=True, text=True)
if r.returncode: errs.append('ERROR script syntax: ' + r.stderr[:300])
print('puzzles in file: %d (checked from #%d)' % (len(ps), start))
print('\n'.join(errs + warns) or 'all hard checks passed')
sys.exit(1 if errs else 0)

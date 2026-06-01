import re, sys
from pathlib import Path
root = Path(sys.argv[1]) if len(sys.argv)>1 else Path('backend/templates')
pat = re.compile(r"{%\s*block\s+(\w+)\s*%}")
errors = []
for p in root.rglob('*.html'):
    text = p.read_text(encoding='utf-8', errors='ignore')
    seen = {}
    for name in pat.findall(text):
        seen[name] = seen.get(name, 0) + 1
    dup = {k:v for k,v in seen.items() if v > 1}
    if dup:
        errors.append((p, dup))
if errors:
    print('DUPLICATE TEMPLATE BLOCKS FOUND:')
    for p, dup in errors:
        print(f'{p}: {dup}')
    raise SystemExit(1)
print('Template block scan OK:', root)

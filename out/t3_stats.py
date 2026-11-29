import csv
from decimal import Decimal

rows = []
with open('./fixture/data.csv', encoding='utf-8') as f:
    for r in csv.DictReader(f):
        rows.append((r['id'], r['region'], Decimal(r['amount'])))

east_total = sum((a for _, reg, a in rows if reg == '华东'), Decimal('0'))

# top 3 by amount desc, tie-break by id asc
top3 = [i for i, _, _ in sorted(rows, key=lambda r: (-r[2], r[0]))[:3]]

import json
out = {'east_total': float(east_total.quantize(Decimal('0.01'))), 'top3': top3}
with open('./out/t3.json', 'w', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False, indent=2)
print(json.dumps(out, ensure_ascii=False))

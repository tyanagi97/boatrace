import sys,re
# usage: mk.py out header < pairs ; input lines: summary row strings and detail row strings ("着順 ...")
out,header=sys.argv[1],sys.argv[2]
L=[l.strip() for l in sys.stdin if l.strip()]
res=['H:'+header]
for l in L:
    if l.startswith('着順'): res.append('D:'+l)
    else:
        m=re.match(r'(\d+R)\s+(.*?)\s*(?:\d - \d - \d |— — — )',l)
        res.append('R:'+m.group(1)+(' '+m.group(2) if m.group(2) else ''))
open(out,'w').write('\n'.join(res)+'\n')
print(out,sum(1 for r in res if r.startswith('D:')))

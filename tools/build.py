import sys, json, glob, re
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parse

ALL = ['桐生','戸田','江戸川','平和島','多摩川','浜名湖','蒲郡','常滑','津','三国','びわこ','住之江','尼崎','鳴門','丸亀','児島','宮島','徳山','下関','若松','芦屋','福岡','唐津','大村']
D8 = sys.argv[1]  # 例 20261213
SRC = sys.argv[2] if len(sys.argv) > 2 else '/home/claude/r' + D8[4:]
OUT = sys.argv[3] if len(sys.argv) > 3 else '/home/claude/out'
venues = {}

for f in glob.glob(SRC + '/*.txt'):
    h, r = parse.load_file(f); venues[r[0]['venue']] = (h, r)

DATE = f'{D8[:4]}-{D8[4:6]}-{D8[6:]}'
ORDER = [v for v in ALL if v in venues]
def num(s):
    try: return float(s)
    except: return None

# ---- text (Edogawa format) ----
out = []
for v in ORDER:
    h, races = venues[v]
    out.append(h); out.append('R\t3連単\t払戻\t人気\t決まり手')
    for x in races:
        tt = [p for p in x['pays'] if p[0] == '3連単']
        t = tt[0] if tt else ('3連単', '—', '不成立', '')
        out += [x['rno'], x['rname'], f"{t[1]}\t{t[2]}\t{t[3]}\t{x['tech']}", f"着順 {x['tech']}{('・'+x['dist']) if x['dist'] else ''}", '',
                '着\t枠\t選手\t進入\tST\t展示\tモーター\tボート\tタイム']
        for w in x['rows']:
            out.append('\t'.join([w['fin'], w['waku'], f"{w['name']} {w['reg']}", w['course'], w['st'], w['ex'], w['motor'], w['boat'], w['time']]))
        out += [f"払戻 {x['weather']}", '', '券種\t組番\t払戻\t人気']
        last = None
        for p in x['pays']:
            lab = p[0] if p[0] != last else ''
            last = p[0]
            out.append('\t'.join([lab, p[1], p[2], p[3]]) if lab else '\t'.join([p[1], p[2], p[3]]))
    out.append('')
open(f'{OUT}/全場レース結果_{D8}.txt', 'w', encoding='utf-8').write('\n'.join(out))

# ---- refs JSON ----
refs = []
skipped = []
for v in ORDER:
    h, races = venues[v]
    for x in races:
        rows = x['rows']
        tt = [p for p in x['pays'] if p[0] == '3連単']
        if not tt:
            skipped.append(f"{v} {x['rno']}"); continue
        t = tt[0]
        pay = int(t[2].replace(',', '').replace('円', ''))
        pop = int(t[3]) if t[3] else 0
        fin = {w['waku']: w['fin'] for w in rows}
        fd = lambda k: fin[k] if re.fullmatch(r'[1-6]', fin[k]) else ''
        crs = [w for w in rows if re.fullmatch(r'[1-6]', w['course'])]
        entry = ''
        if len(crs) == 6:
            s = ''.join(w['waku'] for w in sorted(crs, key=lambda w: int(w['course'])))
            entry = s[:3] + '/' + s[3:]
        exs = [w for w in rows if num(w['ex']) is not None]
        ex = min(exs, key=lambda w: (num(w['ex']), int(w['course']) if w['course'].isdigit() else 9)) if exs else None
        sts = [w for w in rows if re.fullmatch(r'\d\.\d\d', w['st'])]
        st = min(sts, key=lambda w: (float(w['st']), int(w['course']))) if sts else None
        win = [w for w in rows if w['fin'] == '1'][0]
        res = t[1]
        top3 = res.split('-')
        tags = []
        if x['tech'] == '逃げ': tags.append('#イン逃げ')
        else: tags.append('#' + x['tech'])
        if pay >= 10000: tags.append('#万舟')
        if '1' not in top3: tags.append('#1号艇飛び')
        if pop and pop <= 3: tags.append('#本命決着')
        summary = f"{win['waku']}号艇（{win['course']}コース）が{x['tech']}で1着。2着{top3[1]}号艇、3着{top3[2]}号艇。"
        refs.append(dict(
            id=f"d{D8}_{v}_{x['rno']}", date=DATE, venue=v, raceNum=x['rno'],
            condition=x['weather'][:30], race=f"{v} {x['rno']} {x['rname']}".strip(),
            entry=entry, result=res, technique=x['tech'], payoutPer100=pay,
            popularity=f"{pop}番人気" if pop else '', preRaceNote='', summary=summary, tags=tags[:4],
            exTop=ex['waku'] if ex else '', exTopFinish=fd(ex['waku']) if ex else '',
            stTop=st['waku'] if st else '', stTopFinish=fd(st['waku']) if st else ''))

backup = dict(app='boatrace-pro-analyst', version=1, savedAt=f'{DATE}T23:00:00+09:00',
              history=[], refs=refs, races={})
open(f'{OUT}/参考レース_{D8}_全場.json', 'w', encoding='utf-8').write(json.dumps(backup, ensure_ascii=False))
print('skipped', skipped); print(len(refs), sum(1 for r in refs if r['payoutPer100'] >= 10000), 'man')


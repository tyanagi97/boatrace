import re, json, sys, glob, os

TYPES2 = ['3連単','3連複','2連単','2連複','拡連複']
TYPES1 = ['単勝','複勝']

def parse_pays(rest):
    t = rest.split()
    i = 0; cur = None; out = []
    while i < len(t):
        if t[i] in TYPES2 + TYPES1:
            cur = t[i]; i += 1; continue
        if cur in TYPES2:
            combo = [t[i]]; i += 1
            while i+1 < len(t) and t[i] == '-':
                combo.append(t[i+1]); i += 2
            yen = t[i]; i += 1
            pop = ''
            if i < len(t) and re.fullmatch(r'\d+', t[i]) and not (i+1 < len(t) and t[i+1] == '-'):
                pop = t[i]; i += 1
            out.append((cur, '-'.join(combo), yen, pop))
        elif cur in TYPES1:
            n = t[i]; yen = t[i+1]; i += 2
            out.append((cur, n, yen, ''))
        else:
            raise ValueError('bad pays: ' + rest)
    return out

ROW = re.compile(r'(\S+) ([1-6]) ((?:[^\s\d—]+ ){1,3})(\d{4}) (\S+) (\S+) (\S+) (\d+|—) (\d+|—) (\S+)')

def parse_D(d):
    m = re.match(r'着順 (\S+?)(?:・(\d+m))? 着 枠 選手 進入 ST 展示 モーター ボート タイム (.*?) 払戻 (.+?) 券種 組番 払戻 人気 (.*)$', d)
    if not m: raise ValueError('bad D: ' + d[:80])
    tech, dist, rows_s, weather, pays_s = m.groups()
    rows = []
    for r in ROW.finditer(rows_s + ' '):
        fin, waku, name, reg, course, st, ex, motor, boat, tm = r.groups()
        rows.append(dict(fin=fin, waku=waku, name=name.strip(), reg=reg, course=course, st=st, ex=ex, motor=motor, boat=boat, time=tm))
    if len(rows) != 6: raise ValueError('rows %d: %s' % (len(rows), rows_s))
    return dict(tech=tech, dist=dist, weather=weather, rows=rows, pays=parse_pays(pays_s))

def load_file(path):
    venue_header = None; races = []; cur = None
    for line in open(path, encoding='utf-8'):
        line = line.rstrip('\n')
        if line.startswith('H:'): venue_header = line[2:]
        elif line.startswith('S:'):
            s = line[2:]; m = re.match(r'(\d+R) (.*?) ([1-6] - [1-6] - [1-6]) ', s)
            cur = dict(rno=m.group(1), rname=m.group(2))
        elif line.startswith('R:'):
            p = line[2:].split(' ', 1); cur = dict(rno=p[0], rname=p[1] if len(p) > 1 else '')
        elif line.startswith('D:'):
            cur.update(parse_D(line[2:])); races.append(cur)
    venue = venue_header.split(' ')[0]
    for r in races: r['venue'] = venue
    return venue_header, races

def load_paste(path):
    L = [x.rstrip('\n') for x in open(path, encoding='utf-8')]
    header = L[0]; venue = header.split(' ')[0]
    races = []; i = 2
    while i < len(L):
        if re.fullmatch(r'\d+R', L[i]):
            r = dict(rno=L[i], rname=L[i+1], venue=venue)
            m = re.match(r'着順 (\S+)・(\d+m)', L[i+3]); r['tech'], r['dist'] = m.groups()
            j = i + 6; rows = []
            while not L[j].startswith('払戻'):
                f = L[j].split('\t')
                nm = f[2].rsplit(' ', 1)
                rows.append(dict(fin=f[0], waku=f[1], name=nm[0], reg=nm[1], course=f[3], st=f[4], ex=f[5], motor=f[6], boat=f[7], time=f[8]))
                j += 1
            r['weather'] = L[j].replace('払戻 ', '', 1); j += 3
            pays = []; cur = None
            while j < len(L) and not re.fullmatch(r'\d+R', L[j]):
                f = L[j].split('\t')
                if f[0] in TYPES2 + TYPES1: cur = f[0]; f = f[1:]
                pays.append((cur, f[0], f[1], f[2] if len(f) > 2 else ''))
                j += 1
            r['rows'] = rows; r['pays'] = pays; races.append(r); i = j
        else: i += 1
    return header, races

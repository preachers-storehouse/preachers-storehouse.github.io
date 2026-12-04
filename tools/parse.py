import re, json, os, sys
sys.path.insert(0, '/home/claude/build')
from books import BOOKS, EXTRA
SRC = sys.argv[1]; OUT = sys.argv[2]
NUMBERED = {"samuel":8,"sam":8,"sa":8,"sm":8,"kings":10,"kgs":10,"ki":10,"kg":10,"chronicles":12,"chron":12,"chr":12,"ch":12,"corinthians":45,"cor":45,"co":45,"thessalonians":51,"thess":51,"thes":51,"th":51,"timothy":53,"tim":53,"ti":53,"tm":53,"peter":59,"pet":59,"pe":59,"pt":59,"john":62,"jn":62,"jhn":62,"joh":62}
NAMES = {}
for i,b in enumerate(BOOKS):
    if not b[0].isdigit(): NAMES[b.lower()] = i
for k,v in EXTRA.items():
    if k not in ("sam","kgs","ki","chron","chr","ch","cor","thess","th","thes","tim","ti","pet","pe","pt"): NAMES[k]=v
NAMES["psalm"]=18; NAMES["song of solomon"]=21
for k,v in {"phillipians":49,"phillippians":49,"philipians":49,"ephesian":48,"psalms":18,"revelations":65,"proverb":19}.items(): NAMES[k]=v
NUMBERED.update({"corintians":45,"corinthian":45,"thessalonian":51,"timothey":53})
ROMAN = {"i":1,"ii":2,"iii":3,"first":1,"second":2,"third":3,"1st":1,"2nd":2,"3rd":3}
def book_of(name):
    n = name.lower().strip().rstrip('.').strip()
    n = re.sub(r'\s+',' ',n)
    m = re.match(r'^(?:([123])\s*\.?\s*|(i{1,3}|first|second|third|1st|2nd|3rd)(?:\s+|\.\s*))([a-z ]+)$', n)
    if m:
        num = int(m.group(1)) if m.group(1) else ROMAN[m.group(2)]
        base = m.group(3).strip().rstrip('.')
        if base in NUMBERED:
            b = NUMBERED[base]
            if b == 62: return 61+num if num<=3 else None
            return b + num - 1 if num<=2 else None
        return None
    return NAMES.get(n)
REF = re.compile(r"((?:[123]|I{1,3}|First|Second|Third)?\s*[A-Za-z][A-Za-z .]*?)\s*\.?\s*(\d+)(?::(\d+))?(?:\s*[-–]\s*(\d+)(?::(\d+))?)?")
def parse_refs(s):
    refs = []; last = None
    for part in re.split(r'[;,&]|\band\b', s or ''):
        part = part.strip()
        if not part: continue
        m = REF.match(part)
        if m:
            b = book_of(m.group(1))
            if b is None:
                continue
            c1 = int(m.group(2)); c2 = c1
            if m.group(4):
                if m.group(5): c2 = int(m.group(4))      # 3:16-4:2
                elif not m.group(3): c2 = int(m.group(4)) # chapters 5-6
            last = b
            if c2 < c1: c2 = c1
            refs.append([b, c1, min(c2, c1+30)])
        else:
            b = book_of(part)
            if b is None:
                b = book_of(re.sub(r'[:\s]*(overview|intro|introduction|time ?line)\b.*$','',part,flags=re.I))
            if b is not None:
                refs.append([b, 0, 0]); last=b
            elif last is not None and re.match(r'^\d+(:\d+)?', part):
                c = int(re.match(r'^(\d+)', part).group(1))
                # bare "17" after "John 3:16" is a verse, only count if it has ':'
                if ':' in part: refs.append([last, c, c])
    # dedupe
    out=[]
    for r in refs:
        if r not in out: out.append(r)
    return out

FIELDS_I = ["TITLE","AUTHOR","TOPICS","SOURCE"]
FIELDS_S = ["TITLE","PREACHER","SCRIPTURE","KEY IDEAS","LOCATION"]
def parse_file(path, kind):
    fields = FIELDS_I if kind=='i' else FIELDS_S
    lines = open(path, encoding='utf-8', errors='replace').read().split('\n')
    starts = [i for i in range(len(lines)-1) if lines[i].startswith('## ') and lines[i+1].startswith('TITLE:')]
    heads = sum(1 for l in lines if l.startswith('## '))
    items = []
    for k, st in enumerate(starts):
        end = starts[k+1] if k+1 < len(starts) else len(lines)
        blk = lines[st+1:end]
        meta = {}; j = 0
        while j < len(blk) and j < len(fields)+2:
            m = re.match(r'^([A-Z ]+):\s?(.*)$', blk[j])
            if m and m.group(1) in fields:
                meta[m.group(1)] = m.group(2).strip(); j += 1
            else: break
        body = blk[j:]
        while body and body[-1].strip() in ('', '---'): body.pop()
        while body and not body[0].strip(): body.pop(0)
        text = '\n'.join(l.rstrip() for l in body)
        text = re.sub(r'\n{3,}', '\n\n', text)
        items.append((meta, text))
    return items, heads, len(starts)

def main():
    stats = {}
    allitems = {'i':[], 's':[]}
    for f in sorted(os.listdir(SRC)):
        kind = 'i' if f.startswith('illustrations') else 's'
        items, heads, n = parse_file(os.path.join(SRC,f), kind)
        stats[f] = {'h2':heads,'entries':n}
        allitems[kind].extend(items)
        print(f, heads, n, flush=True)
    os.makedirs(os.path.join(OUT,'data','text'), exist_ok=True)
    unparsed_scr = 0; scr_total = 0
    for kind in 'is':
        items = allitems[kind]
        # sort by title for stable order
        items.sort(key=lambda x: (x[0].get('TITLE','').lower().lstrip('"\'#').strip()))
        idx = []
        shard = []; shard_bytes = 0; sid = 0
        def flush():
            nonlocal shard, shard_bytes, sid
            if shard:
                with open(os.path.join(OUT,'data','text',f'{kind}{sid:04d}.json'),'w',encoding='utf-8') as fh:
                    json.dump(shard, fh, ensure_ascii=False, separators=(',',':'))
                sid += 1; shard = []; shard_bytes = 0
        for n,(meta,text) in enumerate(items):
            if shard and shard_bytes + len(text.encode()) > 1_800_000: flush()
            pos = len(shard); shard.append(text); shard_bytes += len(text.encode())
            if kind=='i':
                e = {'t':meta.get('TITLE',''),'a':meta.get('AUTHOR',''),'k':meta.get('TOPICS',''),'o':meta.get('SOURCE','')}
                refs=[]
            else:
                scr = meta.get('SCRIPTURE','')
                refs = parse_refs(scr)
                if scr: scr_total += 1
                if scr and not refs: unparsed_scr += 1
                e = {'t':meta.get('TITLE',''),'a':meta.get('PREACHER',''),'s':scr,'k':meta.get('KEY IDEAS',''),'o':meta.get('LOCATION','')}
            e = {k:v for k,v in e.items() if v}
            e['x'] = [sid, pos]
            if refs: e['r'] = refs
            idx.append(e)
        flush()
        # split index into parts < ~8MB
        parts = []; cur=[]; cb=0; pn=0
        for e in idx:
            sz = len(json.dumps(e, ensure_ascii=False))
            if cur and cb+sz > 6_000_000:
                parts.append(cur); cur=[]; cb=0
            cur.append(e); cb+=sz
        if cur: parts.append(cur)
        for p, part in enumerate(parts):
            with open(os.path.join(OUT,'data',f'index-{kind}{p}.json'),'w',encoding='utf-8') as fh:
                json.dump(part, fh, ensure_ascii=False, separators=(',',':'))
        stats[kind] = {'count':len(items),'index_parts':len(parts),'shards':sid}
    stats['scripture_with_text']=scr_total; stats['scripture_unparsed']=unparsed_scr
    meta = {'names':NAMES,'numbered':NUMBERED,'books':BOOKS,'parts':{k:stats[k]['index_parts'] for k in 'is'},'counts':{k:stats[k]['count'] for k in 'is'}}
    with open(os.path.join(OUT,'data','meta.json'),'w') as fh: json.dump(meta, fh)
    with open('/home/claude/build/stats.json','w') as fh: json.dump(stats, fh, indent=1)
    print(json.dumps(stats, indent=1))
main()

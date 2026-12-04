import re, sys, json, os, collections, unicodedata, array, time
REPO=os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SRC_DIR=sys.argv[1] if len(sys.argv)>1 else 'Kerux Export Backup 2026-08-10'
sys.argv=['x',SRC_DIR,'/tmp/none']
src=open(REPO+'/tools/parse.py').read().replace("sys.path.insert(0, '/home/claude/build')","sys.path.insert(0, '%s/tools')"%REPO).replace('\nmain()','\n')
exec(src)
t0=time.time()
items={'i':[],'s':[]}
for f in sorted(os.listdir(SRC)):
    k='i' if f.startswith('illustrations') else 's'
    it,_,_=parse_file(os.path.join(SRC,f),k); items[k]+=it
for k in 'is':
    items[k].sort(key=lambda x: (x[0].get('TITLE','').lower().lstrip('"\'#').strip()))
# verify alignment with the published index
for k in 'is':
    meta=json.load(open(REPO+'/data/meta.json'))
    idx=[]
    for p in range(meta['parts'][k]): idx+=json.load(open(f'{REPO}/data/index-{k}{p}.json'))
    assert len(idx)==len(items[k]),(k,len(idx),len(items[k]))
    bad=sum(1 for e,(m,_) in zip(idx,items[k]) if e.get('t','')!=m.get('TITLE',''))
    print(k,'aligned, mismatched titles:',bad, flush=True)
    if k=='s': SIDX=idx
NS=len(items['s'])
print('parsed',time.time()-t0,flush=True)

STOP=set("""a about above after again against all am an and any are as at be because been before being below between both but by can could did do does doing down during each few for from further had has have having he her here hers herself him himself his how i if in into is it its itself just me more most my myself no nor not now of off on once only or other our ours ourselves out over own same she should so some such than that the their theirs them themselves then there these they this those through to too under until up very was we were what when where which while who whom why will with would you your yours yourself yourselves us also let unto ye thee thou thy hath shall""".split())
TOK=re.compile(r"[a-z0-9]+(?:'[a-z]+)*")
def norm(s):
    s=s.lower().replace('’',"'").replace('‘',"'")
    s=unicodedata.normalize('NFD',s)
    return ''.join(c for c in s if not unicodedata.combining(c))
def stem(t):
    if t.endswith("'s"): t=t[:-2]
    t=t.replace("'",'')
    if len(t)>3 and t.endswith('s') and not t.endswith(('ss','us','is')): t=t[:-1]
    return t
def terms(s):
    out=set()
    for t in TOK.findall(norm(s)):
        t=stem(t)
        if len(t)<2 or len(t)>24 or t in STOP: continue
        if t.isdigit() and len(t)>4: continue
        out.add(t)
    return out
post=collections.defaultdict(lambda: array.array('I'))
g=0
for k in 'si':
    for m,text in items[k]:
        s=' '.join(m.values())+' '+text
        for t in terms(s): post[t].append(g)
        g+=1
    print(k,'indexed',len(post),time.time()-t0,flush=True)
def b36(n):
    d='0123456789abcdefghijklmnopqrstuvwxyz'; s=''
    while True:
        s=d[n%36]+s; n//=36
        if not n: return s
def fnv(t):
    h=0x811c9dc5
    for c in t.encode():
        h^=c; h=(h*0x01000193)&0xffffffff
    return h
enc={}
total=0; npost=0
for t,arr in post.items():
    prev=0; parts=[]
    for x in arr: parts.append(b36(x-prev)); prev=x
    s=','.join(parts); enc[t]=s; total+=len(s)+len(t)+6; npost+=len(arr)
print('terms',len(enc),'postings',npost,'bytes',total,flush=True)
NB=1
while total/NB>400_000: NB*=2
buckets=[dict() for _ in range(NB)]
for t,s in enc.items(): buckets[fnv(t)%NB][t]=s
os.makedirs(REPO+'/data/words',exist_ok=True)
sizes=[]
for b,d in enumerate(buckets):
    with open(f'{REPO}/data/words/{b:04d}.json','w') as fh: json.dump(d,fh,separators=(',',':'))
    sizes.append(os.path.getsize(f'{REPO}/data/words/{b:04d}.json'))
print('buckets',NB,'max',max(sizes),'sum',sum(sizes),flush=True)
json.dump({'nb':NB,'ns':NS,'stop':sorted(STOP)},open(REPO+'/data/words.json','w'))

# ---------- series ----------
B1=re.compile(r"(?:sermon|message|lesson|study|part|no\.?)\s*#?\s*(\d+)\s*(?:of\s*\d+\s*)?(?:in|from)\s+(?:the|a|our)?\s*(?:series\s+(?:on|in|of)\s+)?[\"“']?([^\"”\n#,]{3,70}?)[\"”']?\s*(?:series|$)",re.I)
B2=re.compile(r"sermon in (?:the |a |our )?(?:series (?:on |in |of |called |entitled )?)?[\"“']?([^\"”\n#]{3,70}?)[\"”']?,?\s*(?:series)?,?\s*#\s*(\d+)",re.I)
T2=re.compile(r"^(.+?)[\s,:\-–(]+(?:part|pt\.?|no\.?|#)\s*(\d+)\)?\s*$",re.I)
def pnorm(p): return re.sub(r'[^a-z]','',re.sub(r'^(rev\.?|dr\.?|pastor|mr\.?|the)\s+','',p.lower().strip()))
def snorm(s): return re.sub(r'[^a-z0-9]','',s.lower().replace('the ',''))
groups={}
for n,(m,text) in enumerate(items['s']):
    pr=m.get('PREACHER','').strip()
    if not pr or pr.lower() in ('unknown','(unknown)'): continue
    head='\n'.join(text.split('\n')[:25])
    name=part=None
    a=B2.search(head)
    if a: name,part=a.group(1),a.group(2)
    else:
        a=B1.search(head)
        if a: name,part=a.group(2),a.group(1)
        else:
            a=T2.match(m.get('TITLE',''))
            if a: name,part=a.group(1),a.group(2)
    if not name: continue
    name=name.strip(' -–:,.()"\'')
    if len(name)<3: continue
    key=(pnorm(pr),snorm(name))
    gr=groups.setdefault(key,{'n':name,'p':pr,'m':{}})
    gr['m'].setdefault(n,int(part))
series=[]
inexp={}
for key,gr in groups.items():
    if len(gr['m'])<2: continue
    mem=sorted(gr['m'].items(),key=lambda x:(x[1],items['s'][x[0]][0].get('TITLE','')))
    ids=[x[0] for x in mem]
    books=collections.Counter(r[0] for i in ids for r in SIDX[i].get('r',[]))
    b=books.most_common(1)[0][0] if books else -1
    series.append({'k':'e','n':gr['n'],'p':gr['p'],'b':b,'m':ids})
    for i in ids: inexp[i]=len(series)-1
ne=len(series)
inf=collections.defaultdict(list)
for n,e in enumerate(SIDX):
    pr=e.get('a','').strip()
    if not pr or pr.lower() in ('unknown','(unknown)'): continue
    r=e.get('r')
    if not r or r[0][1]==0: continue
    vm=re.search(r'\d+\s*:\s*(\d+)',e.get('s',''))
    inf[(pnorm(pr),r[0][0])].append((r[0][1],int(vm.group(1)) if vm else 0,e.get('t',''),n,pr))
for (pk,b),lst in inf.items():
    if len(lst)<3: continue
    if len(set(x[0] for x in lst))<3: continue
    lst.sort()
    ids=[x[3] for x in lst]
    c=collections.Counter(inexp.get(i) for i in ids)
    top,cnt=c.most_common(1)[0]
    if top is not None and cnt>=0.8*len(ids): continue
    series.append({'k':'i','n':meta['books'][b],'p':lst[0][4],'b':b,'m':ids})
json.dump(series,open(REPO+'/data/series.json','w'),ensure_ascii=False,separators=(',',':'))
print('explicit',ne,'inferred',len(series)-ne,'size',os.path.getsize(REPO+'/data/series.json'))
print('done',time.time()-t0)

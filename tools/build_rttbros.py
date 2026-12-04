"""Build the RTTBROS devotional archive data for /rttbros/.

Inputs : posts.json (Blogger feed export) and class.json (include/exclude review)
Outputs: rttbros/data/index.json  (list of devotions, no body text)
         rttbros/data/YYYY.json   (full cleaned HTML per devotion, by year)

Run: python3 tools/build_rttbros.py POSTS.json CLASS.json
"""
import json, re, sys, os, hashlib, html as H
from collections import Counter
from bs4 import BeautifulSoup, NavigableString, Comment, MarkupResemblesLocatorWarning
import warnings
warnings.filterwarnings('ignore', category=MarkupResemblesLocatorWarning)

sys.path.insert(0, os.path.dirname(__file__))
from books import BOOKS, EXTRA

ROOT = os.path.join(os.path.dirname(__file__), '..', 'rttbros', 'data')
posts = json.load(open(sys.argv[1]))
cls = {r['url']: r for r in json.load(open(sys.argv[2]))}

# ---------- scripture references ----------
names = {b.lower(): i for i, b in enumerate(BOOKS)}
names.update({'psalm': 18, 'song of songs': 21})
for k, v in EXTRA.items():
    names.setdefault(k, v)
# numbered books: "1 cor", "1cor", "i cor", "first corinthians"
alts = sorted(names, key=len, reverse=True)
book_re = r'(?:(?P<num>[123]|I{1,3}|First|Second|Third)\s*)?(?P<book>' + '|'.join(re.escape(a) for a in alts) + r')\.?'
REF = re.compile(r'(?<![A-Za-z])' + book_re + r'\s*(?P<ch>\d{1,3})(?:\s*[:.]\s*(?P<v>\d{1,3}(?:\s*[-–]\s*\d{1,3})?))?', re.I)
NUMBERED = {i for i, b in enumerate(BOOKS) if b[0].isdigit()}
ROMAN = {'i': '1', 'ii': '2', 'iii': '3', 'first': '1', 'second': '2', 'third': '3'}

def resolve(num, book):
    b = book.lower().rstrip('.')
    if num:
        n = ROMAN.get(num.lower(), num)
        key = f'{n} {b}'
        if key in names: return names[key]
        # "1 cor" -> base index + offset
        if b in names:
            base = names[b]
            # find numbered book with same stem
            stem = BOOKS[base].split(' ', 1)[-1]
            cand = f'{n} {stem}'
            if cand in BOOKS: return BOOKS.index(cand)
        return None
    if b in names:
        i = names[b]
        if i in NUMBERED and BOOKS[i][0] == '1':
            return i  # bare "John" stays John; "cor" alone -> 1 Cor is a guess
        return i
    return None

STOP_SHORT = {'is', 'am', 'ac', 'ro', 're', 'la', 'na', 'ch', 'th', 'ti', 'pe', 'pt', 'da', 'ho', 'ob', 'jon', 'mark', 'job', 'act', 'acts', 'song', 'songs', 'ruth', 'numbers', 'judges', 'ex', 'ps', 'pr', 'mi', 'ga', 'ge', 'je', 'ki', 'jud', 'col', 'est', 'mar', 'hag', 'jas', 'jam', 'tim', 'gen', 'lev', 'dan', 'joe', 'am', 'num'}

def scripture_refs(text, strict=True):
    out = []
    for m in REF.finditer(text):
        book = m.group('book'); num = m.group('num'); ch = m.group('ch'); v = m.group('v')
        bl = book.lower()
        if bl in STOP_SHORT and not v and strict:
            continue  # avoid "is 3", "am 5", "Mark 2" w/o verse is OK only with verse
        i = resolve(num, book)
        if i is None: continue
        if num and BOOKS[i][0] not in '123': continue
        c = int(ch)
        if c == 0 or c > 150: continue
        ref = f'{BOOKS[i]} {c}' + (f':{re.sub(r"\s+", "", v).replace("–", "-")}' if v else '')
        if ref not in out: out.append(ref)
    return out

# ---------- cleaning ----------
PROMO = re.compile(r'(our podcast, blog and youtube links|linktr\.ee|be sure to like, share|rss feed|anchor\.fm|subscribe it helps|podcasters\.spotify|^\s*#\w+(\s+#\w+)*\s*$)', re.I)
KEEP = {'p', 'br', 'blockquote', 'b', 'strong', 'i', 'em', 'u', 'ul', 'ol', 'li', 'h1', 'h2', 'h3', 'h4', 'a', 'img', 'hr'}

def media_links(soup):
    links = []
    for tag in soup.find_all(['iframe', 'a', 'embed', 'object']):
        src = tag.get('src') or tag.get('href') or tag.get('data') or ''
        if re.search(r'youtube\.com|youtu\.be|spotify\.com|anchor\.fm/s/[^/]+/podcast/play', src):
            if src.startswith('//'): src = 'https:' + src
            m = re.search(r'youtube(?:-nocookie)?\.com/embed/([\w-]{6,})', src)
            if m: src = f'https://www.youtube.com/watch?v={m.group(1)}'
            if src.startswith('http') and src not in links: links.append(src)
    return links[:3]

BLOCK = {'p', 'div', 'section', 'article', 'center', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'li', 'ul', 'ol', 'blockquote', 'table', 'tr', 'td', 'pre', 'hr'}
INLINE_KEEP = {'b': 'strong', 'strong': 'strong', 'i': 'em', 'em': 'em', 'u': 'em'}

def esc(t):
    return H.escape(t, quote=False)

def walk(node, out, ctx):
    """Flatten DOM into lines: list of dicts {kind, html}."""
    for ch in node.children:
        if isinstance(ch, Comment):
            continue
        if isinstance(ch, NavigableString):
            out[-1]['html'] += esc(re.sub(r'\s+', ' ', str(ch)))
            continue
        name = ch.name
        if name == 'br':
            out.append({'kind': ctx, 'html': ''}); continue
        if name in BLOCK:
            kind = ctx
            if name in ('h1', 'h2', 'h3', 'h4', 'h5', 'h6'): kind = 'h'
            elif name == 'blockquote': kind = 'q'
            elif name == 'li': kind = 'li' if ctx != 'q' else 'q'
            out.append({'kind': kind, 'html': '• ' if name == 'li' else ''})
            walk(ch, out, kind if kind in ('q',) else ctx if name not in ('h1','h2','h3','h4','h5','h6','li') else kind)
            out.append({'kind': ctx, 'html': ''})
            continue
        if name in INLINE_KEEP:
            tag = INLINE_KEEP[name]
            out[-1]['html'] += f'<{tag}>'; walk(ch, out, ctx); out[-1]['html'] += f'</{tag}>'
            continue
        if name == 'a':
            href = ch.get('href', '')
            txt = ch.get_text(' ', strip=True)
            if href.startswith('http') and txt and not re.search(r'blogger\.com|bp\.blogspot|googleusercontent', href):
                out[-1]['html'] += f'<a href="{H.escape(href)}" rel="noopener" target="_blank">{esc(txt)}</a>'
            else:
                walk(ch, out, ctx)
            continue
        walk(ch, out, ctx)

def tidy_inline(h):
    h = re.sub(r'<(strong|em)>\s*</\1>', '', h)
    h = re.sub(r'\s+', ' ', h).strip()
    return h

def clean_html(content):
    soup = BeautifulSoup(content, 'html.parser')
    media = media_links(soup)
    for t in soup(['script', 'style', 'iframe', 'embed', 'object', 'noscript', 'form', 'input', 'button', 'svg', 'video', 'audio', 'link', 'meta']):
        t.decompose()
    first_img = None
    for img in soup.find_all('img'):
        src = img.get('src', '')
        if first_img is None and re.search(r'(blogger\.googleusercontent\.com|bp\.blogspot\.com)', src):
            first_img = src
        img.decompose()
    lines = [{'kind': 'p', 'html': ''}]
    walk(soup, lines, 'p')
    blocks = []
    for ln in lines:
        h = tidy_inline(ln['html'])
        txt = H.unescape(re.sub(r'<[^>]+>', '', h)).strip()
        if not txt or txt in ('•',): continue
        if PROMO.search(txt) and len(txt) < 220: continue
        if re.fullmatch(r'[-–—_*~=.\s]+', txt): continue
        blocks.append((ln['kind'], h, txt))
    return blocks, first_img, media

def render(blocks):
    out, q = [], []
    def flush():
        if q: out.append('<blockquote>' + ''.join(f'<p>{x}</p>' for x in q) + '</blockquote>'); q.clear()
    for kind, h, txt in blocks:
        if kind == 'q': q.append(h); continue
        flush()
        if kind == 'h' or (len(txt) < 70 and re.fullmatch(r'<strong>.*</strong>', h) and not txt.endswith(('.', ',', ';'))):
            out.append(f'<h3>{re.sub(r"</?strong>", "", h)}</h3>')
        else:
            out.append(f'<p>{h}</p>')
    flush()
    return ''.join(out)

def plain(html):
    return re.sub(r'\s+', ' ', H.unescape(re.sub(r'<[^>]+>', ' ', html))).strip()

def clean_title(t):
    t = re.sub(r'#\w+', '', t)
    t = re.sub(r'\s+', ' ', t).strip(' -–—|')
    return t or 'Untitled'

def detect_author(p, text):
    head = ' '.join([p['title']] + text[:600].split('\n')[:8])
    if re.search(r'norman\s+kissinger|#normankissinger', head, re.I): return 'Norman Kissinger'
    if re.search(r'gene\s+kissinger', head, re.I): return 'Gene Kissinger'
    reason = cls[p['url']]['reason']
    if reason.startswith('public domain:'): return reason.split(':', 1)[1].strip()
    return ''

# ---------- build ----------
os.makedirs(ROOT, exist_ok=True)
index, years, seen = [], {}, {}
labels = Counter()
for p in sorted(posts, key=lambda p: p['published']):
    c = cls.get(p['url'])
    if not c or c['status'] != 'include': continue
    if re.search(r'podcast links', p['title'], re.I): continue
    blocks, img, media = clean_html(p['content'])
    title = clean_title(p['title'])
    norm = lambda x: re.sub(r'[^a-z0-9]', '', x.lower())
    tkey = norm(re.sub(r'\b(by\s+)?(gene|norman)\s+kissinger.*', '', title, flags=re.I))[:14]
    # drop leading lines that only repeat the title or are hashtags / "RTTBROS"
    while blocks:
        t0 = re.sub(r'#\w+', '', blocks[0][2]).strip()
        n0 = norm(t0)
        if not n0 or n0 in ('rttbros', 'morninggloryrttbros', 'nightlight') or (tkey and n0.startswith(tkey) and len(t0) < len(title) + 60):
            blocks.pop(0); continue
        break
    blocks = [(k, re.sub(r'(?<![\w&;])#[A-Za-z]\w*', '', h).strip(), re.sub(r'#[A-Za-z]\w*', '', t).strip()) for k, h, t in blocks]
    blocks = [b for b in blocks if b[2]]
    body = render(blocks)
    txt = plain(body)
    if len(txt) < 80: continue
    key = (title.lower(), txt[:300])
    if key in seen: continue  # duplicate repost
    seen[key] = 1
    date = p['published'][:10]
    slug = re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-')[:50] or 'devotion'
    pid = f'{date}-{slug}'
    n = 2
    while pid in years.get(date[:4], {}):
        pid = f'{date}-{slug}-{n}'; n += 1
    refs = scripture_refs(p['title'] + ' ' + txt[:700])[:6]
    labs = [l for l in p['labels'] if not re.search(r'rttbros|nightlight|morningglory|^#', l, re.I)]
    for l in labs: labels[l] += 1
    author = detect_author(p, p['text'])
    item = {'id': pid, 'd': date, 't': title, 'a': author, 's': refs, 'l': labs,
            'x': txt[:220]}
    index.append(item)
    full = {'id': pid, 'h': body, 'u': p['url']}
    if img: full['img'] = img
    if media: full['m'] = media
    years.setdefault(date[:4], {})[pid] = full

for y, items in years.items():
    with open(os.path.join(ROOT, f'{y}.json'), 'w') as f:
        json.dump(list(items.values()), f, ensure_ascii=False, separators=(',', ':'))
with open(os.path.join(ROOT, 'index.json'), 'w') as f:
    json.dump({'items': index, 'labels': [l for l, n in labels.most_common() if n >= 2]}, f, ensure_ascii=False, separators=(',', ':'))
print(len(index), 'devotions;', {y: len(v) for y, v in sorted(years.items())})

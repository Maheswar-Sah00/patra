"""Download Odia-titled WCD Odisha circulars/guidelines (<=13 MB) with retries; write data/raw/wcd/index.json incrementally."""
import json, os, re, time
import requests
from bs4 import BeautifulSoup
from pypdf import PdfReader
S = requests.Session(); S.headers['User-Agent'] = 'Mozilla/5.0 (research dataset builder)'
def get(url, **kw):
    for i in range(5):
        try:
            r = S.get(url, timeout=120, **kw); time.sleep(1.5); return r
        except Exception as e:
            print('retry', i, url[-50:], str(e)[:80], flush=True); time.sleep(10 * (i + 1))
    return None
out = 'data/raw/wcd'; os.makedirs(out, exist_ok=True)
items = []
for page in range(0, 6):
    r = get(f'https://wcd.odisha.gov.in/or/notification/circular-%26-guidelines?page={page}')
    if r is None: continue
    s = BeautifulSoup(r.text, 'lxml')
    for a in s.find_all('a', href=True):
        if not a['href'].lower().endswith('.pdf'): continue
        tr = a.find_parent(['tr', 'li', 'div']); txt = tr.get_text(' ', strip=True) if tr else ''
        head = txt.split('Download')[0]
        m = re.search(r'(\d{2})/(\d{2})/(\d{4})', txt); size = re.search(r'\(([\d.]+) MB\)', txt)
        items.append({'title': re.sub(r'^\d+\s+', '', head).strip(' |'), 'url': ('https://wcd.odisha.gov.in' + a['href']) if a['href'].startswith('/') else a['href'],
                      'date': f'{m.group(3)}-{m.group(1)}-{m.group(2)}' if m else None, 'mb': float(size.group(1)) if size else 99,
                      'odia_title': len(re.findall('[\u0b00-\u0b7f]', head)) > len(re.findall('[A-Za-z]', head))})
sel = [it for it in items if it['odia_title'] and it['mb'] <= 13]
done = []
for i, it in enumerate(sel):
    p = f"{out}/{(it['date'] or 'nodate')}_{i:02d}.pdf"
    if not os.path.exists(p):
        b = get(it['url'])
        if b is None or not (b.ok and b.content[:4] == b'%PDF'): print('skip', it['url'][-60:], flush=True); continue
        open(p, 'wb').write(b.content)
    try: n = len(PdfReader(p).pages)
    except Exception: n = 0
    it.update(file=p, pages=n); done.append(it)
    json.dump(done, open(f'{out}/index.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('docs', len(done), 'pages', sum(d['pages'] for d in done))

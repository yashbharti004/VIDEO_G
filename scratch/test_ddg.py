import urllib.request
import urllib.parse
import re
import json
import ssl

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

def test_search(query):
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    }
    # 1. Get token
    req = urllib.request.Request(f"https://duckduckgo.com/?q={urllib.parse.quote(query)}", headers=headers)
    with urllib.request.urlopen(req, timeout=10, context=ctx) as r:
        body = r.read().decode('utf-8', errors='ignore')
    
    m = re.search(r'vqd=([\d-]+)', body)
    if not m:
        m = re.search(r'vqd=\"([^\"]+)\"', body)
    if not m:
        print("No vqd found")
        return []
    vqd = m.group(1)
    print("Found vqd:", vqd)
    
    iurl = f"https://duckduckgo.com/i.js?l=us-en&o=json&q={urllib.parse.quote(query)}&vqd={vqd}&f=,,,&p=1"
    req2 = urllib.request.Request(iurl, headers=headers)
    with urllib.request.urlopen(req2, timeout=10, context=ctx) as r2:
        res = json.loads(r2.read().decode('utf-8'))
        imgs = [x['image'] for x in res.get('results', [])[:5]]
        return imgs

imgs = test_search("Lord Hanuman sun fruit mythological painting")
print("Found images:", len(imgs))
for img in imgs:
    print(" ->", img[:90])

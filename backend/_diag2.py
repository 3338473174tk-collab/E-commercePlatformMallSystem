import httpx, json

BASE = 'http://127.0.0.1:8000'

# 1. 看分类树
cats = httpx.get(f'{BASE}/api/categories', timeout=5).json()['data']
print('=== 公开分类树 ===')
for c in cats:
    subs = [s['name'] for s in c.get('children', [])]
    print(f"  #{c['id']} {c['name']} → 子分类: {subs}")

# 2. 查分类18的商品
r = httpx.get(f'{BASE}/api/products', params={'category_id': 18, 'page': 1, 'page_size': 10}, timeout=5)
print(f'\n=== 分类18商品 === total={r.json()["data"]["total"]}')

# 3. 查分类16的商品（看#59是否在这）
r = httpx.get(f'{BASE}/api/products', params={'category_id': 16, 'page': 1, 'page_size': 10}, timeout=5)
d = r.json()['data']
print(f'\n=== 分类16商品 === total={d["total"]}')
for p in d['items']:
    print(f"  #{p['id']} {p['name'][:25]} cat={p['category_id']}")

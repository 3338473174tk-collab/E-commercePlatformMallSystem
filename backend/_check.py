import sqlite3, httpx

conn = sqlite3.connect('ecommerce.db')
cur = conn.cursor()
cur.execute('SELECT id, name, category_id, status, created_at FROM products ORDER BY created_at DESC LIMIT 5')
print('最近创建的商品:')
for r in cur.fetchall():
    print(f'  #{r[0]} {r[1][:25]:25s} cat={r[2]} status={r[3]} created={r[4]}')

print()
r = httpx.get('http://127.0.0.1:8000/api/products', params={'category_id': 18, 'page': 1, 'page_size': 20}, timeout=5)
d = r.json()
print(f'API category_id=18: total={d["data"]["total"]}')

r = httpx.get('http://127.0.0.1:8000/api/products', params={'category_id': 16, 'page': 1, 'page_size': 20}, timeout=5)
d = r.json()
print(f'API category_id=16: total={d["data"]["total"]}')
for item in d['data']['items']:
    print(f'  #{item["id"]} {item["name"][:25]} cat={item["category_id"]}')

conn.close()

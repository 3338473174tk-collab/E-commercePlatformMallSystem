"""秒杀流程与库存防超卖并发测试。"""
import concurrent.futures
import httpx

BASE = "http://127.0.0.1:8000/api"


def test_seckill_flow():
    """测试秒杀完整流程。"""
    client = httpx.Client(trust_env=False, timeout=30.0)

    # 管理员登录
    r = client.post(f"{BASE}/auth/login", json={"account": "admin", "password": "admin123456"})
    admin_token = r.json()["data"]["access_token"]
    admin_h = {"Authorization": f"Bearer {admin_token}"}

    # 1. 创建秒杀活动
    from datetime import datetime, timedelta
    start = (datetime.utcnow() - timedelta(minutes=1)).isoformat()
    end = (datetime.utcnow() + timedelta(hours=1)).isoformat()
    r = client.post(f"{BASE}/admin/seckill/activities", json={
        "name": "测试秒杀活动", "start_time": start, "end_time": end,
    }, headers=admin_h)
    activity_id = r.json()["data"]["id"]
    print("创建活动:", activity_id)

    # 2. 添加秒杀商品（用 SKU id=4，库存10）
    r = client.post(f"{BASE}/admin/seckill/activities/{activity_id}/items", json={
        "product_id": 2, "sku_id": 4, "seckill_price": 99.0,
        "stock": 10, "limit_per_user": 1,
    }, headers=admin_h)
    print("添加秒杀商品:", r.status_code)

    # 3. 注册多个用户并秒杀（使用时间戳保证用户名唯一，避免重复运行冲突）
    import time
    ts = int(time.time()) % 100000
    tokens = []
    for i in range(15):
        username = f"seckill{ts}{i:02d}"
        phone = f"138{ts:05d}{i:03d}"
        r = client.post(f"{BASE}/auth/register", json={
            "username": username, "phone": phone,
            "email": f"{username}@example.com",
            "password": "test1234", "confirm_password": "test1234",
        })
        if r.status_code == 200:
            r = client.post(f"{BASE}/auth/login", json={"account": username, "password": "test1234"})
            tokens.append(r.json()["data"]["access_token"])

    # 4. 并发秒杀
    def do_seckill(token):
        h = {"Authorization": f"Bearer {token}"}
        try:
            r = client.post(f"{BASE}/seckill/{activity_id}/buy?sku_id=4", headers=h)
            return r.status_code == 200
        except Exception:
            return False

    with concurrent.futures.ThreadPoolExecutor(max_workers=15) as executor:
        results = list(executor.map(do_seckill, tokens))

    success_count = sum(1 for r in results if r)
    print(f"秒杀结果: 成功 {success_count}/{len(tokens)} (库存10)")
    assert success_count <= 10, f"超卖！成功 {success_count} > 库存 10"
    print("✓ 秒杀不超卖验证通过")


def test_inventory_concurrency():
    """测试普通库存并发扣减防超卖。"""
    client = httpx.Client(trust_env=False, timeout=30.0)

    # 管理员登录
    r = client.post(f"{BASE}/auth/login", json={"account": "admin", "password": "admin123456"})
    admin_token = r.json()["data"]["access_token"]
    admin_h = {"Authorization": f"Bearer {admin_token}"}

    # 创建一个测试用户
    client.post(f"{BASE}/auth/register", json={
        "username": "invtest", "phone": "13700000001",
        "email": "invtest@example.com",
        "password": "test1234", "confirm_password": "test1234",
    })
    r = client.post(f"{BASE}/auth/login", json={"account": "invtest", "password": "test1234"})
    token = r.json()["data"]["access_token"]
    h = {"Authorization": f"Bearer {token}"}

    # 添加地址
    r = client.post(f"{BASE}/addresses", json={
        "receiver": "测试", "phone": "13700000001",
        "province": "广东省", "city": "深圳市", "district": "南山区",
        "detail": "测试地址", "is_default": True,
    }, headers=h)
    address_id = r.json()["data"]["id"]

    # 用 SKU id=5（库存40），设置库存为10
    client.post(f"{BASE}/admin/inventory/5/adjust", json={"new_stock": 10, "reason": "测试"}, headers=admin_h)

    # 并发下单（每人买1件，共20个请求）
    def do_order():
        try:
            r = client.post(f"{BASE}/orders/direct", json={
                "address_id": address_id,
                "items": [{"sku_id": 5, "quantity": 1}],
            }, headers=h)
            return r.status_code == 200
        except Exception:
            return False

    with concurrent.futures.ThreadPoolExecutor(max_workers=20) as executor:
        results = list(executor.map(lambda _: do_order(), range(20)))

    success_count = sum(1 for r in results if r)
    # 查询剩余库存
    r = client.get(f"{BASE}/products/2")
    skus = r.json()["data"]["skus"]
    remaining = next((s["stock"] for s in skus if s["id"] == 5), None)
    print(f"普通库存并发: 成功 {success_count}/20, 剩余库存 {remaining}")
    assert remaining >= 0, f"库存为负: {remaining}"
    assert success_count <= 10, f"超卖！成功 {success_count}"
    print("✓ 普通库存防超卖验证通过")


if __name__ == "__main__":
    print("=== 秒杀流程测试 ===")
    test_seckill_flow()
    print()
    print("=== 库存并发测试 ===")
    test_inventory_concurrency()

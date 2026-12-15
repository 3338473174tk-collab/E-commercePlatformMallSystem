"""端到端业务流程测试脚本。"""
import httpx

BASE = "http://127.0.0.1:8000/api"


def test_full_flow():
    client = httpx.Client(trust_env=False, timeout=15.0)

    # 1. 注册
    r = client.post(f"{BASE}/auth/register", json={
        "username": "testuser001", "phone": "13900000001",
        "email": "test001@example.com",
        "password": "test1234", "confirm_password": "test1234",
    })
    print("注册:", r.status_code, r.json())

    # 2. 登录
    r = client.post(f"{BASE}/auth/login", json={
        "account": "testuser001", "password": "test1234",
    })
    print("登录:", r.status_code)
    token = r.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 3. 查看商品
    r = client.get(f"{BASE}/products")
    products = r.json()["data"]["items"]
    print("商品数:", len(products))
    product_id = products[0]["id"]

    # 4. 商品详情
    r = client.get(f"{BASE}/products/{product_id}")
    detail = r.json()["data"]
    sku_id = detail["skus"][0]["id"]
    print("SKU:", sku_id, "价格:", detail["skus"][0]["price"], "库存:", detail["skus"][0]["stock"])

    # 5. 加入购物车
    r = client.post(f"{BASE}/cart", json={"sku_id": sku_id, "quantity": 1}, headers=headers)
    print("加购:", r.status_code, r.json())

    # 6. 查看购物车
    r = client.get(f"{BASE}/cart", headers=headers)
    print("购物车:", r.status_code, r.json()["data"]["total_amount"])

    # 7. 添加地址
    r = client.post(f"{BASE}/addresses", json={
        "receiver": "测试", "phone": "13900000001",
        "province": "广东省", "city": "深圳市", "district": "南山区",
        "detail": "科技园路1号", "is_default": True,
    }, headers=headers)
    address_id = r.json()["data"]["id"]
    print("地址:", r.status_code)

    # 8. 创建订单
    r = client.post(f"{BASE}/orders", json={
        "address_id": address_id, "remark": "测试订单",
    }, headers=headers)
    print("下单:", r.status_code, r.json().get("message"))
    if r.status_code == 200:
        order_id = r.json()["data"]["id"]
        print("订单号:", r.json()["data"]["order_no"])

        # 9. 支付
        r = client.post(f"{BASE}/orders/{order_id}/pay", headers=headers)
        print("支付:", r.status_code, r.json().get("message"))

    # 10. 查看订单
    r = client.get(f"{BASE}/orders", headers=headers)
    print("订单列表数量:", r.json()["data"]["total"])

    # 11. 搜索
    r = client.get(f"{BASE}/search", params={"keyword": "手机"})
    print("搜索:", r.status_code, "结果数:", r.json()["data"]["total"])

    # 12. 未登录访问受保护接口
    r = client.get(f"{BASE}/cart")
    print("未登录购物车:", r.status_code, r.json().get("message"))

    print("\n=== 业务流程测试完成 ===")


if __name__ == "__main__":
    test_full_flow()

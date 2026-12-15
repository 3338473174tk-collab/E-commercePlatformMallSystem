"""秒杀服务：活动管理、Redis 库存预热、Lua 原子扣减、防刷。"""
from __future__ import annotations

import logging
import time
import uuid
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.core.error_codes import ErrorCode
from app.core.exceptions import BizException
from app.core.lock import distributed_lock
from app.core.redis import get_cache, is_redis_available
from app.models import (
    Order, OrderItem, Product, ProductSku, SeckillActivity, SeckillItem,
)
from app.models.order import ORDER_STATUS_PAID
from app.models.seckill import (
    SECKILL_STATUS_DISABLED, SECKILL_STATUS_ENDED, SECKILL_STATUS_NOT_STARTED,
    SECKILL_STATUS_RUNNING,
)
from app.services.inventory_service import InventoryService

logger = logging.getLogger(__name__)

# Lua 脚本：原子扣减秒杀库存（stock > 0 才扣减，返回剩余库存）
SECKILL_DEDUCT_LUA = """
local stock = tonumber(redis.call('get', KEYS[1]))
if stock == nil then
    return -1
end
if stock <= 0 then
    return -2
end
redis.call('decr', KEYS[1])
return stock - 1
"""


class SeckillService:
    def __init__(self, db: Session) -> None:
        self.db = db

    # ============ 活动管理 ============
    def list_activities(self) -> list[dict]:
        activities = self.db.query(SeckillActivity).order_by(
            SeckillActivity.id.desc()
        ).all()
        result = []
        for a in activities:
            items = self.db.query(SeckillItem).filter(
                SeckillItem.activity_id == a.id
            ).all()
            result.append({
                "id": a.id, "name": a.name,
                "start_time": a.start_time.isoformat() if a.start_time else None,
                "end_time": a.end_time.isoformat() if a.end_time else None,
                "status": self._activity_status(a),
                "items": [self._item_to_dict(i) for i in items],
            })
        return result

    def get_activity(self, activity_id: int) -> dict:
        activity = self.db.query(SeckillActivity).filter(
            SeckillActivity.id == activity_id
        ).first()
        if activity is None:
            raise BizException(ErrorCode.NOT_FOUND, "秒杀活动不存在")
        items = self.db.query(SeckillItem).filter(
            SeckillItem.activity_id == activity_id
        ).all()
        return {
            "id": activity.id, "name": activity.name,
            "start_time": activity.start_time.isoformat(),
            "end_time": activity.end_time.isoformat(),
            "status": self._activity_status(activity),
            "items": [self._item_to_dict(i) for i in items],
        }

    def _activity_status(self, a: SeckillActivity) -> int:
        if a.status == SECKILL_STATUS_DISABLED:
            return SECKILL_STATUS_DISABLED
        now = datetime.utcnow()
        if now < a.start_time:
            return SECKILL_STATUS_NOT_STARTED
        if now > a.end_time:
            return SECKILL_STATUS_ENDED
        return SECKILL_STATUS_RUNNING

    def _item_to_dict(self, item: SeckillItem) -> dict:
        sku = self.db.query(ProductSku).filter(ProductSku.id == item.sku_id).first()
        product = self.db.query(Product).filter(Product.id == item.product_id).first()
        return {
            "id": item.id, "product_id": item.product_id, "sku_id": item.sku_id,
            "product_name": product.name if product else "",
            "main_image": product.main_image if product else None,
            "sku_spec": sku.spec_json if sku else None,
            "original_price": sku.original_price if sku else None,
            "seckill_price": item.seckill_price,
            "stock": item.stock,
            "sold_count": item.sold_count,
            "limit_per_user": item.limit_per_user,
            "remaining": item.stock - item.sold_count,
        }

    def create_activity(self, name: str, start_time: datetime, end_time: datetime) -> SeckillActivity:
        activity = SeckillActivity(name=name, start_time=start_time, end_time=end_time)
        self.db.add(activity)
        self.db.commit()
        self.db.refresh(activity)
        return activity

    def add_item(self, activity_id: int, sku_id: int,
                 seckill_price: float, stock: int, limit_per_user: int = 1,
                 product_id: int | None = None) -> SeckillItem:
        # 校验活动存在
        activity = self.db.query(SeckillActivity).filter(
            SeckillActivity.id == activity_id
        ).first()
        if activity is None:
            raise BizException(ErrorCode.NOT_FOUND, "秒杀活动不存在")

        # 校验 SKU 存在，并由 SKU 推导所属商品（前端无需重复传 product_id）
        sku = self.db.query(ProductSku).filter(ProductSku.id == sku_id).first()
        if sku is None:
            raise BizException(ErrorCode.NOT_FOUND, f"SKU {sku_id} 不存在")
        if product_id is None:
            product_id = sku.product_id
        elif product_id != sku.product_id:
            raise BizException(ErrorCode.PARAM_ERROR, "product_id 与该 SKU 所属商品不一致")

        # 同一活动下同一 SKU 不允许重复添加
        exists = self.db.query(SeckillItem).filter(
            SeckillItem.activity_id == activity_id,
            SeckillItem.sku_id == sku_id,
        ).first()
        if exists is not None:
            raise BizException(ErrorCode.PARAM_ERROR, "该 SKU 已在本次秒杀活动中")

        if seckill_price <= 0:
            raise BizException(ErrorCode.PARAM_ERROR, "秒杀价必须大于 0")
        if stock <= 0:
            raise BizException(ErrorCode.PARAM_ERROR, "秒杀库存必须大于 0")

        # 秒杀价必须低于原价（取 SKU 的原价，无原价时取售价）
        ref_price = sku.original_price if sku.original_price and sku.original_price > 0 else sku.price
        if seckill_price >= ref_price:
            raise BizException(
                ErrorCode.PARAM_ERROR,
                f"秒杀价 ¥{seckill_price} 必须低于商品原价 ¥{ref_price}，请重新设置",
            )

        item = SeckillItem(
            activity_id=activity_id, product_id=product_id, sku_id=sku_id,
            seckill_price=seckill_price, stock=stock, limit_per_user=limit_per_user,
        )
        self.db.add(item)
        self.db.commit()
        self.db.refresh(item)
        # 预热库存到 Redis
        self._preheat_stock(item)
        return item

    def _preheat_stock(self, item: SeckillItem) -> None:
        """将秒杀库存预热到 Redis。"""
        cache = get_cache()
        key = f"seckill:stock:{item.activity_id}:{item.sku_id}"
        try:
            cache.set(key, item.stock)
            logger.info("秒杀库存预热: %s = %s", key, item.stock)
        except Exception as exc:  # noqa: BLE001
            logger.warning("秒杀库存预热失败: %s", exc)

    def _stock_key(self, item: SeckillItem) -> str:
        return f"seckill:stock:{item.activity_id}:{item.sku_id}"

    def update_item(self, item_id: int, *, seckill_price: float | None = None,
                    stock: int | None = None, limit_per_user: int | None = None) -> SeckillItem:
        """编辑秒杀商品（秒杀价 / 总库存 / 限购）。库存按「剩余量」同步回 Redis。"""
        item = self.db.query(SeckillItem).filter(SeckillItem.id == item_id).first()
        if item is None:
            raise BizException(ErrorCode.NOT_FOUND, "秒杀商品不存在")

        sku = self.db.query(ProductSku).filter(ProductSku.id == item.sku_id).first()

        if seckill_price is not None:
            if seckill_price <= 0:
                raise BizException(ErrorCode.PARAM_ERROR, "秒杀价必须大于 0")
            ref_price = (sku.original_price if sku and sku.original_price and sku.original_price > 0
                         else (sku.price if sku else seckill_price + 1))
            if seckill_price >= ref_price:
                raise BizException(
                    ErrorCode.PARAM_ERROR,
                    f"秒杀价 ¥{seckill_price} 必须低于商品原价 ¥{ref_price}，请重新设置",
                )
            item.seckill_price = seckill_price

        stock_changed = False
        if stock is not None:
            if stock <= 0:
                raise BizException(ErrorCode.PARAM_ERROR, "秒杀库存必须大于 0")
            if stock < item.sold_count:
                raise BizException(
                    ErrorCode.PARAM_ERROR,
                    f"总库存 {stock} 不能小于已售出数量 {item.sold_count}",
                )
            item.stock = stock
            stock_changed = True

        if limit_per_user is not None:
            if limit_per_user < 1:
                raise BizException(ErrorCode.PARAM_ERROR, "每人限购数量至少为 1")
            item.limit_per_user = limit_per_user

        self.db.commit()
        self.db.refresh(item)

        # 库存调整后，把「剩余量」重新写回 Redis（保留已扣减进度）
        if stock_changed and is_redis_available():
            cache = get_cache()
            try:
                cache.set(self._stock_key(item), item.stock - item.sold_count)
            except Exception as exc:  # noqa: BLE001
                logger.warning("秒杀库存同步失败: %s", exc)
        return item

    def delete_item(self, item_id: int) -> None:
        """删除秒杀商品，并清理 Redis 库存键。"""
        item = self.db.query(SeckillItem).filter(SeckillItem.id == item_id).first()
        if item is None:
            raise BizException(ErrorCode.NOT_FOUND, "秒杀商品不存在")
        key = self._stock_key(item)
        self.db.delete(item)
        self.db.commit()
        if is_redis_available():
            cache = get_cache()
            try:
                cache.delete(key)
            except Exception as exc:  # noqa: BLE001
                logger.warning("秒杀库存键清理失败: %s", exc)

    def toggle_activity(self, activity_id: int, status: int) -> None:
        activity = self.db.query(SeckillActivity).filter(
            SeckillActivity.id == activity_id
        ).first()
        if activity is None:
            raise BizException(ErrorCode.NOT_FOUND, "活动不存在")

        now = datetime.utcnow()
        if status == SECKILL_STATUS_DISABLED:
            # 停用
            activity.status = SECKILL_STATUS_DISABLED
        else:
            # 启用：清除停用标记；若活动已过结束时间，自动延长 2 小时使其重新可抢
            activity.status = SECKILL_STATUS_RUNNING
            if activity.end_time and activity.end_time <= now:
                activity.end_time = now + timedelta(hours=2)
                logger.info("秒杀活动 %s 已结束，启用时自动延长至 %s",
                            activity_id, activity.end_time)
            # 若开始时间在未来，状态由 _activity_status 动态判定为未开始（正常）
        self.db.commit()

    # ============ 秒杀购买 ============
    def buy(self, user_id: int, activity_id: int, sku_id: int, client_ip: str = "") -> dict:
        """秒杀购买核心流程。"""
        # 1. 校验活动状态
        activity = self.db.query(SeckillActivity).filter(
            SeckillActivity.id == activity_id
        ).first()
        if activity is None:
            raise BizException(ErrorCode.NOT_FOUND, "秒杀活动不存在")
        status = self._activity_status(activity)
        if status == SECKILL_STATUS_NOT_STARTED:
            raise BizException(ErrorCode.SECKILL_NOT_STARTED, "秒杀未开始")
        if status == SECKILL_STATUS_ENDED:
            raise BizException(ErrorCode.SECKILL_ENDED, "秒杀已结束")
        if status == SECKILL_STATUS_DISABLED:
            raise BizException(ErrorCode.SECKILL_ENDED, "活动已停用")

        # 2. 校验秒杀商品
        item = self.db.query(SeckillItem).filter(
            SeckillItem.activity_id == activity_id,
            SeckillItem.sku_id == sku_id,
        ).first()
        if item is None:
            raise BizException(ErrorCode.NOT_FOUND, "秒杀商品不存在")

        # 3. 限流（用户 ID）
        rate_key = f"seckill:rate:{activity_id}:{user_id}"
        cache = get_cache()
        try:
            count = cache.incr(rate_key)
            if count == 1:
                cache.expire(rate_key, 1)
            if count > 10:  # 每秒最多 10 次
                raise BizException(ErrorCode.RATE_LIMITED, "请求过于频繁")
        except BizException:
            raise
        except Exception:
            pass  # 限流失败不阻断

        # 4. 限购校验
        bought_key = f"seckill:bought:{activity_id}:{sku_id}:{user_id}"
        bought = cache.get(bought_key)
        if bought and int(bought) >= item.limit_per_user:
            raise BizException(ErrorCode.SECKILL_LIMIT_EXCEEDED, "已超过限购数量")

        # 5. Redis Lua 原子扣减库存
        stock_key = f"seckill:stock:{activity_id}:{sku_id}"
        remaining = self._deduct_stock(stock_key)
        if remaining < 0:
            raise BizException(ErrorCode.SECKILL_SOLD_OUT, "秒杀商品已售罄")
        if remaining == 0:
            # 库存为 0，已售罄
            pass

        # 6. 创建订单（用分布式锁防止并发重复）
        order_no = ""
        try:
            with distributed_lock(f"seckill:order:{activity_id}:{sku_id}:{user_id}", expire=10):
                order_no = self._create_seckill_order(user_id, item)
                # 标记已购买
                cache.incr(bought_key)
                cache.expire(bought_key, 3600)
        except BizException:
            # 回补 Redis 库存
            cache.incr(stock_key)
            raise

        return {"order_no": order_no, "message": "秒杀成功"}

    def _deduct_stock(self, stock_key: str) -> int:
        """Lua 原子扣减库存，返回剩余库存。-1 表示 key 不存在。"""
        cache = get_cache()
        if is_redis_available():
            try:
                result = cache.eval(SECKILL_DEDUCT_LUA, 1, stock_key)
                if result is None:
                    # 内存模式不支持 Lua，走数据库扣减
                    return self._deduct_stock_db(stock_key)
                return int(result)
            except Exception as exc:  # noqa: BLE001
                logger.warning("Lua 扣减失败，走 DB: %s", exc)
                return self._deduct_stock_db(stock_key)
        # 内存模式：使用原子扣减方法
        return cache.atomic_decr_if_positive(stock_key)

    def _deduct_stock_db(self, stock_key: str) -> int:
        """降级：通过数据库原子扣减。"""
        # 从 key 解析 activity_id 和 sku_id
        parts = stock_key.split(":")
        if len(parts) < 4:
            return -1
        sku_id = int(parts[-1])
        inv_svc = InventoryService(self.db)
        try:
            inv_svc.deduct_stock(sku_id, 1, reason="秒杀扣减")
            sku = self.db.query(ProductSku).filter(ProductSku.id == sku_id).first()
            return sku.stock if sku else 0
        except BizException:
            return -2  # 库存不足，已售罄

    def _create_seckill_order(self, user_id: int, item: SeckillItem) -> str:
        """创建秒杀订单。"""
        product = self.db.query(Product).filter(Product.id == item.product_id).first()
        sku = self.db.query(ProductSku).filter(ProductSku.id == item.sku_id).first()
        if product is None or sku is None:
            raise BizException(ErrorCode.NOT_FOUND, "商品不存在")

        order_no = f"SK{int(time.time())}{uuid.uuid4().hex[:6].upper()}"
        order = Order(
            order_no=order_no, user_id=user_id,
            total_amount=item.seckill_price, pay_amount=item.seckill_price,
            status=ORDER_STATUS_PAID,
            receiver="秒杀用户", phone="00000000000",
            address="秒杀订单（待完善地址）",
        )
        self.db.add(order)
        self.db.flush()
        self.db.add(OrderItem(
            order_id=order.id, product_id=item.product_id, sku_id=item.sku_id,
            product_name=product.name, sku_spec=sku.spec_json,
            price=item.seckill_price, quantity=1, subtotal=item.seckill_price,
        ))
        # 更新秒杀已售
        item.sold_count += 1
        self.db.commit()
        return order_no

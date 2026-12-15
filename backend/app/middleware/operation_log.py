"""操作日志中间件：自动记录后台管理的写操作（增/删/改）到 operation_logs 表。"""
from __future__ import annotations

import json
import logging
from datetime import datetime

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.core.database import SessionLocal
from app.core.security import decode_access_token
from app.models import OperationLog

logger = logging.getLogger("operation_log")

# 仅记录这些 HTTP 方法（写操作）
_WRITE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}

# 模块英文 key（与前端筛选 value 对齐）→ 中文名
MODULE_CN = {
    "products": "商品",
    "categories": "分类",
    "inventory": "库存",
    "orders": "订单",
    "users": "用户",
    "roles": "角色",
    "reviews": "评价",
    "logs": "日志",
    "seckill": "秒杀",
    "dashboard": "仪表盘",
    "auth": "认证",
}

# 敏感字段脱敏
_SENSITIVE = {"password", "password_hash", "token", "old_password", "new_password"}


def _mask(body: str) -> str:
    try:
        data = json.loads(body)
    except Exception:  # noqa: BLE001
        return ""
    if isinstance(data, dict):
        for k in list(data.keys()):
            if k.lower() in _SENSITIVE:
                data[k] = "***"
        return json.dumps(data, ensure_ascii=False)[:500]
    return ""


def _resolve_user_id(authorization: str | None) -> int | None:
    """从 Authorization 头解析当前用户 ID。"""
    if not authorization:
        return None
    token = authorization.replace("Bearer ", "").strip()
    try:
        payload = decode_access_token(token)
        sub = payload.get("sub")
        return int(sub) if sub else None
    except Exception:  # noqa: BLE001
        return None


def _describe(method: str, segments: list[str], body: str) -> tuple[str, str, str]:
    """根据方法与路径生成 (action 中文操作, target 对象, description 描述)。

    segments 为去掉 /api/admin 后的路径段，如 ['seckill','activities','5','items']。
    """
    mod = segments[0] if segments else ""
    tail = segments[1:]
    # 路径中的数字 ID
    ids = [s for s in segments if s.isdigit()]
    target = f"#{ids[-1]}" if ids else (segments[-1] if segments else "-")

    name = ""
    try:
        parsed = json.loads(body) if body else {}
        if isinstance(parsed, dict):
            name = parsed.get("name") or parsed.get("title") or parsed.get("reason") or ""
    except Exception:  # noqa: BLE001
        pass

    # 秒杀模块
    if mod == "seckill":
        if method == "POST" and "items" in tail:
            return "添加秒杀商品", target, f"向活动 #{ids[0] if ids else ''} 添加秒杀商品"
        if method == "POST":
            return "创建秒杀活动", name or target, f"创建秒杀活动「{name}」" if name else "创建秒杀活动"
        if method in ("PUT", "PATCH") and "status" in tail:
            return "变更活动状态", target, f"启用/停用秒杀活动 {target}"
        if method in ("PUT", "PATCH") and "items" in segments:
            return "编辑秒杀商品", target, f"编辑秒杀商品 {target}"
        if method == "DELETE" and "items" in segments:
            return "删除秒杀商品", target, f"删除秒杀商品 {target}"
        return "秒杀操作", target, f"秒杀管理操作 {target}"

    # 订单模块
    if mod == "orders":
        if "ship" in tail:
            return "发货", target, f"订单 {target} 发货"
        if "refund" in tail:
            return "退款", target, f"订单 {target} 退款处理"
        if method == "DELETE":
            return "删除订单", target, f"删除订单 {target}"
        if method in ("PUT", "PATCH"):
            return "更新订单", target, f"更新订单 {target}"
        return "订单操作", target, f"订单操作 {target}"

    # 评价模块
    if mod == "reviews":
        if "status" in tail:
            return "审核评价", target, f"审核评价 {target}"
        if method == "DELETE":
            return "删除评价", target, f"删除评价 {target}"
        return "评价操作", target, f"评价管理 {target}"

    # 库存模块
    if mod == "inventory":
        if "adjust" in tail:
            return "调整库存", target, f"调整库存 {target}" + (f"，原因：{name}" if name else "")
        return "库存操作", target, f"库存管理 {target}"

    # 通用增删改
    cn = MODULE_CN.get(mod, mod)
    if method == "POST":
        return f"新增{cn}", name or target, (f"新增{cn}「{name}」" if name else f"新增{cn}")
    if method == "DELETE":
        return f"删除{cn}", target, f"删除{cn} {target}"
    if method in ("PUT", "PATCH"):
        if "status" in tail:
            return f"变更{cn}状态", target, f"变更{cn}状态 {target}"
        return f"编辑{cn}", target, (f"编辑{cn}「{name}」" if name else f"编辑{cn} {target}")
    return f"{cn}操作", target, f"{cn}管理操作 {target}"


class OperationLogMiddleware(BaseHTTPMiddleware):
    """记录后台写操作到数据库。"""

    async def dispatch(self, request: Request, call_next) -> Response:  # type: ignore[override]
        path = request.url.path
        method = request.method

        # 仅记录 /api/admin 下的写操作
        is_admin_write = (
            "/admin/" in path
            and method in _WRITE_METHODS
            and not path.startswith(("/docs", "/static"))
        )

        # 读取并回填请求体（中间件消费后需重放给下游）
        req_body = b""
        if is_admin_write and method in ("POST", "PUT", "PATCH"):
            req_body = await request.body()

            async def _receive() -> dict:
                return {"type": "http.request", "body": req_body}

            request = Request(request.scope, _receive)

        response = await call_next(request)

        if not is_admin_write:
            return response

        # 收集响应体以判断业务成功与否（code==0 视为成功）
        resp_chunks: list[bytes] = []
        async for chunk in response.body_iterator:
            resp_chunks.append(chunk)
        resp_body = b"".join(resp_chunks)

        result = "success" if response.status_code < 400 else "fail"
        try:
            payload = json.loads(resp_body.decode("utf-8"))
            if isinstance(payload, dict) and payload.get("code", 0) != 0:
                result = "fail"
        except Exception:  # noqa: BLE001
            pass

        # 异步落库（用独立会话，失败不影响主流程）
        try:
            # 路径形如 /api/admin/seckill/activities/5/items
            marker = "/admin/"
            sub = path.split(marker, 1)[1] if marker in path else path
            segments = [s for s in sub.split("/") if s]
            body_text = req_body.decode("utf-8", errors="ignore")
            action, target, description = _describe(method, segments, body_text)
            module = segments[0] if segments else ""
            user_id = _resolve_user_id(request.headers.get("authorization"))
            ip = request.client.host if request.client else None

            db = SessionLocal()
            try:
                log = OperationLog(
                    user_id=user_id,
                    module=module,
                    action=action,
                    target=target,
                    description=description,
                    method=method,
                    path=path,
                    ip=ip,
                    request_data=_mask(body_text),
                    result=result,
                    created_at=datetime.utcnow(),
                )
                db.add(log)
                db.commit()
            finally:
                db.close()
        except Exception as exc:  # noqa: BLE001
            logger.warning("操作日志写入失败: %s", exc)

        # 重建响应返回
        return Response(
            content=resp_body,
            status_code=response.status_code,
            headers=dict(response.headers),
            media_type=response.media_type,
        )

"""AI 客服服务 —— Ollama 对接 + RAG + 意图识别。

本地模型（Ollama, http://localhost:11434）：
  - qwen2.5:1.5b          —— 对话/生成（能力: completion + tools）
  - quentinz/bge-large-zh-v1.5 —— 中文 embedding（能力: embedding）

功能：
  1. 商品链接解析  —— URL 正则抽取 product_id，查库拼资料，让 LLM 总结
  2. 商品推荐      —— embedding 召回候选 + LLM 做理由说明
  3. 通用对话      —— 系统提示词 + chat 历史，LLM 回答
"""
from __future__ import annotations

import json
import logging
import re
import time
from typing import Any

import httpx
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.models.product import Product, ProductSku
from app.models.review import Review

logger = logging.getLogger(__name__)

# Ollama 服务地址（本地）
OLLAMA_BASE = "http://127.0.0.1:11434"
LLM_MODEL = "qwen2.5:1.5b"
EMBED_MODEL = "quentinz/bge-large-zh-v1.5:latest"

# 商品链接正则：匹配形如 /product/123 的路径（聚宝商城站内 + 通用形态）
PRODUCT_URL_RE = re.compile(r"/product(?:s)?/(\d+)")

# 意图关键词
LINK_INTENT = ("http", "商品链接", "product/", "查看这个", "看看这个", "这个商品怎么样")
RECO_INTENT = ("推荐", "想买", "选哪个", "推荐一下", "求推荐", "预算", "价位", "想买个")


# ---------------------------------------------------------------------------
# Ollama 客户端
# ---------------------------------------------------------------------------

async def _ollama_generate(prompt: str, *, model: str = LLM_MODEL, timeout: float = 25.0) -> str:
    """调用 Ollama /api/generate，返回纯文本回复。"""
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.post(
                f"{OLLAMA_BASE}/api/generate",
                json={"model": model, "prompt": prompt, "stream": False},
            )
            resp.raise_for_status()
            return resp.json().get("response", "").strip()
    except Exception as exc:  # noqa: BLE001 — 网络异常/模型未加载统一降级
        logger.warning("Ollama generate 失败: %s", exc)
        raise RuntimeError(f"AI 模型不可用: {exc}") from exc


async def _ollama_chat(messages: list[dict[str, str]], *, model: str = LLM_MODEL, timeout: float = 25.0) -> str:
    """调用 Ollama /api/chat（qwen2.5 原生支持 system/user/assistant 角色），返回回复文本。"""
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.post(
                f"{OLLAMA_BASE}/api/chat",
                json={"model": model, "messages": messages, "stream": False},
            )
            resp.raise_for_status()
            return (resp.json().get("message") or {}).get("content", "").strip()
    except Exception as exc:  # noqa: BLE001
        logger.warning("Ollama chat 失败: %s", exc)
        raise RuntimeError(f"AI 模型不可用: {exc}") from exc


async def _ollama_embed(text: str, *, model: str = EMBED_MODEL, timeout: float = 15.0) -> list[float]:
    """调用 Ollama /api/embeddings，返回向量列表。"""
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.post(
                f"{OLLAMA_BASE}/api/embeddings",
                json={"model": model, "prompt": text},
            )
            resp.raise_for_status()
            return resp.json().get("embedding", [])
    except Exception as exc:  # noqa: BLE001
        logger.warning("Ollama embed 失败: %s", exc)
        return []


# ---------------------------------------------------------------------------
# DB 辅助
# ---------------------------------------------------------------------------

def _product_context(db: Session, product_id: int) -> dict[str, Any] | None:
    """构建商品的「客服语境包」——名称/价格/规格/库存/评价摘要。"""
    p = db.get(Product, product_id)
    if p is None or p.status != 1:
        return None
    skus = db.query(ProductSku).filter(ProductSku.product_id == p.id).all()
    if not skus:
        return None  # 没 SKU 视为无效商品
    price_min = min((s.price for s in skus))
    price_max = max((s.original_price or s.price for s in skus))
    total_stock = sum(s.stock for s in skus)

    # 规格摘要
    spec_lines = []
    for s in skus[:5]:
        try:
            spec = json.loads(s.spec_json) if s.spec_json else {}
            text = " / ".join(f"{k}:{v}" for k, v in spec.items() if v)
        except Exception:  # noqa: BLE001
            text = s.spec_json or ""
        spec_lines.append(f"  - SKU{s.id}: ¥{s.price} 库存{s.stock} {text}".strip())

    # 评价摘要：取前 3 条 + 平均分
    reviews: list[Review] = (
        db.query(Review)
        .filter(Review.product_id == product_id, Review.status == 1)
        .order_by(Review.created_at.desc())
        .limit(3)
        .all()
    )
    avg_rating = db.query(Review.rating).filter(Review.product_id == product_id).all()
    avg = round(sum(r[0] for r in avg_rating) / len(avg_rating), 1) if avg_rating else None
    review_lines = [f"  - ({r.rating}★) {r.content[:60]}" for r in reviews]

    return {
        "id": p.id,
        "name": p.name,
        "subtitle": p.subtitle,
        "price_min": price_min,
        "price_max": price_max,
        "stock": total_stock,
        "sales": p.sales,
        "rating": avg,
        "description": (p.description or "")[:300],
        "specs": spec_lines,
        "reviews": review_lines,
    }


def _all_products_for_rag(db: Session) -> list[dict[str, Any]]:
    """为 RAG 召回构建候选池（上架商品，取关键字段）。"""
    rows = (
        db.query(Product)
        .filter(Product.status == 1)
        .order_by(Product.sales.desc())
        .limit(80)
        .all()
    )
    # 批量取每个商品的最低 SKU 价
    sku_min_prices: dict[int, float] = {}
    for pid in [r.id for r in rows]:
        min_price = (
            db.query(ProductSku.price)
            .filter(ProductSku.product_id == pid)
            .order_by(ProductSku.price.asc())
            .first()
        )
        if min_price:
            sku_min_prices[pid] = min_price[0]

    return [
        {
            "id": p.id,
            "name": p.name,
            "subtitle": p.subtitle or "",
            "brand": p.brand or "",
            "price": sku_min_prices.get(p.id, 0),
            "sales": p.sales,
        }
        for p in rows
    ]


def _cosine(a: list[float], b: list[float]) -> float:
    """简单余弦相似度，纯 Python，无依赖。"""
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = sum(x * x for x in a) ** 0.5
    nb = sum(x * x for x in b) ** 0.5
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


# ---------------------------------------------------------------------------
# 意图识别
# ---------------------------------------------------------------------------

def _detect_intent(text: str) -> str:
    """超轻量意图识别：link | recommend | general。"""
    t = text.lower()
    if any(k in text for k in LINK_INTENT) or any(re.search(r"/product(?:s)?/\d+", text) for _ in [0]):
        return "link"
    if any(k in text for k in RECO_INTENT):
        return "recommend"
    return "general"


def _extract_product_id(text: str) -> int | None:
    m = PRODUCT_URL_RE.search(text)
    if m:
        return int(m.group(1))
    # 兜底：纯数字
    m2 = re.search(r"\b(\d{1,5})\b", text)
    if m2:
        return int(m2.group(1))
    return None


# ---------------------------------------------------------------------------
# 公开入口
# ---------------------------------------------------------------------------

async def chat(user_text: str, *, history: list[dict[str, str]] | None = None) -> dict[str, Any]:
    """统一入口：识别意图 → 分发到对应策略 → 返回 {reply, intent, context}。"""
    started = time.perf_counter()
    intent = _detect_intent(user_text)
    history = history or []
    db = SessionLocal()
    context_pack: dict[str, Any] = {}

    try:
        if intent == "link":
            reply = await _handle_link(user_text, db)
        elif intent == "recommend":
            reply, context_pack = await _handle_recommend(user_text, db)
        else:
            reply = await _handle_general(user_text, history)
    finally:
        db.close()

    elapsed = round(time.perf_counter() - started, 2)
    logger.info("AI chat: intent=%s elapsed=%.2fs", intent, elapsed)
    return {
        "reply": reply,
        "intent": intent,
        "elapsed_ms": int(elapsed * 1000),
        "context": context_pack,
    }


async def _handle_link(user_text: str, db: Session) -> str:
    pid = _extract_product_id(user_text)
    if pid is None:
        return "抱歉，没能识别出商品编号或链接。您可以直接粘贴聚宝商城的商品链接，或者告诉我商品编号。"
    ctx = _product_context(db, pid)
    if ctx is None:
        return f"商品 #{pid} 不存在或已下架，请确认链接是否正确。"
    prompt = (
        "你是聚宝商城的 AI 客服。请用 5 句话以内的中文，以下面提供的商品资料为依据，"
        "简洁地向用户介绍这款商品（名称/价格/规格/库存/销量/评价亮点），不要编造信息。\n"
        "回复使用 Markdown 语法：商品名要做成可点击的链接，格式为 [商品名](/product/商品ID)。\n\n"
        f"商品资料:\n{json.dumps(ctx, ensure_ascii=False, indent=2)}\n\n"
        "用户问题: " + user_text
    )
    try:
        reply = await _ollama_generate(prompt)
        # 兜底：若模型未输出商品链接，则补一条
        if f"(/product/{pid})" not in reply:
            reply = reply.rstrip() + f"\n\n[查看「{ctx['name']}」详情](/product/{pid})"
        return reply
    except RuntimeError as exc:
        # 模型不可用时，直接返回资料摘要（功能兜底）
        return _fallback_product_reply(ctx, pid) + f"\n（本地 AI 暂不可用: {exc}）"


async def _handle_recommend(user_text: str, db: Session) -> tuple[str, dict[str, Any]]:
    pool = _all_products_for_rag(db)
    context_pack = {"candidates": [{"id": p["id"], "name": p["name"], "price": p["price"]} for p in pool[:5]]}

    # 价格偏好解析
    low_match = re.search(r"(\d{1,5})\s*(?:以?下|以内|以下)", user_text)
    low = int(low_match.group(1)) if low_match else None

    # 品类关键词池（仅用于硬过滤判断"是否有该品类商品"）
    # 注意：场景词（礼物/礼品/送礼/生日...）不在此列，避免误判"无匹配"
    CATS = ["耳机", "手机", "电脑", "笔记本", "台式", "数码", "首饰", "珠宝",
            "手表", "相机", "平板", "音箱", "家居", "电器", "玩具", "户外", "文具", "办公",
            "书", "杯", "箱", "包", "鞋", "服", "运动", "护肤", "化妆", "母婴", "食品"]
    # 场景/用途词（仅参与召回打分，不参与硬过滤，因为商品名很少含"礼物"二字）
    SCENE_WORDS = ["礼物", "礼品", "送礼", "生日", "节日", "过节", "结婚", "乔迁",
                   "新年", "情人节", "母亲节", "父亲节", "纪念日", "商务", "伴手礼"]

    # 用户提到的品类关键词（仅品类，用于硬过滤）
    user_cats = [kw for kw in CATS if kw in user_text]
    # 用户提到的场景词（仅参与打分）
    user_scenes = [kw for kw in SCENE_WORDS if kw in user_text]

    # 预判：根据预算 + 品类做硬过滤，判断是否"有符合要求的商品"
    # 1) 预算内商品
    in_budget = [p for p in pool if low is None or p["price"] <= low]
    # 2) 品类匹配（仅当用户提了具体品类词才过滤；纯场景词不过滤）
    if user_cats:
        cat_matched = [
            p for p in in_budget
            if any(kw in (p["name"] + " " + p["subtitle"] + " " + p["brand"]) for kw in user_cats)
        ]
    else:
        # 用户没提具体品类（如"推荐礼物"），保留所有预算内商品，让 LLM 自己挑
        cat_matched = in_budget

    # 如实回答：用户提了明确预算/品类，但池中无匹配商品 → 不硬推
    # 注意：纯场景词（礼物/礼品）不触发"无匹配"，因为商品名不含"礼物"很正常
    no_match_reason = None
    if low and user_cats and not cat_matched:
        no_match_reason = f"暂无同时满足「预算 ¥{low} 以内」和「{'+'.join(user_cats)}」品类的商品"
    elif user_cats and not cat_matched:
        no_match_reason = f"暂无「{'+'.join(user_cats)}」品类相关商品"
    elif low and not in_budget:
        no_match_reason = f"暂无预算 ¥{low} 以内的商品"

    if no_match_reason:
        # 兜底推荐：按价格升序（对预算敏感用户更友好），让推荐更贴近用户预算
        # 同时避开用户明确要的品类（避免推同品类但价格超的商品，造成更大困惑）
        if user_cats:
            fallback_pool = [
                p for p in pool
                if not any(kw in (p["name"] + " " + p["subtitle"] + " " + p["brand"]) for kw in user_cats)
            ] or pool
        else:
            fallback_pool = pool
        fallback = sorted(fallback_pool, key=lambda p: p["price"])[:3]
        candidates_md = "\n".join(
            f"- [{p['name']}](/product/{p['id']}) ¥{p['price']}（销量 {p['sales']}）"
            for p in fallback
        )
        reply = (
            f"很抱歉，{no_match_reason}。\n\n"
            "以下为商城其他商品（仅供参考，可能不完全符合您的需求）：\n\n"
            + candidates_md
        )
        return reply, context_pack

    # 轻量打分召回：品类覆盖度 + 场景词弱加权 + 价格匹配 + 销量加权
    scored: list[tuple[float, dict[str, Any]]] = []
    for p in (cat_matched or pool):
        score = 0.0
        blob = (p["name"] + " " + p["subtitle"] + " " + p["brand"])
        # 1) 品类覆盖度（强加权）
        cat_matched_cnt = sum(1 for kw in CATS if kw in user_text and kw in blob)
        score += cat_matched_cnt * 0.3
        # 2) 场景词匹配（弱加权：商品名/副标题含场景相关词，如"礼盒装"等）
        scene_matched_cnt = sum(1 for kw in user_scenes if kw in blob or "礼" in blob)
        score += scene_matched_cnt * 0.15
        # 3) 价格匹配
        if low and p["price"] <= low:
            score += 0.2
        # 4) 销量兜底
        if cat_matched_cnt == 0 and scene_matched_cnt == 0:
            score += min(p["sales"] / 500, 0.3)
        else:
            score += min(p["sales"] / 2000, 0.05)
        scored.append((score, p))

    scored.sort(key=lambda x: -x[0])
    top = [s[1] for s in scored[:6]]
    if not top:
        top = pool[:6]

    # 预先把每个候选商品格式化为可点击的 Markdown 链接
    # 这样 AI 不需要自己编链接，直接复制即可，避免 ID 错乱
    candidates_md = "\n".join(
        f"- [{p['name']}](/product/{p['id']}) ¥{p['price']}（销量 {p['sales']}）"
        for p in top
    )
    prompt = (
        "你是聚宝商城的 AI 推荐助手。下面已列出在售商品的可点击链接，"
        "请根据用户的需求（预算/场景/偏好），从中挑选 2-3 款最合适的商品，"
        "直接复制对应商品的 Markdown 链接行（不要修改链接、不要编造新 ID 或新链接），"
        "在每款链接下方用一句中文给出推荐理由。\n"
        "重要规则：如果候选商品都不符合用户预算或需求，必须如实回答\"暂无符合要求的商品\"，"
        "不要硬推不相关的商品，不要编造资料外的信息。\n"
        "严格输出格式示例：\n"
        "- [商品名](/product/123) ¥99（销量 100）\n"
        "  - 推荐理由：xxx\n\n"
        "候选商品：\n"
        + candidates_md
        + "\n\n用户需求: " + user_text
    )
    try:
        reply = await _ollama_generate(prompt)
        # 兜底：若模型未按格式输出链接，则直接返回候选列表
        if "](/product/" not in reply:
            reply = "为您推荐：\n\n" + candidates_md
    except RuntimeError as exc:
        reply = "本地 AI 暂不可用，按销量 Top 为您推荐：\n\n" + candidates_md + f"\n\n（{exc}）"
    return reply, context_pack


async def _handle_general(user_text: str, history: list[dict[str, str]]) -> str:
    sys_prompt = (
        "你是「小宝」，聚宝商城的 AI 客服助手。请严格遵守以下规则：\n"
        "1. 你的职责范围：商品咨询、商品推荐、价格、库存、订单、物流、售后、商城活动。\n"
        "2. 对于天气、新闻、股票、百科知识等与购物无关的问题，诚实说明你是商城客服、"
        "无法查询或提供这类信息（例如不能查天气），不要编造答案，也不要答非所问地推荐商品。\n"
        "3. 只有当用户明确要求推荐商品时才推荐商品；用户没有要求时，不要主动罗列商品。\n"
        "4. 回答简洁亲切，不超过 3 句话。"
    )
    messages: list[dict[str, str]] = [{"role": "system", "content": sys_prompt}]
    messages.extend(history[-4:])  # 仅最近 4 条，降低历史跑偏
    messages.append({"role": "user", "content": user_text})
    try:
        return await _ollama_chat(messages)
    except RuntimeError as exc:
        return f"抱歉，AI 暂时有点忙（{exc}）。您可以换一种说法再试试~"


def _fallback_product_reply(ctx: dict[str, Any], pid: int | None = None) -> str:
    """模型不可用时的兜底回复（直接从资料拼自然语言，使用 Markdown 链接）。"""
    pid = pid or ctx.get("id")
    name = ctx["name"]
    # 商品名做成可点击的内部链接
    title = f"[{name}](/product/{pid})" if pid else name
    lines = [f"商品【{title}】"]
    if ctx.get("subtitle"):
        lines.append(ctx["subtitle"])
    lines.append(f"价格区间 ¥{ctx['price_min']} ~ ¥{ctx['price_max']}")
    lines.append(f"总库存 {ctx['stock']}，累计销量 {ctx['sales']}")
    if ctx.get("rating"):
        lines.append(f"用户评分 {ctx['rating']}★")
    if ctx.get("specs"):
        lines.append("可选规格：" + " | ".join(s.split(":")[0].strip() for s in ctx["specs"][:3]))
    if pid:
        lines.append(f"\n[查看「{name}」详情](/product/{pid})")
    return "\n".join(lines)

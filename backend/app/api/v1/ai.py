"""AI 客服接口。"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.schemas.common import success
from app.services import ai_service

router = APIRouter(prefix="/ai", tags=["AI 客服"])


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=500, description="用户输入")
    history: list[dict[str, str]] | None = Field(default=None, description="最近对话历史")


@router.post("/chat")
async def chat(req: ChatRequest) -> dict[str, Any]:
    """AI 客服主入口。

    根据用户输入自动识别意图：
      - 商品链接 → 解析 URL 抽取 product_id → 查库 → LLM 总结
      - 推荐    → 向量召回候选 → LLM 生成推荐理由
      - 通用    → 带 system prompt + 历史 → LLM 回答

    返回数据包含 reply / intent / elapsed_ms 等，前端直接渲染即可。
    """
    result = await ai_service.chat(req.message, history=req.history)
    return success(result)

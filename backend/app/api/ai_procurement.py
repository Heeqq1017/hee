"""
AI 智能采购路由

提供 AI 驱动的采购辅助功能，核心是智能询价单（Smart RFQ）解析。
所有路由前缀为 /api/ai，均需要登录鉴权。
"""

import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.procurement import RfqRequest, RfqStatus
from app.models.user import User
from app.schemas.ai import RfqParseRequest, RfqParseResponse
from app.api.deps import get_current_active_user
from app.ai.client import parse_rfq_text

logger = logging.getLogger(__name__)

router = APIRouter()


# ==================== 智能询价单解析 ====================
@router.post(
    "/rfq/parse",
    response_model=RfqParseResponse,
    summary="AI 智能解析采购需求",
    description="接收非结构化的采购需求文本，利用 AI 大模型提取结构化采购信息，并持久化为询价单。",
)
async def parse_rfq(
    request: RfqParseRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """
    AI 智能解析采购需求文本

    工作流程：
    1. 接收用户的非结构化采购文本（如 "我需要500箱薯片，两周内到货"）
    2. 调用 AI 大模型提取结构化字段（品名、规格、数量、交期等）
    3. 将原始文本 + 结构化数据存入 rfq_requests 表
    4. 返回解析结果，前端可展示供用户确认/编辑

    鉴权要求：需要有效的 JWT Token（任何已登录用户均可调用）
    """

    # --- 第一步：调用 AI 解析 ---
    try:
        structured_data = await parse_rfq_text(request.raw_text)
    except ValueError as e:
        # AI 返回格式异常（非法 JSON 等）
        logger.warning("AI 解析返回格式错误: %s", e)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"AI 解析结果格式异常，请重试: {e}",
        )
    except Exception as e:
        # AI 服务不可用（网络错误、限流、认证失败等）
        logger.error("AI 服务调用失败: %s", e)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI 服务暂时不可用，请稍后重试",
        )

    # --- 第二步：持久化到数据库 ---
    rfq = RfqRequest(
        buyer_id=current_user.id,
        raw_content=request.raw_text,
        structured_data=structured_data,
        status=RfqStatus.DRAFT,
    )
    db.add(rfq)
    await db.flush()  # flush 获取自增 ID，事务由 get_db 统一 commit

    logger.info(
        "RFQ 创建成功: id=%d, buyer=%s, product=%s",
        rfq.id,
        current_user.email,
        structured_data.get("product_name", "N/A"),
    )

    # --- 第三步：返回结果 ---
    return RfqParseResponse(
        rfq_id=rfq.id,
        raw_content=rfq.raw_content,
        structured_data=structured_data,
        status=rfq.status.value,
    )


# ==================== 获取用户的询价单列表 ====================
@router.get("/rfq/list", summary="获取我的询价单列表")
async def list_my_rfqs(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """
    获取当前登录用户创建的所有询价单（按创建时间倒序）
    """
    from sqlalchemy import select

    result = await db.execute(
        select(RfqRequest)
        .where(RfqRequest.buyer_id == current_user.id)
        .where(RfqRequest.is_deleted == False)  # noqa: E712
        .order_by(RfqRequest.created_at.desc())
    )
    rfqs = result.scalars().all()

    return {
        "total": len(rfqs),
        "items": [
            {
                "id": r.id,
                "raw_content": r.raw_content,
                "structured_data": r.structured_data,
                "status": r.status.value,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rfqs
        ],
    }

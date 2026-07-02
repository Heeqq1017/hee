"""
AI 相关 Pydantic Schema

定义 AI 智能功能模块的请求/响应数据结构。
"""

from pydantic import BaseModel, Field


# ==================== RFQ 智能解析 ====================
class RfqParseRequest(BaseModel):
    """询价单智能解析请求体"""
    raw_text: str = Field(
        min_length=1,
        max_length=5000,
        description="用户输入的原始非结构化采购需求文本",
    )


class RfqParseResponse(BaseModel):
    """询价单智能解析响应体"""
    rfq_id: int = Field(description="创建的询价单ID")
    raw_content: str = Field(description="原始文本（回传确认）")
    structured_data: dict = Field(description="AI 解析后的结构化数据")
    status: str = Field(description="询价单状态")

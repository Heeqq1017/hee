"""
AI 客户端封装

基于 OpenAI 兼容接口的异步客户端，提供通用的 JSON 结构化提取能力。
采用单例模式，整个应用共享同一个 AsyncOpenAI 实例，复用底层 HTTP 连接池。
"""

import json
import logging
from typing import Any

from openai import AsyncOpenAI

from app.config import settings

logger = logging.getLogger(__name__)


# ==================== 单例客户端 ====================
_client: AsyncOpenAI | None = None


def get_ai_client() -> AsyncOpenAI:
    """
    获取全局 AsyncOpenAI 客户端（懒加载单例）

    首次调用时根据 config.py 中的配置创建实例，后续复用。
    AsyncOpenAI 内部维护 httpx.AsyncClient 连接池，天然支持并发请求。

    Returns:
        AsyncOpenAI 客户端实例
    """
    global _client
    if _client is None:
        _client = AsyncOpenAI(
            api_key=settings.ai_api_key,
            base_url=settings.ai_base_url,
            timeout=settings.ai_timeout,
        )
        logger.info(
            "AI 客户端已初始化: base_url=%s, model=%s",
            settings.ai_base_url,
            settings.ai_model,
        )
    return _client


# ==================== 通用 JSON 提取方法 ====================
async def extract_json_from_text(
    prompt: str,
    text: str,
    model: str | None = None,
    temperature: float | None = None,
) -> dict[str, Any]:
    """
    利用大模型的 JSON 模式，从非结构化文本中提取结构化数据。

    工作原理：
    1. 将 prompt 作为 system message，定义提取规则和输出格式
    2. 将 text 作为 user message，提供待处理的原始文本
    3. 开启 response_format={"type": "json_object"}，强制模型输出合法 JSON
    4. 解析并返回 Python dict

    Args:
        prompt:      系统提示词，描述提取规则和期望的 JSON 结构
        text:        待提取的原始非结构化文本
        model:       模型名称（可选，默认使用 config 中的 ai_model）
        temperature: 生成温度（可选，默认使用 config 中的 ai_temperature）

    Returns:
        从文本中提取的结构化字典

    Raises:
        ValueError:  AI 返回内容为空或无法解析为合法 JSON
        Exception:   API 调用失败（网络错误、认证失败、限流等）
    """
    client = get_ai_client()

    try:
        response = await client.chat.completions.create(
            model=model or settings.ai_model,
            messages=[
                {
                    "role": "system",
                    "content": prompt,
                },
                {
                    "role": "user",
                    "content": f"请解析以下文本并提取结构化信息：\n\n{text}",
                },
            ],
            response_format={"type": "json_object"},
            temperature=temperature if temperature is not None else settings.ai_temperature,
            max_tokens=settings.ai_max_tokens,
        )

        # 提取模型返回的文本内容
        content = response.choices[0].message.content
        if not content:
            raise ValueError("AI 模型返回内容为空")

        # 解析 JSON
        result = json.loads(content)
        if not isinstance(result, dict):
            raise ValueError(f"期望 JSON 对象（dict），实际得到: {type(result).__name__}")

        logger.info("AI 提取成功，字段数: %d", len(result))
        return result

    except json.JSONDecodeError as e:
        logger.error("AI 返回的内容不是合法 JSON: %s\n原始内容: %s", e, content)
        raise ValueError(f"AI 返回了非法的 JSON 格式: {e}") from e

    except Exception as e:
        logger.error("AI 调用失败: %s", e)
        raise


# ==================== 便捷方法：RFQ 解析 ====================
async def parse_rfq_text(text: str) -> dict[str, Any]:
    """
    解析采购需求文本的便捷方法

    内部组合 RFQ 专用 Prompt + 通用提取方法，对外提供一步到位的调用。

    Args:
        text: 采购需求原始文本

    Returns:
        包含 product_name, specification, quantity, deadline_days 的字典
    """
    # 延迟导入，避免模块加载时的循环引用
    from app.ai.prompts import RFQ_EXTRACTION_PROMPT
    return await extract_json_from_text(RFQ_EXTRACTION_PROMPT, text)


# ==================== 客户端生命周期管理 ====================
async def close_ai_client() -> None:
    """
    关闭 AI 客户端，释放 HTTP 连接池资源。

    应在应用 lifespan 的 shutdown 阶段调用。
    """
    global _client
    if _client is not None:
        await _client.close()
        _client = None
        logger.info("AI 客户端已关闭")

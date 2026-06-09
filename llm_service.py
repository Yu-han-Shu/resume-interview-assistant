# llm_service.py - DeepSeek API 调用封装

import os
import time
from openai import OpenAI
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

DEFAULT_TIMEOUT = float(os.getenv("LLM_TIMEOUT_SECONDS", "20"))
MAX_RETRIES = int(os.getenv("LLM_MAX_RETRIES", "0"))
RETRY_DELAY_SECONDS = float(os.getenv("LLM_RETRY_DELAY_SECONDS", "1"))
THINKING_MODE = os.getenv("LLM_THINKING_MODE", "disabled").lower()

client = None


def get_client():
    """Create the DeepSeek client lazily so the app can start without a key."""
    global client

    api_key = os.getenv("DEEPSEEK_API_KEY")
    if not api_key:
        raise Exception("缺少 DEEPSEEK_API_KEY，请先在 .env 文件中配置 DeepSeek API Key")

    if client is None:
        client = OpenAI(
            api_key=api_key,
            base_url=os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
            timeout=DEFAULT_TIMEOUT
        )

    return client


def call_llm(prompt, system_prompt="你是一个专业的求职助手，擅长简历分析和面试指导。"):
    """
    统一调用大模型 API

    Args:
        prompt: 用户提示词
        system_prompt: 系统提示词

    Returns:
        模型返回的文本内容
    """
    last_error = None
    model = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
    extra_body = None
    if THINKING_MODE in {"enabled", "disabled"}:
        extra_body = {"thinking": {"type": THINKING_MODE}}

    for attempt in range(MAX_RETRIES + 1):
        try:
            request_args = {
                "model": model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.7,
                "max_tokens": 4096,
                "stream": False,
                "timeout": DEFAULT_TIMEOUT
            }
            if extra_body:
                request_args["extra_body"] = extra_body

            response = get_client().chat.completions.create(
                **request_args
            )
            content = response.choices[0].message.content
            if not content:
                raise Exception("大模型返回内容为空")
            return content
        except Exception as e:
            last_error = e
            if attempt < MAX_RETRIES:
                time.sleep(RETRY_DELAY_SECONDS * (attempt + 1))

    raise Exception(f"大模型 API 调用失败：{str(last_error)}")

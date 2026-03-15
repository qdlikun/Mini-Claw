"""DeepSeek API 客户端"""

import json
import time
from typing import Iterator, Optional
import requests

from mini_claw.config.settings import (
    DEEPSEEK_API_KEY,
    DEEPSEEK_MODEL,
    DEEPSEEK_BASE_URL,
    DEEPSEEK_TIMEOUT,
)


class DeepSeekError(Exception):
    """DeepSeek API 错误"""

    pass


class DeepSeekClient:
    """DeepSeek API 客户端

    封装 DeepSeek API 调用，支持：
    - 普通响应生成
    - 流式响应生成
    - 错误重试机制
    - 超时控制
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = DEEPSEEK_MODEL,
        base_url: str = DEEPSEEK_BASE_URL,
        timeout: int = DEEPSEEK_TIMEOUT,
        max_retries: int = 3,
        retry_delay: float = 1.0,
    ):
        """初始化 DeepSeek 客户端

        Args:
            api_key: API 密钥，默认从环境变量读取
            model: 模型名称
            base_url: API 基础 URL
            timeout: 请求超时时间（秒）
            max_retries: 最大重试次数
            retry_delay: 重试间隔（秒）
        """
        self.api_key = api_key or DEEPSEEK_API_KEY
        if not self.api_key:
            raise ValueError("API key is required. Set DEEPSEEK_API_KEY environment variable.")

        self.model = model
        self.base_url = base_url
        self.timeout = timeout
        self.max_retries = max_retries
        self.retry_delay = retry_delay

        self.headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }

    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
    ) -> str:
        """生成文本响应

        Args:
            prompt: 用户提示词
            system_prompt: 系统提示词
            temperature: 采样温度
            max_tokens: 最大生成 token 数

        Returns:
            生成的文本响应

        Raises:
            DeepSeekError: API 调用失败
        """
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "stream": False,
        }
        if max_tokens:
            payload["max_tokens"] = max_tokens

        last_error = None
        for attempt in range(self.max_retries):
            try:
                response = requests.post(
                    f"{self.base_url}/chat/completions",
                    headers=self.headers,
                    json=payload,
                    timeout=self.timeout,
                )
                response.raise_for_status()
                data = response.json()
                return data["choices"][0]["message"]["content"]

            except requests.exceptions.Timeout:
                # 超时立即返回，不重试
                raise DeepSeekError(f"Request timeout after {self.timeout} seconds")
            except requests.exceptions.HTTPError as e:
                last_error = DeepSeekError(f"HTTP error: {e.response.status_code} - {e.response.text}")
            except (KeyError, IndexError, json.JSONDecodeError) as e:
                last_error = DeepSeekError(f"Invalid response format: {e}")
            except Exception as e:
                last_error = DeepSeekError(f"Unexpected error: {e}")

            if attempt < self.max_retries - 1:
                time.sleep(self.retry_delay)

        raise last_error

    def generate_stream(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
    ) -> Iterator[str]:
        """流式生成文本响应

        Args:
            prompt: 用户提示词
            system_prompt: 系统提示词
            temperature: 采样温度
            max_tokens: 最大生成 token 数

        Yields:
            生成的文本片段

        Raises:
            DeepSeekError: API 调用失败
        """
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "stream": True,
        }
        if max_tokens:
            payload["max_tokens"] = max_tokens

        try:
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers=self.headers,
                json=payload,
                timeout=self.timeout,
                stream=True,
            )
            response.raise_for_status()

            for line in response.iter_lines():
                if line:
                    line = line.decode("utf-8")
                    if line.startswith("data: "):
                        data = line[6:]
                        if data == "[DONE]":
                            break
                        try:
                            chunk = json.loads(data)
                            if "choices" in chunk and len(chunk["choices"]) > 0:
                                delta = chunk["choices"][0].get("delta", {})
                                if "content" in delta:
                                    yield delta["content"]
                        except json.JSONDecodeError:
                            continue

        except requests.exceptions.Timeout:
            raise DeepSeekError("Request timeout")
        except requests.exceptions.HTTPError as e:
            raise DeepSeekError(f"HTTP error: {e.response.status_code} - {e.response.text}")
        except Exception as e:
            raise DeepSeekError(f"Unexpected error: {e}")

    def health_check(self) -> bool:
        """检查 API 连接是否正常

        Returns:
            是否连接正常
        """
        try:
            self.generate("Hello", max_tokens=5)
            return True
        except Exception:
            return False

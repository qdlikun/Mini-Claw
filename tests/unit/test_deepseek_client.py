"""DeepSeek Client 单元测试"""

import json
import pytest
from unittest.mock import Mock, patch, MagicMock
import requests

from mini_claw.llm.deepseek_client import DeepSeekClient, DeepSeekError


class TestDeepSeekClient:
    """DeepSeekClient 测试类"""

    @pytest.fixture
    def client(self):
        """创建测试客户端"""
        return DeepSeekClient(api_key="test-key", max_retries=1)

    def test_init_without_api_key(self):
        """测试没有 API key 时抛出错误"""
        with patch("mini_claw.llm.deepseek_client.DEEPSEEK_API_KEY", None):
            with pytest.raises(ValueError, match="API key is required"):
                DeepSeekClient(api_key=None)

    def test_init_with_default_values(self):
        """测试使用默认值初始化"""
        client = DeepSeekClient(api_key="test-key")
        assert client.api_key == "test-key"
        assert client.model == "deepseek-chat"
        assert client.base_url == "https://api.deepseek.com"
        assert client.timeout == 120
        assert client.max_retries == 3

    def test_generate_success(self, client):
        """测试成功生成响应"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [{"message": {"content": "Hello, World!"}}]
        }

        with patch("requests.post", return_value=mock_response):
            result = client.generate("Test prompt")
            assert result == "Hello, World!"

    def test_generate_with_system_prompt(self, client):
        """测试使用系统提示词"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [{"message": {"content": "Response"}}]
        }

        with patch("requests.post", return_value=mock_response) as mock_post:
            client.generate("User prompt", system_prompt="System prompt")

            call_args = mock_post.call_args
            payload = call_args.kwargs["json"]

            assert payload["messages"][0]["role"] == "system"
            assert payload["messages"][0]["content"] == "System prompt"
            assert payload["messages"][1]["role"] == "user"

    def test_generate_timeout(self, client):
        """测试超时错误"""
        with patch(
            "requests.post", side_effect=requests.exceptions.Timeout()
        ):
            with pytest.raises(DeepSeekError, match="timeout"):
                client.generate("Test")

    def test_generate_http_error(self, client):
        """测试 HTTP 错误"""
        mock_response = Mock()
        mock_response.status_code = 401
        mock_response.text = "Unauthorized"
        mock_response.raise_for_status.side_effect = requests.exceptions.HTTPError(
            response=mock_response
        )

        with patch("requests.post", return_value=mock_response):
            with pytest.raises(DeepSeekError, match="HTTP error"):
                client.generate("Test")

    def test_generate_invalid_response(self, client):
        """测试无效响应格式"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"invalid": "format"}

        with patch("requests.post", return_value=mock_response):
            with pytest.raises(DeepSeekError, match="Invalid response format"):
                client.generate("Test")

    def test_generate_stream_success(self, client):
        """测试流式生成成功"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.iter_lines.return_value = [
            b'data: {"choices": [{"delta": {"content": "Hello"}}]}',
            b'data: {"choices": [{"delta": {"content": " World"}}]}',
            b"data: [DONE]",
        ]

        with patch("requests.post", return_value=mock_response):
            chunks = list(client.generate_stream("Test prompt"))
            assert chunks == ["Hello", " World"]

    def test_health_check_success(self, client):
        """测试健康检查成功"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [{"message": {"content": "OK"}}]
        }

        with patch("requests.post", return_value=mock_response):
            assert client.health_check() is True

    def test_health_check_failure(self, client):
        """测试健康检查失败"""
        with patch("requests.post", side_effect=Exception("Error")):
            assert client.health_check() is False


class TestDeepSeekError:
    """DeepSeekError 测试类"""

    def test_error_is_exception(self):
        """测试错误是 Exception 的子类"""
        error = DeepSeekError("Test error")
        assert isinstance(error, Exception)
        assert str(error) == "Test error"

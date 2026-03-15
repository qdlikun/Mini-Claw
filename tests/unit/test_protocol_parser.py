"""Protocol Parser 单元测试"""

import pytest

from mini_claw.agent.protocol_parser import ProtocolParser, ParsedStep, ProtocolError


class TestProtocolParser:
    """ProtocolParser 测试类"""

    @pytest.fixture
    def parser(self):
        """创建测试解析器"""
        return ProtocolParser()

    def test_parse_valid_response(self, parser):
        """测试解析有效响应"""
        response = """
THOUGHT:
我需要查看文件内容

ACTION:
file_read

ARGS:
{"path": "test.txt"}

EXPECT:
文件内容
"""
        step = parser.parse(response)

        assert isinstance(step, ParsedStep)
        assert step.thought == "我需要查看文件内容"
        assert step.action == "FILE_READ"
        assert step.args == {"path": "test.txt"}
        assert step.expect == "文件内容"

    def test_parse_minimal_response(self, parser):
        """测试解析最小响应（只有 ACTION）"""
        response = """
ACTION:
DONE
"""
        step = parser.parse(response)

        assert step.action == "DONE"
        assert step.thought == ""
        assert step.args == {}
        assert step.expect == ""

    def test_parse_empty_response(self, parser):
        """测试解析空响应"""
        with pytest.raises(ProtocolError, match="Empty response"):
            parser.parse("")

        with pytest.raises(ProtocolError, match="Empty response"):
            parser.parse("   ")

    def test_parse_missing_action(self, parser):
        """测试缺少 ACTION"""
        response = """
THOUGHT:
一些思考
"""
        with pytest.raises(ProtocolError, match="Missing ACTION"):
            parser.parse(response)

    def test_parse_with_code_block(self, parser):
        """测试解析包含代码块的 ARGS"""
        response = """
ACTION:
python_exec

ARGS:
```json
{"code": "print('hello')"}
```

EXPECT:
输出 hello
"""
        step = parser.parse(response)

        assert step.action == "PYTHON_EXEC"
        assert step.args == {"code": "print('hello')"}

    def test_parse_invalid_json(self, parser):
        """测试无效的 JSON"""
        response = """
ACTION:
file_read

ARGS:
{invalid json}
"""
        with pytest.raises(ProtocolError, match="Invalid JSON"):
            parser.parse(response)

    def test_validate_valid_response(self, parser):
        """测试验证有效响应"""
        response = """
ACTION:
file_read

ARGS:
{"path": "test.txt"}
"""
        assert parser.validate(response) is True

    def test_validate_invalid_action(self, parser):
        """测试验证无效的 action"""
        response = """
ACTION:
invalid_action
"""
        assert parser.validate(response) is False

    def test_validate_empty_response(self, parser):
        """测试验证空响应"""
        assert parser.validate("") is False

    def test_is_done_true(self, parser):
        """测试检查 DONE 动作（是）"""
        response = """
ACTION:
DONE
"""
        assert parser.is_done(response) is True

    def test_is_done_false(self, parser):
        """测试检查 DONE 动作（否）"""
        response = """
ACTION:
file_read
"""
        assert parser.is_done(response) is False

    def test_is_done_invalid(self, parser):
        """测试检查 DONE 动作（无效响应）"""
        assert parser.is_done("") is False

    def test_all_valid_actions(self, parser):
        """测试所有有效的 actions"""
        valid_actions = [
            "workspace_tree",
            "file_read",
            "file_write",
            "python_exec",
            "shell_exec",
            "run_skill",
            "ask_user",
            "reflect",
            "DONE",
        ]

        for action in valid_actions:
            response = f"""
ACTION:
{action}
"""
            step = parser.parse(response)
            assert step.action == action.upper()
            assert parser.validate(response) is True

    def test_case_insensitive_action(self, parser):
        """测试 action 大小写不敏感"""
        response = """
ACTION:
File_Read
"""
        step = parser.parse(response)
        assert step.action == "FILE_READ"

    def test_parsed_step_repr(self, parser):
        """测试 ParsedStep 的字符串表示"""
        response = """
ACTION:
file_read

ARGS:
{"path": "test.txt"}
"""
        step = parser.parse(response)
        repr_str = repr(step)

        assert "ParsedStep" in repr_str
        assert "FILE_READ" in repr_str

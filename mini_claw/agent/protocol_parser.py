"""Agent 通信协议解析器"""

import json
import re
from dataclasses import dataclass
from typing import Optional


@dataclass
class ParsedStep:
    """解析后的步骤"""

    thought: str
    action: str
    args: dict
    expect: str
    raw_response: str

    def __repr__(self) -> str:
        return f"ParsedStep(action={self.action}, args={self.args})"


class ProtocolError(Exception):
    """协议解析错误"""

    pass


class ProtocolParser:
    """Agent 通信协议解析器

    解析 Agent 输出的协议格式：
    THOUGHT:
    [分析]

    ACTION:
    [工具名称]

    ARGS:
    [JSON 参数]

    EXPECT:
    [预期结果]
    """

    # 支持的 Actions（全部大写）
    VALID_ACTIONS = [
        "WORKSPACE_TREE",
        "FILE_READ",
        "FILE_WRITE",
        "PYTHON_EXEC",
        "SHELL_EXEC",
        "RUN_SKILL",
        "ASK_USER",
        "REFLECT",
        "DONE",
        "BATCH_EXEC",
    ]

    def parse(self, response: str) -> ParsedStep:
        """解析 Agent 响应

        Args:
            response: Agent 的原始响应文本

        Returns:
            解析后的步骤对象

        Raises:
            ProtocolError: 解析失败
        """
        if not response or not response.strip():
            raise ProtocolError("Empty response")

        response = response.strip()

        # 提取各个部分
        thought = self._extract_section(response, "THOUGHT")
        action = self._extract_section(response, "ACTION")
        args_str = self._extract_section(response, "ARGS")
        expect = self._extract_section(response, "EXPECT")

        # 如果正则解析成功，直接返回
        if action:
            action = action.strip().upper()
            args = self._parse_args(args_str) if args_str else {}
            
            return ParsedStep(
                thought=thought or "",
                action=action,
                args=args,
                expect=expect or "",
                raw_response=response,
            )
        
        # 正则解析失败，尝试 JSON 解析（后备方案）
        json_result = self._try_parse_json(response)
        if json_result:
            return json_result
        
        raise ProtocolError("Missing ACTION section")

    def validate(self, response: str) -> bool:
        """验证响应格式是否正确

        Args:
            response: Agent 的原始响应文本

        Returns:
            是否有效
        """
        try:
            step = self.parse(response)
            return self._validate_step(step)
        except ProtocolError:
            return False

    def _extract_section(self, response: str, section_name: str) -> Optional[str]:
        """提取指定部分的内容

        Args:
            response: 完整响应文本
            section_name: 部分名称（如 THOUGHT, ACTION 等）

        Returns:
            部分内容，如果不存在返回 None
        """
        # 匹配模式：SECTION_NAME: [内容] (下一个 SECTION 或结束)
        pattern = rf"{section_name}:\s*(.*?)(?=\n\s*[A-Z_]+:|\Z)"
        match = re.search(pattern, response, re.DOTALL | re.IGNORECASE)

        if match:
            content = match.group(1).strip()
            return content if content else None
        return None

    def _parse_args(self, args_str: str) -> dict:
        """解析参数 JSON

        Args:
            args_str: JSON 字符串

        Returns:
            参数字典

        Raises:
            ProtocolError: JSON 解析失败
        """
        if not args_str:
            return {}

        # 尝试直接解析
        try:
            return json.loads(args_str)
        except json.JSONDecodeError:
            pass

        # 尝试清理后解析（去除代码块标记等）
        cleaned = self._clean_json_string(args_str)
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError as e:
            raise ProtocolError(f"Invalid JSON in ARGS: {e}")

    def _clean_json_string(self, json_str: str) -> str:
        """清理 JSON 字符串

        去除可能的代码块标记、多余空白等
        """
        # 去除代码块标记
        json_str = re.sub(r"^```json\s*", "", json_str)
        json_str = re.sub(r"^```\s*", "", json_str)
        json_str = re.sub(r"```\s*$", "", json_str)

        # 去除首尾空白
        json_str = json_str.strip()

        return json_str

    def _validate_step(self, step: ParsedStep) -> bool:
        """验证解析后的步骤

        Args:
            step: 解析后的步骤

        Returns:
            是否有效
        """
        # 验证 action 是否有效
        if step.action not in self.VALID_ACTIONS:
            return False

        # 验证 args 是否为字典
        if not isinstance(step.args, dict):
            return False

        return True

    def is_done(self, response: str) -> bool:
        """检查是否是 DONE 动作

        Args:
            response: Agent 响应

        Returns:
            是否是 DONE
        """
        try:
            step = self.parse(response)
            return step.action == "DONE"
        except ProtocolError:
            return False
    
    def _try_parse_json(self, response: str) -> Optional[ParsedStep]:
        """尝试解析 JSON 格式的响应（后备方案）

        Args:
            response: 响应文本

        Returns:
            解析结果，如果不是 JSON 格式返回 None
        """
        json_patterns = [
            r'```json\s*(.*?)\s*```',
            r'```\s*(.*?)\s*```',
            r'\{.*"action".*\}',
        ]
        
        for pattern in json_patterns:
            match = re.search(pattern, response, re.DOTALL)
            if match:
                json_str = match.group(1) if '```' in pattern else match.group(0)
                try:
                    data = json.loads(json_str)
                    
                    if "action" not in data:
                        continue
                    
                    return ParsedStep(
                        thought=data.get("thought", ""),
                        action=data.get("action", "").upper(),
                        args=data.get("args", {}),
                        expect=data.get("expect", ""),
                        raw_response=response,
                    )
                except json.JSONDecodeError:
                    continue
        
        return None

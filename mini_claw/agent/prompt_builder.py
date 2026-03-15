"""Prompt Builder - Prompt 构建器

构建 Agent 的系统 Prompt 和任务 Prompt，整合：
- 系统角色定义
- 可用工具描述
- 执行历史记录
- 任务目标
"""

import platform
from typing import List, Optional, Dict, Any

from mini_claw.config.settings import MAX_STEPS, SHORT_TERM_MEMORY_LIMIT
from mini_claw.memory.memory_manager import MemoryManager


# 检测操作系统
IS_WINDOWS = platform.system() == "Windows"


class PromptBuilder:
    """Prompt 构建器
    
    构建完整的 Prompt，包括：
    - 系统 Prompt：角色定义、规则说明
    - 任务 Prompt：任务目标、上下文
    - Step Prompt：执行步骤的上下文
    """
    
    # 系统 Prompt 模板（优化版）
    SYSTEM_PROMPT_TEMPLATE = """你是 Mini-Claw AI Agent。

【强制执行规则】
1. 查找/搜索/列出类任务，第一步必须是 BATCH_EXEC，禁止分步执行
2. BATCH_EXEC 只包含工具调用步骤（如 SHELL_EXEC, WORKSPACE_TREE），不要包含 DONE
3. BATCH_EXEC 执行完后，直接输出 DONE 结束任务
4. 只有遇到错误时才能分步重试
5. 【重要】任务不明确时，必须使用 ASK_USER 询问用户，禁止猜测执行

【任务不明确时的处理】
当遇到以下情况，立即使用 ASK_USER：
- 用户说"找找表格"但没指定格式（CSV/Excel/JSON？）
- 用户说"处理数据"但没说明具体操作
- 用户说"分析文件"但没指定文件路径
- 任何模糊、歧义的任务描述

正确示例：
THOUGHT: 用户说"找找表格"，但不清楚是什么格式，需要询问
ACTION: ASK_USER
ARGS:
{{
  "question": "您要找什么格式的表格？CSV、Excel 还是其他格式？"
}}

【查找文件的标准模板】
任务：查找xxx文件
步骤1（BATCH_EXEC执行工具）：
THOUGHT: 这是查找文件任务，使用BATCH_EXEC执行查找
ACTION: BATCH_EXEC
ARGS:
{{
  "steps": [
    {{"action": "SHELL_EXEC", "args": {{"command": "{find_cmd}"}}}}
  ]
}}

步骤2（直接DONE）：
THOUGHT: 已找到文件，任务完成
ACTION: DONE
ARGS:
{{
  "result": "找到X个文件：..."
}}

【错误处理指南】
当工具返回错误时：
1. 分析错误原因（参数错误？文件不存在？权限问题？）
2. 如果是参数错误，修正参数后重试
3. 如果是文件不存在，使用 WORKSPACE_TREE 确认路径
4. 如果连续失败 2 次，使用 ASK_USER 询问用户
5. 如果无法解决，使用 DONE 说明失败原因

输出格式：
THOUGHT:
[分析]

ACTION:
[工具名]

ARGS:
[JSON参数]

EXPECT:
[预期结果]

可用工具：
{tools_description}

限制：
- 最大步数: {max_steps}
- Python超时: 30秒
- Shell命令白名单: {shell_commands}
  * 只有以上命令被允许执行
  * 其他命令会被拒绝
  * 如需其他命令，请使用 ASK_USER 询问用户
"""
    
    # 工具描述模板（统一使用大写名称）
    TOOL_DESCRIPTIONS = {
        "WORKSPACE_TREE": {
            "description": "查看 workspace 目录结构",
            "args": {"path": "目录路径（可选，默认为 workspace 根目录）"},
            "example": '{"path": ""} 或 {"path": "data"}'
        },
        "FILE_READ": {
            "description": "读取文件内容",
            "args": {"path": "文件路径"},
            "example": '{"path": "data/test.txt"}'
        },
        "FILE_WRITE": {
            "description": "写入文件内容",
            "args": {"path": "文件路径", "content": "文件内容"},
            "example": '{"path": "output/result.txt", "content": "Hello World"}'
        },
        "PYTHON_EXEC": {
            "description": "执行 Python 代码",
            "args": {"code": "Python 代码字符串"},
            "example": '{"code": "print(1+1)"}'
        },
        "SHELL_EXEC": {
            "description": "执行 Shell 命令（仅限白名单命令）",
            "args": {"command": "命令字符串"},
            "example": '{"command": "dir /s /b"} 或 {"command": "find . -name *.txt"}'
        },
        "ASK_USER": {
            "description": "向用户询问信息。使用后会等待用户输入，用户回答会作为 OBSERVE 返回",
            "args": {"question": "问题内容"},
            "example": '{"question": "请提供 API Key"}'
        },
        "REFLECT": {
            "description": "总结执行进展",
            "args": {},
            "example": '{}'
        },
        "DONE": {
            "description": "任务完成",
            "args": {"result": "最终结果描述"},
            "example": '{"result": "任务已完成，结果保存在 output/result.txt"}'
        },
        "BATCH_EXEC": {
            "description": "【批量执行】一次性规划多个操作步骤，系统会按顺序执行所有步骤并返回结果。适用于需要多步协作的任务",
            "args": {"steps": "操作步骤列表，每个步骤包含 action 和 args"},
            "example": '{"steps": [{"action": "WORKSPACE_TREE", "args": {"path": ""}}, {"action": "FILE_READ", "args": {"path": "data/test.txt"}}]}'
        },
    }
    
    def __init__(self, max_steps: int = MAX_STEPS):
        """初始化 Prompt 构建器
        
        Args:
            max_steps: 最大执行步数
        """
        self.max_steps = max_steps
        # 根据操作系统获取允许的 shell 命令
        if IS_WINDOWS:
            self.shell_commands = "python, pip, ls, cat, grep, dir, findstr"
            self.find_cmd = "dir /s /b *.xxx"
        else:
            self.shell_commands = "python, pip, ls, cat, grep, find, pwd, echo"
            self.find_cmd = "find . -name '*.xxx'"
    
    def build_system_prompt(self) -> str:
        """构建系统 Prompt
        
        Returns:
            系统 Prompt 文本
        """
        tools_desc = self._build_tools_description()
        
        return self.SYSTEM_PROMPT_TEMPLATE.format(
            tools_description=tools_desc,
            max_steps=self.max_steps,
            memory_limit=SHORT_TERM_MEMORY_LIMIT,
            shell_commands=self.shell_commands,
            find_cmd=self.find_cmd,
        )
    
    def build_task_prompt(self, goal: str, memory: Optional[MemoryManager] = None) -> str:
        """构建任务 Prompt
        
        Args:
            goal: 任务目标
            memory: 记忆管理器（可选）
            
        Returns:
            任务 Prompt 文本
        """
        lines = [
            "## 任务目标",
            "",
            goal,
            "",
        ]
        
        # 使用 get_prompt_context 获取上下文
        if memory:
            context = memory.get_prompt_context(goal)
            if context:
                lines.extend([
                    "## 执行上下文",
                    "",
                    context,
                    "",
                ])
        
        lines.extend([
            "## 当前步骤",
            "",
            "请分析当前情况，决定下一步 ACTION。",
            "",
        ])
        
        return "\n".join(lines)
    
    def build_step_prompt(
        self,
        goal: str,
        memory: MemoryManager,
        current_step: int,
    ) -> str:
        """构建单步 Prompt
        
        Args:
            goal: 任务目标
            memory: 记忆管理器
            current_step: 当前步数
            
        Returns:
            单步 Prompt 文本
        """
        lines = [
            f"任务: {goal}",
            f"当前步数: {current_step}/{self.max_steps}",
            "",
        ]
        
        # 使用 get_prompt_context 获取上下文
        if memory:
            context = memory.get_prompt_context(goal)
            if context:
                lines.append(context)
                lines.append("")
        
        lines.append("请决定下一步 ACTION。")
        
        return "\n".join(lines)
    
    def build_observation_prompt(self, observation: str) -> str:
        """构建观察结果 Prompt
        
        Args:
            observation: 观察结果
            
        Returns:
            观察结果 Prompt
        """
        return f"OBSERVE:\n{observation}"
    
    def _build_tools_description(self) -> str:
        """构建工具描述
        
        Returns:
            工具描述文本
        """
        lines = []
        
        for tool_name, tool_info in self.TOOL_DESCRIPTIONS.items():
            lines.append(f"### {tool_name}")
            lines.append(f"描述: {tool_info['description']}")
            
            if tool_info['args']:
                lines.append("参数:")
                for arg_name, arg_desc in tool_info['args'].items():
                    lines.append(f"  - {arg_name}: {arg_desc}")
            else:
                lines.append("参数: 无")
            
            lines.append(f"示例: {tool_info['example']}")
            lines.append("")
        
        return "\n".join(lines)
    
    def add_tool_to_prompt(self, tool_name: str, tool_description: str) -> None:
        """添加自定义工具到 Prompt
        
        Args:
            tool_name: 工具名称
            tool_description: 工具描述
        """
        self.TOOL_DESCRIPTIONS[tool_name] = {
            "description": tool_description,
            "args": {},
            "example": "{}"
        }

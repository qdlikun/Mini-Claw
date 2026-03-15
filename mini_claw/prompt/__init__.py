"""Prompt 系统 - 按任务类型拆分的专用 Prompt

核心设计原则：
1. 每个 Prompt 只负责一种任务类型
2. Prompt 之间互不干扰
3. 职责单一，易于维护和测试
"""

from mini_claw.prompt.router_prompt import RouterPrompt, RouteResult
from mini_claw.prompt.script_prompt import ScriptPrompt, ScriptContext
from mini_claw.prompt.chat_prompt import ChatPrompt
from mini_claw.prompt.data_explore_prompt import DataExplorePrompt, DataExploreContext
from mini_claw.prompt.react_prompt import ReactPrompt, ReactContext

__all__ = [
    "RouterPrompt",
    "RouteResult",
    "ScriptPrompt",
    "ScriptContext",
    "ChatPrompt",
    "DataExplorePrompt",
    "DataExploreContext",
    "ReactPrompt",
    "ReactContext",
]

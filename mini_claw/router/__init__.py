"""Router - 任务路由模块

实现任务分流机制：
- SIMPLE: 简单工具调用
- SCRIPT: 脚本执行
- SKILL: 技能执行
- AGENT: 复杂任务交给 ReAct Agent
"""

from .simple_executor import SimpleExecutor
from .llm_router import LLMRouter, HybridRouter, RouterDecision

__all__ = ['SimpleExecutor', 'LLMRouter', 'HybridRouter', 'RouterDecision']

"""Router - 任务路由模块

实现任务分流机制：
- SIMPLE: 简单工具调用
- SCRIPT: 脚本执行
- SKILL: 技能执行
- AGENT: 复杂任务交给 ReAct Agent
"""

from .router import TaskRouter
from .simple_executor import SimpleExecutor
from .script_executor import ScriptExecutor
from .skill_executor import SkillExecutor

__all__ = ['TaskRouter', 'SimpleExecutor', 'ScriptExecutor', 'SkillExecutor']

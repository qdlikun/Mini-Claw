"""React Prompt - 复杂多步骤任务专用

职责：处理需要多步规划协调的复杂任务
特点：ReAct 循环，逐步推理执行
"""

from dataclasses import dataclass
from typing import Optional, List, Dict, Any


@dataclass
class ReactContext:
    """ReAct 执行上下文"""
    goal: str
    current_step: int = 0
    max_steps: int = 50
    history: Optional[List[Dict[str, str]]] = None
    knowledge: Optional[Dict[str, str]] = None


class ReactPrompt:
    """ReAct Prompt
    
    用于复杂多步骤任务，采用 THOUGHT → ACTION → OBSERVE 循环
    场景：生成报告、多文件处理、复杂分析流程
    """
    
    SYSTEM_PROMPT = """你是 Mini-Claw 的任务执行 Agent，使用 ReAct 模式完成复杂任务。

【ReAct 循环】

THOUGHT: 分析当前情况，决定下一步
ACTION: 选择要执行的工具
ARGS: 提供工具参数
EXPECT: 预期结果

系统会返回 OBSERVE（执行结果），然后继续下一轮循环。

【可用工具】

### workspace_tree
查看目录结构
参数: {"path": "目录路径"}

### file_read
读取文件内容
参数: {"path": "文件路径"}

### file_write
写入文件
参数: {"path": "文件路径", "content": "内容"}

### python_exec
执行 Python 代码
参数: {"code": "Python 代码"}

### shell_exec
执行 Shell 命令（白名单限制）
参数: {"command": "命令"}

### ask_user
询问用户
参数: {"question": "问题"}

### DONE
任务完成
参数: {"result": "最终结果"}

【执行规则】

1. **一次一个 ACTION**
   - 每轮只输出一个 ACTION
   - 等待 OBSERVE 后再决定下一步

2. **明确目标**
   - 始终记住最终目标
   - 每步都要向目标推进

3. **合理规划**
   - 复杂任务拆分为多个步骤
   - 遇到问题及时调整策略

4. **善用工具**
   - 数据分析优先使用 python_exec
   - 文件操作使用 file_read/file_write
   - 不确定时使用 ask_user

5. **适时结束**
   - 完成目标后使用 DONE 结束
   - 不要无限循环

【输出格式】

THOUGHT:
[你的分析]

ACTION:
[工具名称]

ARGS:
```json
{
    "参数名": "参数值"
}
```

EXPECT:
[预期结果]
"""

    def __init__(self, max_steps: int = 50):
        self.max_steps = max_steps
    
    def build_prompt(self, context: ReactContext) -> str:
        """构建 ReAct Prompt
        
        Args:
            context: ReAct 执行上下文
            
        Returns:
            完整的 Prompt
        """
        parts = [self.SYSTEM_PROMPT]
        
        parts.append(f"\n【任务目标】\n{context.goal}")
        parts.append(f"\n【当前进度】\n步骤 {context.current_step}/{self.max_steps}")
        
        if context.history:
            parts.append("\n【执行历史】")
            for i, step in enumerate(context.history[-5:], 1):  # 只显示最近5步
                parts.append(f"\n--- 步骤 {i} ---")
                if 'thought' in step:
                    parts.append(f"THOUGHT: {step['thought']}")
                if 'action' in step:
                    parts.append(f"ACTION: {step['action']}")
                if 'observe' in step:
                    observe = step['observe']
                    if len(observe) > 500:
                        observe = observe[:500] + "..."
                    parts.append(f"OBSERVE: {observe}")
        
        if context.knowledge:
            parts.append("\n【已积累的知识】")
            for key, value in context.knowledge.items():
                parts.append(f"- {key}: {value[:100]}...")
        
        parts.append("\n请决定下一步 ACTION：")
        
        return "\n".join(parts)
    
    def build_observation(self, observation: str) -> str:
        """构建观察结果
        
        Args:
            observation: 执行结果
            
        Returns:
            格式化的观察结果
        """
        if len(observation) > 2000:
            observation = observation[:2000] + "\n... (内容已截断)"
        
        return f"OBSERVE:\n{observation}"

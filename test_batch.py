#!/usr/bin/env python
"""测试是否是 BATCH_EXEC 导致的问题"""

from mini_claw.llm.deepseek_client import DeepSeekClient

llm = DeepSeekClient()

# 包含 BATCH_EXEC 的 system prompt
system_with_batch = """你是 Mini-Claw AI Agent。

## 可用工具

### BATCH_EXEC
描述: 【高效模式】批量执行多个操作，一步完成复杂任务。适用于需要多步协作的场景
参数:
  - steps: 操作步骤列表，每个步骤包含 action 和 args
示例: {"steps": [{"action": "WORKSPACE_TREE", "args": {"path": "data"}}]}

### DONE
描述: 任务完成
参数:
  - result: 最终结果描述
示例: {"result": "任务完成"}

## 输出格式
THOUGHT:
[分析]

ACTION:
[工具名]

ARGS:
[JSON参数]

EXPECT:
[预期结果]
"""

prompt = """任务: 列出 workspace
#!/usr/bin/env python
"""测试 Memory 和 Prompt 构建"""

from mini_claw.memory.memory_manager import MemoryManager
from mini_claw.agent.prompt_builder import PromptBuilder

# 创建 memory
memory = MemoryManager()

# 模拟第一步：workspace_tree
memory.add_step(
    thought="需要查看目录",
    action="WORKSPACE_TREE",
    args={"path": ""},
    expect="返回目录结构",
    observation='{"files": ["file1.csv", "file2.txt"], "directories": ["data"]}'
)

print("=== Memory Steps ===")
print(f"Steps count: {len(memory.steps)}")
print(f"Last step observation: {memory.get_last_step().observation}")

print("\n=== Formatted Steps ===")
print(memory.format_recent_steps())

# 构建 prompt
builder = PromptBuilder()
step_prompt = builder.build_step_prompt(
    goal="列出 workspace 目录",
    memory=memory,
    current_step=2
)

print("\n=== Step Prompt ===")
print(step_prompt)

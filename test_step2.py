#!/usr/bin/env python
"""测试第2步 LLM 调用"""

from mini_claw.llm.deepseek_client import DeepSeekClient
from mini_claw.agent.prompt_builder import PromptBuilder
from mini_claw.memory.memory_manager import MemoryManager

# 创建 memory 并添加第一步
memory = MemoryManager()
memory.add_step(
    thought="需要查看目录",
    action="WORKSPACE_TREE",
    args={"path": ""},
    expect="返回目录结构",
    observation='{"files": ["701888564_账户明细d2_20251013151824_part1.csv", "收款方汇总结果.csv"], "directories": ["data"]}'
)

# 构建 prompt
builder = PromptBuilder()
system_prompt = builder.build_system_prompt()
step_prompt = builder.build_step_prompt(
    goal="列出 workspace 目录",
    memory=memory,
    current_step=2
)

print("=== System Prompt (前500字符) ===")
print(system_prompt[:500])

print("\n=== Step Prompt ===")
print(step_prompt)

print("\n=== 调用 LLM ===")
llm = DeepSeekClient()
try:
    response = llm.generate(
        prompt=step_prompt,
        system_prompt=system_prompt,
        max_tokens=200
    )
    print(f"响应: {response}")
except Exception as e:
    print(f"错误: {e}")

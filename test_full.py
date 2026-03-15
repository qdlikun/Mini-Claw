#!/usr/bin/env python
"""测试完整 Prompt"""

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
    observation='{"files": ["test.csv"], "directories": []}'
)

# 构建完整 prompt
builder = PromptBuilder()
system_prompt = builder.build_system_prompt()
step_prompt = builder.build_step_prompt(
    goal="列出 workspace 目录",
    memory=memory,
    current_step=2
)

print(f"System Prompt 长度: {len(system_prompt)}")
print(f"Step Prompt 长度: {len(step_prompt)}")

print("\n调用 LLM...")
llm = DeepSeekClient()
try:
    response = llm.generate(
        prompt=step_prompt,
        system_prompt=system_prompt,
        max_tokens=200
    )
    print(f"响应:\n{response}")
except Exception as e:
    print(f"错误: {e}")

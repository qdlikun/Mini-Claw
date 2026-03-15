#!/usr/bin/env python
"""调试第二步 LLM 调用"""

import time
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
    observation='{"files": [], "directories": ["data"]}'
)

# 构建完整 prompt
builder = PromptBuilder()
system_prompt = builder.build_system_prompt()
step_prompt = builder.build_step_prompt(
    goal="查找工作区里的csv文件列出来",
    memory=memory,
    current_step=2
)

print(f"System Prompt 长度: {len(system_prompt)}")
print(f"Step Prompt 长度: {len(step_prompt)}")
print(f"\nStep Prompt:\n{step_prompt}")

print("\n调用 LLM...")
llm = DeepSeekClient()
start = time.time()
try:
    response = llm.generate(
        prompt=step_prompt,
        system_prompt=system_prompt,
        max_tokens=200
    )
    elapsed = time.time() - start
    print(f"耗时: {elapsed:.2f}秒")
    print(f"响应:\n{response}")
except Exception as e:
    elapsed = time.time() - start
    print(f"耗时: {elapsed:.2f}秒")
    print(f"错误: {e}")

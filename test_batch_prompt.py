#!/usr/bin/env python
"""测试批量执行 Prompt"""

from mini_claw.llm.deepseek_client import DeepSeekClient
from mini_claw.agent.prompt_builder import PromptBuilder

builder = PromptBuilder()
system_prompt = builder.build_system_prompt()

print(f"System Prompt 长度: {len(system_prompt)}")
print("\n=== System Prompt ===")
print(system_prompt)

print("\n\n测试调用 LLM...")
llm = DeepSeekClient()

try:
    response = llm.generate(
        prompt="查找工作区里的csv文件",
        system_prompt=system_prompt,
        max_tokens=300
    )
    print(f"响应:\n{response}")
except Exception as e:
    print(f"错误: {e}")

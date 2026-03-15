#!/usr/bin/env python
"""测试新的 System Prompt"""

from mini_claw.agent.prompt_builder import PromptBuilder
from mini_claw.llm.deepseek_client import DeepSeekClient

builder = PromptBuilder()
system_prompt = builder.build_system_prompt()

print(f"System Prompt 长度: {len(system_prompt)}")
print("\n=== System Prompt 前500字符 ===")
print(system_prompt[:500])

print("\n\n测试调用 LLM...")
llm = DeepSeekClient()

try:
    response = llm.generate(
        prompt="【强制批量执行】查找工作区里的csv文件\n注意：必须使用 BATCH_EXEC 一次完成，禁止分步执行！",
        system_prompt=system_prompt,
        max_tokens=300
    )
    print(f"响应:\n{response}")
except Exception as e:
    print(f"错误: {e}")

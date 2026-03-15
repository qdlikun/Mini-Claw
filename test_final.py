#!/usr/bin/env python
"""测试最终的 System Prompt"""

from mini_claw.agent.prompt_builder import PromptBuilder

builder = PromptBuilder()
system_prompt = builder.build_system_prompt()

print(f"System Prompt 长度: {len(system_prompt)}")
print("\n=== System Prompt ===")
print(system_prompt)

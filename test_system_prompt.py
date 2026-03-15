#!/usr/bin/env python
"""测试 System Prompt 是否有问题"""

import time
from mini_claw.llm.deepseek_client import DeepSeekClient
from mini_claw.agent.prompt_builder import PromptBuilder

builder = PromptBuilder()
system_prompt = builder.build_system_prompt()

print(f"System Prompt 长度: {len(system_prompt)}")
print("\n=== System Prompt 内容 ===")
print(system_prompt)

print("\n\n测试调用 LLM...")
llm = DeepSeekClient()

# 测试1：只有 user prompt，没有 system prompt
print("\n测试1: 只有 user prompt")
start = time.time()
try:
    response = llm.generate(
        prompt="列出目录中的csv文件",
        max_tokens=100
    )
    print(f"耗时: {time.time() - start:.2f}秒")
    print(f"响应: {response[:200]}")
except Exception as e:
    print(f"错误: {e}")

# 测试2：有 system prompt
print("\n测试2: 有 system prompt")
start = time.time()
try:
    response = llm.generate(
        prompt="列出目录中的csv文件",
        system_prompt=system_prompt,
        max_tokens=100
    )
    print(f"耗时: {time.time() - start:.2f}秒")
    print(f"响应: {response[:200]}")
except Exception as e:
    print(f"错误: {e}")

#!/usr/bin/env python
"""只测试第二步"""

import time
from mini_claw.llm.deepseek_client import DeepSeekClient
from mini_claw.agent.prompt_builder import PromptBuilder

builder = PromptBuilder()
system_prompt = builder.build_system_prompt()

print(f"System Prompt 长度: {len(system_prompt)}")
print("\n=== System Prompt ===")
print(system_prompt)

print("\n\n=== 测试第二步 ===")
step2_prompt = """任务: 查找工作区里的csv文件
当前步数: 2/50

## 最近执行记录

步骤 1:
  思考: 需要查看目录...
  动作: WORKSPACE_TREE
  结果: {"files": [], "directories": ["data"]}...

请决定下一步 ACTION。"""

print(f"\nStep2 Prompt:\n{step2_prompt}")

llm = DeepSeekClient()
start = time.time()
try:
    response = llm.generate(

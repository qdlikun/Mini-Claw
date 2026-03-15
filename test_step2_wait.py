#!/usr/bin/env python
"""测试第二步，等待结果"""

import time
from mini_claw.llm.deepseek_client import DeepSeekClient
from mini_claw.agent.prompt_builder import PromptBuilder

builder = PromptBuilder()
system_prompt = builder.build_system_prompt()

llm = DeepSeekClient()

# 测试第二步（带历史记录）
print("=== 测试第二步 ===")
step2_prompt = """任务: 查找工作区里的csv文件
当前步数: 2/50

## 最近执行记录

步骤 1:
  思考: 需要查看目录...
  动作: WORKSPACE_TREE
  结果: {"files": [], "directories": ["data"]}...

请决定下一步 ACTION。"""

print("开始调用 LLM...")
start = time.time()
try:
    response = llm.generate(
        prompt=step2_prompt,
        system_prompt=system_prompt,
        max_tokens=200
    )
    elapsed = time.time() - start
    print(f"完成！耗时: {elapsed:.2f}秒")
    print(f"响应:\n{response}")
except Exception as e:
    elapsed = time.time() - start
    print(f"错误！耗时: {elapsed:.2f}秒")
    print(f"错误: {e}")

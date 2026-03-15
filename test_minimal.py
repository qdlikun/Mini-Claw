#!/usr/bin/env python
"""测试极简 System Prompt"""

import time
from mini_claw.llm.deepseek_client import DeepSeekClient

llm = DeepSeekClient()

# 极简 system prompt
minimal_system = """你是 AI Agent。

输出格式：
THOUGHT:
[分析]

ACTION:
[工具名]

ARGS:
[JSON参数]

可用工具：
- workspace_tree: 查看目录
- DONE: 任务完成
"""

print("测试极简 System Prompt...")
start = time.time()
try:
    response = llm.generate(
        prompt="列出目录中的csv文件",
        system_prompt=minimal_system,
        max_tokens=100
    )
    print(f"耗时: {time.time() - start:.2f}秒")
    print(f"响应: {response[:200]}")
except Exception as e:
    print(f"错误: {e}")

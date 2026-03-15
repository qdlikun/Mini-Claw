#!/usr/bin/env python
"""简单测试 LLM 响应"""

from mini_claw.llm.deepseek_client import DeepSeekClient

llm = DeepSeekClient()

# 简单的第二步 prompt
prompt = """任务: 列出 workspace 目录
当前步数: 2/2

## 最近执行记录

步骤 1:
  思考: 需要查看目录
  动作: WORKSPACE_TREE
  结果: {"files": ["test.csv"], "directories": []}

请决定下一步 ACTION。"""

system = """你是 Mini-Claw AI Agent。

## 规则
1. 一次一个 ACTION
2. 任务完成输出 DONE

## 输出格式
THOUGHT:
[分析]

ACTION:
[工具名]

ARGS:
[JSON参数]

EXPECT:
[预期结果]"""

print("调用 LLM...")
try:
    response = llm.generate(
        prompt=prompt,
        system_prompt=system,
        max_tokens=150
    )
    print(f"响应:\n{response}")
except Exception as e:
    print(f"错误: {e}")

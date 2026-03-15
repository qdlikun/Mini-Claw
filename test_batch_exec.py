#!/usr/bin/env python
"""测试 BATCH_EXEC 完整执行流程"""

import time
from mini_claw.agent.agent_loop import AgentLoop

print("开始执行任务...")
start = time.time()

agent = AgentLoop(verbose=True, max_steps=5)
result = agent.run("查找工作区里的csv文件")

elapsed = time.time() - start
print(f"\n总耗时: {elapsed:.2f}秒")
print(f"成功: {result.success}")
print(f"结果:\n{result.result}")

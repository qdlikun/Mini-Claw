"""
测试EnhancedAgentLoopV2
"""
import sys
sys.path.insert(0, '.')

from mini_claw.agent.enhanced_agent_loop_v2 import EnhancedAgentLoopV2

# 创建Agent
agent = EnhancedAgentLoopV2(verbose=True)

print("="*60)
print("测试EnhancedAgentLoopV2")
print("="*60)

# 测试1: 基础分析
print("\n测试1: 基础数据分析")
response = agent.run("读取workspace/data/701888564_账户明细d2_20251013151824_part1.csv文件，查看前5行和列名")
print(response[:2000])  # 只打印前2000字符

print("\n" + "="*60)
print("测试完成！")

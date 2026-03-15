"""
测试颜色和进度提示
"""
import sys
sys.path.insert(0, '.')

from mini_claw.agent.enhanced_agent_loop_v2 import Colors

print("="*60)
print("测试颜色输出")
print("="*60)

print(Colors.user("用户输入测试"))
print(Colors.agent("AI回复测试"))
print(Colors.system("系统消息测试"))
print(Colors.error("错误信息测试"))
print(Colors.thinking("思考中提示测试"))

print("\n" + "="*60)
print("测试完成！")
print("="*60)

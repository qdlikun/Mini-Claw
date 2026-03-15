#!/usr/bin/env python3
"""测试 DeepSeek API 连接"""

import sys
from pathlib import Path

project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from mini_claw.llm.deepseek_client import DeepSeekClient

# 从环境变量获取 API key
import os
API_KEY = os.getenv("DEEPSEEK_API_KEY", "")

def test_api():
    print("🧪 测试 DeepSeek API 连接...")
    print("-" * 50)
    
    try:
        client = DeepSeekClient(api_key=API_KEY)
        
        # 测试健康检查
        print("\n1️⃣ 测试健康检查...")
        if client.health_check():
            print("✅ API 连接正常")
        else:
            print("❌ API 连接失败")
            return False
        
        # 测试简单生成
        print("\n2️⃣ 测试简单生成...")
        response = client.generate(
            prompt="你好，请用一句话介绍自己",
            max_tokens=50
        )
        print(f"✅ 生成成功")
        print(f"📝 响应: {response[:100]}...")
        
        # 测试流式生成
        print("\n3️⃣ 测试流式生成...")
        print("📝 流式响应: ", end="", flush=True)
        chunks = []
        for chunk in client.generate_stream(
            prompt="你好",
            max_tokens=20
        ):
            print(chunk, end="", flush=True)
            chunks.append(chunk)
        print()
        print(f"✅ 流式生成成功，共 {len(chunks)} 个片段")
        
        print("\n" + "-" * 50)
        print("🎉 所有测试通过！")
        return True
        
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_api()
    sys.exit(0 if success else 1)

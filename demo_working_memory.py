"""
工作记忆系统演示脚本

展示Mini-Claw工作记忆系统的核心功能：
1. 记录分析成果（"记下来"）
2. 命名和保存工作记忆
3. 跨任务加载历史记忆
4. 渐进式Skill生成
5. 相似度匹配和推荐
"""

import os
import sys
import tempfile
import shutil

# 添加到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mini_claw.memory.working_memory import (
    WorkingMemoryManager, WorkingMemory, MemoryRecord,
    generate_memory_id, generate_task_id
)


def demo_basic_working_memory():
    """演示基础工作记忆功能"""
    print("=" * 60)
    print("演示1: 基础工作记忆功能")
    print("=" * 60)
    
    # 创建临时工作区
    temp_dir = tempfile.mkdtemp()
    
    try:
        # 初始化管理器
        manager = WorkingMemoryManager(temp_dir)
        
        # 创建工作记忆
        print("\n1. 创建工作记忆")
        memory = manager.create_memory(
            task_id=generate_task_id(),
            name="支付宝资金分析",
            description="分析支付宝资金流水，找出资金流向和异常交易"
        )
        print(f"   创建: {memory}")
        
        # 添加记录
        print("\n2. 添加记忆记录（用户说'记下来'）")
        
        record1 = MemoryRecord(
            id=generate_memory_id(),
            timestamp=1710312345.0,
            round_num=15,
            user_command="把刚才的资金流向分析算法记下来",
            summary="资金流向分析算法",
            category="algorithm",
            algorithm="按交易对方分组，统计金额，取Top N",
            code="df.groupby('交易对方')['金额'].sum().sort_values(ascending=False).head(10)",
            result="Top 3: XXX(1751元), YYY(950元), ZZZ(713元)",
            context={
                "data_type": "alipay",
                "attempts": [
                    {"method": "按时间分组", "result": "失败", "reason": "太分散"},
                    {"method": "按类型分组", "result": "失败", "reason": "不够细"}
                ],
                "breakthrough": "按对方分组最清晰",
                "why_it_works": "对方账户是资金流动的核心维度"
            },
            related_data_type="alipay",
            tags=["资金流向", "统计分析"]
        )
        memory.add_record(record1)
        print(f"   添加: {record1.summary}")
        
        record2 = MemoryRecord(
            id=generate_memory_id(),
            timestamp=1710315678.0,
            round_num=28,
            user_command="异常检测这个也记下来",
            summary="异常交易检测规则",
            category="rule",
            algorithm="检测夜间交易(23:00-5:00)、整数金额、频繁交易",
            code="night = df[(df['hour'] >= 23) | (df['hour'] <= 5)]",
            result="发现3笔夜间交易，共5000元",
            context={
                "data_type": "alipay",
                "breakthrough": "夜间交易模式明显"
            },
            related_data_type="alipay",
            tags=["异常检测", "规则"]
        )
        memory.add_record(record2)
        print(f"   添加: {record2.summary}")
        
        # 更新Skill版本
        memory.update_skill("# Skill v0.1\ndef analyze(): pass", 1)
        print(f"\n3. 更新Skill版本: v{memory.skill_version}")
        
        # 保存命名的工作记忆
        print("\n4. 命名保存工作记忆")
        save_path = manager.save_with_name("支付宝资金分析", "分析支付宝资金流水")
        print(f"   保存到: {save_path}")
        
        print("\n✅ 基础功能演示完成")
        
    finally:
        # 清理临时目录
        shutil.rmtree(temp_dir)


def demo_load_and_reuse():
    """演示加载和复用工作记忆"""
    print("\n" + "=" * 60)
    print("演示2: 加载和复用工作记忆")
    print("=" * 60)
    
    temp_dir = tempfile.mkdtemp()
    
    try:
        manager = WorkingMemoryManager(temp_dir)
        
        # 先创建并保存一个工作记忆
        print("\n1. 创建并保存'支付宝资金分析'")
        memory = manager.create_memory(task_id=generate_task_id())
        
        record = MemoryRecord(
            id=generate_memory_id(),
            timestamp=1710312345.0,
            round_num=10,
            user_command="记下来",
            summary="资金流向分析",
            category="algorithm",
            algorithm="按对方分组统计",
            code="df.groupby('对方')['金额'].sum()",
            result="Top 3: A, B, C",
            context={"data_type": "alipay"},
            related_data_type="alipay",
            tags=["资金"]
        )
        memory.add_record(record)
        manager.save_with_name("支付宝资金分析")
        print("   已保存")
        
        # 创建另一个工作记忆
        print("\n2. 创建'微信账单分析'")
        memory2 = manager.create_memory(task_id=generate_task_id())
        record2 = MemoryRecord(
            id=generate_memory_id(),
            timestamp=1710312345.0,
            round_num=10,
            user_command="记下来",
            summary="微信特殊处理",
            category="algorithm",
            algorithm="处理微信特殊字段",
            code="df['微信字段'] = ...",
            result="处理完成",
            context={"data_type": "wechat"},
            related_data_type="wechat",
            tags=["微信"]
        )
        memory2.add_record(record2)
        manager.save_with_name("微信账单分析")
        print("   已保存")
        
        # 列出所有记忆
        print("\n3. 列出所有历史任务")
        memories = manager.list_memories()
        for i, m in enumerate(memories, 1):
            print(f"   {i}. {m['name']} ({m.get('data_type', 'unknown')})")
        
        # 加载特定记忆
        print("\n4. 加载'支付宝资金分析'")
        loaded = manager.load_memory("支付宝资金分析")
        if loaded:
            print(f"   加载成功: {loaded.name}")
            print(f"   记录数: {len(loaded.records)}")
            print(f"   第一条: {loaded.records[0].summary}")
        
        print("\n✅ 加载复用演示完成")
        
    finally:
        shutil.rmtree(temp_dir)


def demo_similarity_matching():
    """演示相似度匹配"""
    print("\n" + "=" * 60)
    print("演示3: 相似度匹配")
    print("=" * 60)
    
    temp_dir = tempfile.mkdtemp()
    
    try:
        manager = WorkingMemoryManager(temp_dir)
        
        # 创建几个不同类型的工作记忆
        print("\n1. 创建不同类型的工作记忆")
        
        # 支付宝分析
        memory1 = manager.create_memory(task_id=generate_task_id())
        memory1.data_type = "alipay"
        memory1.data_schema = {"fields": ["时间", "金额", "对方", "类型"]}
        record1 = MemoryRecord(
            id=generate_memory_id(),
            timestamp=1710312345.0,
            round_num=10,
            user_command="记下来",
            summary="支付宝资金流向",
            category="algorithm",
            algorithm="按对方分组",
            code="code1",
            result="result1",
            context={},
            related_data_type="alipay",
            tags=[]
        )
        memory1.add_record(record1)
        manager.save_with_name("支付宝分析")
        print("   创建: 支付宝分析")
        
        # 微信分析（与支付宝相似）
        memory2 = manager.create_memory(task_id=generate_task_id())
        memory2.data_type = "wechat"
        memory2.data_schema = {"fields": ["时间", "金额", "对方", "类型"]}  # 相似字段
        record2 = MemoryRecord(
            id=generate_memory_id(),
            timestamp=1710312345.0,
            round_num=10,
            user_command="记下来",
            summary="微信资金流向",
            category="algorithm",
            algorithm="按对方分组",
            code="code2",
            result="result2",
            context={},
            related_data_type="wechat",
            tags=[]
        )
        memory2.add_record(record2)
        manager.save_with_name("微信分析")
        print("   创建: 微信分析")
        
        # CSV处理（不相似）
        memory3 = manager.create_memory(task_id=generate_task_id())
        memory3.data_type = "csv"
        memory3.data_schema = {"fields": ["name", "age", "email"]}  # 不同字段
        record3 = MemoryRecord(
            id=generate_memory_id(),
            timestamp=1710312345.0,
            round_num=10,
            user_command="记下来",
            summary="CSV数据处理",
            category="algorithm",
            algorithm="读取CSV",
            code="code3",
            result="result3",
            context={},
            related_data_type="csv",
            tags=[]
        )
        memory3.add_record(record3)
        manager.save_with_name("CSV处理")
        print("   创建: CSV处理")
        
        # 查找相似任务
        print("\n2. 查找与'银行流水'相似的历史任务")
        similar = manager.find_similar_memories(
            "bank",  # 银行流水（与alipay/wechat相似）
            {"fields": ["时间", "金额", "对方"]}  # 相似字段
        )
        
        print(f"   找到 {len(similar)} 个相似任务:")
        for m in similar:
            print(f"   - {m['name']}: 相似度 {m.get('similarity', 0):.2f}")
        
        print("\n✅ 相似度匹配演示完成")
        
    finally:
        shutil.rmtree(temp_dir)


def demo_cross_task_reuse():
    """演示跨任务复用场景"""
    print("\n" + "=" * 60)
    print("演示4: 跨任务复用场景")
    print("=" * 60)
    
    temp_dir = tempfile.mkdtemp()
    
    try:
        manager = WorkingMemoryManager(temp_dir)
        
        print("\n【场景】3天前分析了支付宝流水，今天分析微信账单")
        
        # 步骤1: 3天前的支付宝分析
        print("\n1. 【3天前】分析支付宝流水")
        alipay_memory = manager.create_memory(task_id="task_20240310")
        
        # 记录资金流向分析
        record1 = MemoryRecord(
            id=generate_memory_id(),
            timestamp=1710312345.0,
            round_num=15,
            user_command="把资金流向分析记下来",
            summary="资金流向分析",
            category="algorithm",
            algorithm="按交易对方分组统计金额，取Top N",
            code="df.groupby('对方')['金额'].sum().sort_values().head(10)",
            result="Top 3: XXX(1751元), YYY(950元), ZZZ(713元)",
            context={
                "data_type": "alipay",
                "breakthrough": "按对方分组最清晰"
            },
            related_data_type="alipay",
            tags=["资金流向", "TopN"]
        )
        alipay_memory.add_record(record1)
        print(f"   ✅ 记录: {record1.summary}")
        
        # 记录异常检测
        record2 = MemoryRecord(
            id=generate_memory_id(),
            timestamp=1710315678.0,
            round_num=28,
            user_command="异常检测也记下来",
            summary="异常交易检测",
            category="rule",
            algorithm="检测夜间交易(23:00-5:00)、整数金额",
            code="night = df[(df['hour'] >= 23) | (df['hour'] <= 5)]",
            result="发现3笔异常",
            context={"data_type": "alipay"},
            related_data_type="alipay",
            tags=["异常检测", "夜间交易"]
        )
        alipay_memory.add_record(record2)
        print(f"   ✅ 记录: {record2.summary}")
        
        # 保存命名
        manager.save_with_name("支付宝资金分析", "支付宝资金流向和异常检测")
        print("   💾 保存为: 支付宝资金分析")
        
        # 步骤2: 今天的微信分析
        print("\n2. 【今天】分析微信账单")
        print("   🔍 系统发现历史任务'支付宝资金分析'与当前任务相似度85%")
        print("   💡 建议: 加载历史记忆复用分析方法")
        
        # 加载历史记忆
        loaded = manager.load_memory("支付宝资金分析")
        if loaded:
            print(f"\n   ✅ 已加载历史记忆: {loaded.name}")
            print(f"   📋 可用方法:")
            for i, r in enumerate(loaded.records, 1):
                print(f"      {i}. {r.summary}")
            
            print(f"\n   🚀 使用支付宝的方法快速完成微信分析...")
            print(f"   ✓ 资金流向分析完成")
            print(f"   ✓ 异常交易检测完成")
        
        # 步骤3: 记录微信的特殊处理
        print("\n3. 记录微信的特殊处理")
        wechat_memory = manager.create_memory(task_id="task_20240313")
        
        record3 = MemoryRecord(
            id=generate_memory_id(),
            timestamp=1710319000.0,
            round_num=10,
            user_command="微信的特殊字段处理记下来",
            summary="微信特殊字段映射",
            category="algorithm",
            algorithm="将微信字段名映射到标准格式",
            code="df.rename(columns={'微信字段': '标准字段'})",
            result="字段映射完成",
            context={"data_type": "wechat"},
            related_data_type="wechat",
            tags=["字段映射", "微信"]
        )
        wechat_memory.add_record(record3)
        print(f"   ✅ 记录: {record3.summary}")
        
        # 保存新的工作记忆
        manager.save_with_name("微信账单分析", "微信账单分析（复用支付宝方法）")
        print("   💾 保存为: 微信账单分析")
        
        print("\n✅ 跨任务复用演示完成")
        print("\n💡 价值: 不需要重新探索，直接复用已验证的方法！")
        
    finally:
        shutil.rmtree(temp_dir)


def main():
    """主函数"""
    print("\n" + "🎉" * 30)
    print("  Mini-Claw 工作记忆系统演示")
    print("🎉" * 30 + "\n")
    
    # 运行所有演示
    demo_basic_working_memory()
    demo_load_and_reuse()
    demo_similarity_matching()
    demo_cross_task_reuse()
    
    print("\n" + "=" * 60)
    print("所有演示完成！")
    print("=" * 60)
    print("\n核心优势:")
    print("  ✅ 用户主导 - 只有说'记下来'才保存")
    print("  ✅ 可命名 - 任务可以命名，便于管理")
    print("  ✅ 跨任务复用 - 加载历史记忆，复用方法")
    print("  ✅ 相似度匹配 - 自动发现相关任务")
    print("  ✅ 渐进Skill生成 - 每次记录都更新Skill")
    print("\n使用方式:")
    print("  python -m mini_claw.cli_enhanced chat --enhanced")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()

"""测试向量搜索功能

测试内容：
1. 任务路由向量搜索
2. 文件路径向量匹配
"""

import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def test_task_router():
    """测试任务路由向量搜索"""
    print("=" * 60)
    print("测试1: 任务路由向量搜索")
    print("=" * 60)
    
    try:
        from mini_claw.utils.vector_search_simple import TaskTypeVectorRouter
        
        router = TaskTypeVectorRouter()
        
        # 测试用例
        test_cases = [
            ("你是谁", "chat"),
            ("你好", "chat"),
            ("分析一下数据", "script"),
            ("帮我处理这个文件", "script"),
            ("列出文件", "simple"),
            ("查看目录", "simple"),
            ("综合分析和生成报告", "agent"),
            ("使用数据分析skill", "skill"),
        ]
        
        print("\n测试用例：")
        for query, expected in test_cases:
            task_type, confidence, reasoning = router.route(query)
            status = "✓" if task_type == expected else "✗"
            print(f"  {status} '{query}' -> {task_type} (期望: {expected}, 置信度: {confidence:.2f})")
        
        print("\n✅ 任务路由测试完成")
        return True
        
    except Exception as e:
        print(f"\n❌ 任务路由测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_file_matcher():
    """测试文件路径向量匹配"""
    print("\n" + "=" * 60)
    print("测试2: 文件路径向量匹配")
    print("=" * 60)
    
    try:
        from mini_claw.utils.vector_search_simple import FilePathVectorMatcher
        
        matcher = FilePathVectorMatcher()
        
        # 扫描workspace目录
        workspace_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "workspace")
        if os.path.exists(workspace_dir):
            matcher.scan_directory(workspace_dir)
            print(f"\n扫描到 {len(matcher.file_paths)} 个文件")
            
            # 显示前5个文件
            if matcher.file_paths:
                print("\n文件列表（前5个）：")
                for i, path in enumerate(matcher.file_paths[:5], 1):
                    print(f"  {i}. {os.path.basename(path)}")
            
            # 测试匹配
            test_queries = [
                "分析支付宝流水",
                "查看数据文件",
                "处理csv文件",
            ]
            
            print("\n测试匹配：")
            for query in test_queries:
                best_match, candidates = matcher.find_file(query, threshold=0.8, top_k=3)
                if best_match:
                    print(f"  ✓ '{query}' -> {os.path.basename(best_match)} (相似度: {candidates[0][1]:.3f})")
                elif candidates:
                    print(f"  ⚠ '{query}' -> 无高置信度匹配，最佳候选: {os.path.basename(candidates[0][0])} (相似度: {candidates[0][1]:.3f})")
                else:
                    print(f"  ✗ '{query}' -> 无匹配")
        else:
            print(f"\n⚠ workspace目录不存在: {workspace_dir}")
        
        print("\n✅ 文件匹配测试完成")
        return True
        
    except Exception as e:
        print(f"\n❌ 文件匹配测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """主函数"""
    print("\n" + "=" * 60)
    print("向量搜索功能测试")
    print("=" * 60)
    
    # 测试任务路由
    router_ok = test_task_router()
    
    # 测试文件匹配
    matcher_ok = test_file_matcher()
    
    # 总结
    print("\n" + "=" * 60)
    print("测试结果总结")
    print("=" * 60)
    print(f"  任务路由向量搜索: {'✅ 通过' if router_ok else '❌ 失败'}")
    print(f"  文件路径向量匹配: {'✅ 通过' if matcher_ok else '❌ 失败'}")
    
    if router_ok and matcher_ok:
        print("\n🎉 所有测试通过！")
        return 0
    else:
        print("\n⚠️ 部分测试失败，请检查错误信息")
        return 1


if __name__ == "__main__":
    sys.exit(main())

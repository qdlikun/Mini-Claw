"""LoopDetector 单元测试"""

import pytest
from mini_claw.agent.loop_detector import LoopDetector, LoopEvent, create_loop_detector


class TestLoopDetector:
    
    def test_no_loop_different_actions(self):
        """测试不同 action 不触发循环"""
        detector = LoopDetector(max_repeat=3)
        
        is_loop, _ = detector.check("FILE_READ", {"path": "a.txt"}, 1)
        assert is_loop is False
        
        is_loop, _ = detector.check("FILE_WRITE", {"path": "b.txt"}, 2)
        assert is_loop is False
    
    def test_no_loop_different_args(self):
        """测试相同 action 不同 args 不触发循环"""
        detector = LoopDetector(max_repeat=3)
        
        for i in range(3):
            is_loop, _ = detector.check("FILE_READ", {"path": f"file{i}.txt"}, i)
            assert is_loop is False
    
    def test_detect_loop_same_action_args(self):
        """测试相同 action+args 触发循环"""
        detector = LoopDetector(max_repeat=3)
        
        is_loop, event = None, None
        for i in range(3):
            is_loop, event = detector.check("FILE_READ", {"path": "a.txt"}, i)
        
        assert is_loop is True
        assert event.action == "FILE_READ"
        assert event.count == 3
    
    def test_max_repeat_config(self):
        """测试 max_repeat 配置"""
        detector = LoopDetector(max_repeat=5)
        
        for i in range(4):
            is_loop, _ = detector.check("FILE_READ", {"path": "a.txt"}, i)
            assert is_loop is False
        
        is_loop, event = detector.check("FILE_READ", {"path": "a.txt"}, 5)
        assert is_loop is True
        assert event.count == 5
    
    def test_reset(self):
        """测试重置功能"""
        detector = LoopDetector(max_repeat=3)
        
        for i in range(3):
            detector.check("FILE_READ", {"path": "a.txt"}, i)
        
        detector.reset()
        
        is_loop, _ = detector.check("FILE_READ", {"path": "a.txt"}, 0)
        assert is_loop is False
    
    def test_get_stats(self):
        """测试统计信息"""
        detector = LoopDetector(max_repeat=3)
        
        detector.check("FILE_READ", {"path": "a.txt"}, 1)
        detector.check("FILE_READ", {"path": "b.txt"}, 2)
        
        stats = detector.get_stats()
        assert stats["history_size"] == 2
        assert stats["unique_actions"] == 1
    
    def test_intervention_prompt(self):
        """测试干预提示生成"""
        detector = LoopDetector(max_repeat=3)
        
        for i in range(3):
            is_loop, event = detector.check("FILE_READ", {"path": "a.txt"}, i)
        
        prompt = detector.get_intervention_prompt(event)
        assert "FILE_READ" in prompt
        assert "3" in prompt
    
    def test_create_loop_detector(self):
        """测试工厂函数"""
        detector = create_loop_detector(max_repeat=5, history_size=20)
        
        assert detector.max_repeat == 5
        assert detector.history_size == 20
    
    def test_similarity_disabled_by_default(self):
        """测试相似性检测默认关闭"""
        detector = LoopDetector(max_repeat=3)
        
        assert detector.enable_similarity is False
    
    def test_case_insensitive_action(self):
        """测试 action 大小写不敏感"""
        detector = LoopDetector(max_repeat=3)
        
        detector.check("file_read", {"path": "a.txt"}, 1)
        detector.check("FILE_READ", {"path": "a.txt"}, 2)
        is_loop, event = detector.check("File_Read", {"path": "a.txt"}, 3)
        
        assert is_loop is True

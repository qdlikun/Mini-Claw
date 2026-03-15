"""Memory Manager 单元测试"""

import pytest
from datetime import datetime
from pathlib import Path
import json

from mini_claw.memory.memory_manager import MemoryManager, StepRecord, TaskSummary


class TestStepRecord:
    """StepRecord 测试类"""
    
    def test_create_step(self):
        """测试创建步骤记录"""
        step = StepRecord(
            step_number=1,
            thought="思考",
            action="FILE_READ",
            args={"path": "test.txt"},
            expect="内容",
            observation="文件内容",
        )
        
        assert step.step_number == 1
        assert step.thought == "思考"
        assert step.action == "FILE_READ"
        assert step.args == {"path": "test.txt"}
        assert step.expect == "内容"
        assert step.observation == "文件内容"
        assert isinstance(step.timestamp, datetime)
    
    def test_to_dict(self):
        """测试转换为字典"""
        step = StepRecord(
            step_number=1,
            thought="思考",
            action="FILE_READ",
            args={"path": "test.txt"},
            expect="内容",
            observation="文件内容",
        )
        
        data = step.to_dict()
        
        assert data["step_number"] == 1
        assert data["thought"] == "思考"
        assert data["action"] == "FILE_READ"
        assert data["timestamp"] is not None


class TestTaskSummary:
    """TaskSummary 测试类"""
    
    def test_create_summary(self):
        """测试创建任务摘要"""
        summary = TaskSummary(
            goal="测试任务",
            total_steps=5,
            key_actions=["FILE_READ", "FILE_WRITE"],
            key_findings=["发现1", "发现2"],
            final_result="完成",
        )
        
        assert summary.goal == "测试任务"
        assert summary.total_steps == 5
        assert summary.key_actions == ["FILE_READ", "FILE_WRITE"]
        assert summary.key_findings == ["发现1", "发现2"]
        assert summary.final_result == "完成"
    
    def test_to_dict(self):
        """测试转换为字典"""
        summary = TaskSummary(
            goal="测试任务",
            total_steps=5,
            key_actions=["FILE_READ"],
            key_findings=["发现1"],
            final_result="完成",
        )
        
        data = summary.to_dict()
        
        assert data["goal"] == "测试任务"
        assert data["total_steps"] == 5
        assert data["created_at"] is not None


class TestMemoryManager:
    """MemoryManager 测试类"""
    
    @pytest.fixture
    def memory(self):
        """创建记忆管理器实例"""
        return MemoryManager(short_term_limit=5)
    
    def test_add_step(self, memory):
        """测试添加步骤"""
        step = memory.add_step(
            thought="思考",
            action="FILE_READ",
            args={"path": "test.txt"},
            expect="内容",
            observation="文件内容",
        )
        
        assert step.step_number == 1
        assert len(memory.steps) == 1
        assert memory.current_step_number == 1
    
    def test_add_multiple_steps(self, memory):
        """测试添加多个步骤"""
        for i in range(3):
            memory.add_step(
                thought=f"思考{i}",
                action="FILE_READ",
                args={"path": f"test{i}.txt"},
                expect="内容",
                observation="内容",
            )
        
        assert len(memory.steps) == 3
        assert memory.current_step_number == 3
    
    def test_short_term_limit(self, memory):
        """测试短期记忆限制"""
        # 添加超过限制的步骤
        for i in range(7):
            memory.add_step(
                thought=f"思考{i}",
                action="FILE_READ",
                args={"path": f"test{i}.txt"},
                expect="内容",
                observation="内容",
            )
        
        # 应该只保留最近的 5 步
        assert len(memory.steps) == 5
        assert memory.current_step_number == 7
    
    def test_get_recent_steps(self, memory):
        """测试获取最近步骤"""
        for i in range(5):
            memory.add_step(
                thought=f"思考{i}",
                action="FILE_READ",
                args={},
                expect="",
                observation="",
            )
        
        # 获取全部
        all_steps = memory.get_recent_steps()
        assert len(all_steps) == 5
        
        # 获取最近 3 步
        recent = memory.get_recent_steps(3)
        assert len(recent) == 3
        assert recent[-1].thought == "思考4"
    
    def test_get_last_step(self, memory):
        """测试获取最后一步"""
        assert memory.get_last_step() is None
        
        memory.add_step(
            thought="思考",
            action="FILE_READ",
            args={},
            expect="",
            observation="",
        )
        
        last = memory.get_last_step()
        assert last is not None
        assert last.thought == "思考"
    
    def test_format_recent_steps(self, memory):
        """测试格式化最近步骤"""
        memory.add_step(
            thought="思考内容",
            action="FILE_READ",
            args={"path": "test.txt"},
            expect="内容",
            observation="观察结果",
        )
        
        formatted = memory.format_recent_steps()
        
        assert "步骤 1" in formatted
        assert "思考" in formatted
        assert "FILE_READ" in formatted
    
    def test_store_and_get_knowledge(self, memory):
        """测试存储和获取知识"""
        memory.store_knowledge("key1", "value1")
        memory.store_knowledge("key2", "value2")
        
        assert memory.get_knowledge("key1") == "value1"
        assert memory.get_knowledge("key2") == "value2"
        assert memory.get_knowledge("nonexistent") is None
    
    def test_has_knowledge(self, memory):
        """测试检查知识存在"""
        assert memory.has_knowledge("key") is False
        
        memory.store_knowledge("key", "value")
        assert memory.has_knowledge("key") is True
    
    def test_format_knowledge(self, memory):
        """测试格式化知识"""
        memory.store_knowledge("key1", "value1")
        memory.store_knowledge("key2", "value2")
        
        formatted = memory.format_knowledge()
        
        assert "已积累的知识" in formatted
        assert "key1" in formatted
        assert "key2" in formatted
    
    def test_create_task_summary(self, memory):
        """测试创建任务摘要"""
        # 添加一些步骤
        for i in range(3):
            memory.add_step(
                thought=f"思考{i}",
                action="FILE_READ",
                args={},
                expect="",
                observation=f"观察{i}",
            )
        
        summary = memory.create_task_summary(
            goal="测试任务",
            final_result="完成",
        )
        
        assert summary.goal == "测试任务"
        assert summary.final_result == "完成"
        assert summary.total_steps == 3
        assert len(summary.key_actions) > 0
    
    def test_clear(self, memory):
        """测试清空记忆"""
        memory.add_step(
            thought="思考",
            action="FILE_READ",
            args={},
            expect="",
            observation="",
        )
        memory.store_knowledge("key", "value")
        memory.create_task_summary("任务", "结果")
        
        memory.clear()
        
        assert len(memory.steps) == 0
        assert len(memory.knowledge) == 0
        assert memory.task_summary is None
        assert memory.current_step_number == 0
    
    def test_save_and_load(self, memory, tmp_path):
        """测试保存和加载"""
        # 添加数据
        memory.add_step(
            thought="思考",
            action="FILE_READ",
            args={"path": "test.txt"},
            expect="内容",
            observation="观察",
        )
        memory.store_knowledge("key", "value")
        memory.create_task_summary("任务", "结果")
        
        # 保存
        save_path = tmp_path / "memory.json"
        memory.save_to_file(save_path)
        
        # 验证文件存在
        assert save_path.exists()
        
        # 加载到新实例
        new_memory = MemoryManager()
        new_memory.load_from_file(save_path)
        
        assert len(new_memory.steps) == 1
        assert new_memory.get_knowledge("key") == "value"
        assert new_memory.task_summary is not None
        assert new_memory.current_step_number == 1

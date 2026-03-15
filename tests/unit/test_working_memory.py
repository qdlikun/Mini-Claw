"""
工作记忆系统单元测试
"""

import json
import os
import pytest
import tempfile
import shutil
from pathlib import Path

from mini_claw.memory.working_memory import (
    MemoryRecord, WorkingMemory, WorkingMemoryManager,
    generate_memory_id, generate_task_id
)


class TestMemoryRecord:
    """测试MemoryRecord类"""
    
    def test_create_memory_record(self):
        """测试创建记忆记录"""
        record = MemoryRecord(
            id="rec_001",
            timestamp=1710312345.0,
            round_num=10,
            user_command="记下来这个算法",
            summary="资金流向分析",
            category="algorithm",
            algorithm="按对方分组统计",
            code="df.groupby('对方')['金额'].sum()",
            result="Top 3: A(1000), B(800), C(600)",
            context={
                "data_type": "alipay",
                "attempts": [{"method": "按时间", "result": "失败"}],
                "breakthrough": "按对方分组最清晰"
            },
            related_data_type="alipay",
            tags=["资金流向", "统计"]
        )
        
        assert record.id == "rec_001"
        assert record.summary == "资金流向分析"
        assert record.category == "algorithm"
        assert len(record.context['attempts']) == 1
    
    def test_memory_record_to_dict(self):
        """测试记忆记录序列化"""
        record = MemoryRecord(
            id="rec_001",
            timestamp=1710312345.0,
            round_num=10,
            user_command="记下来",
            summary="测试",
            category="algorithm",
            algorithm="测试算法",
            code="test_code",
            result="测试结果"
        )
        
        data = record.to_dict()
        assert data['id'] == "rec_001"
        assert data['summary'] == "测试"
        assert 'context' in data
    
    def test_memory_record_from_dict(self):
        """测试记忆记录反序列化"""
        data = {
            "id": "rec_001",
            "timestamp": 1710312345.0,
            "round_num": 10,
            "user_command": "记下来",
            "summary": "测试",
            "category": "algorithm",
            "algorithm": "测试算法",
            "code": "test_code",
            "result": "测试结果",
            "context": {},
            "related_data_type": "",
            "tags": []
        }
        
        record = MemoryRecord.from_dict(data)
        assert record.id == "rec_001"
        assert record.summary == "测试"


class TestWorkingMemory:
    """测试WorkingMemory类"""
    
    def test_create_working_memory(self):
        """测试创建工作记忆"""
        memory = WorkingMemory(
            task_id="task_001",
            name="支付宝分析",
            description="分析支付宝资金流水"
        )
        
        assert memory.task_id == "task_001"
        assert memory.name == "支付宝分析"
        assert memory.get_record_count() == 0
        assert memory.skill_version == 0
    
    def test_add_record(self):
        """测试添加记录"""
        memory = WorkingMemory(task_id="task_001")
        
        record = MemoryRecord(
            id="rec_001",
            timestamp=1710312345.0,
            round_num=10,
            user_command="记下来",
            summary="测试记录",
            category="algorithm",
            algorithm="测试算法",
            code="test",
            result="result"
        )
        
        memory.add_record(record)
        
        assert memory.get_record_count() == 1
        assert memory.metadata['total_rounds'] == 10
        assert memory.metadata['success_count'] == 1
    
    def test_update_skill(self):
        """测试更新Skill"""
        memory = WorkingMemory(task_id="task_001")
        
        code = "def analyze(): pass"
        memory.update_skill(code, 1)
        
        assert memory.incremental_skill == code
        assert memory.skill_version == 1
    
    def test_has_records(self):
        """测试检查是否有记录"""
        memory = WorkingMemory(task_id="task_001")
        assert not memory.has_records()
        
        record = MemoryRecord(
            id="rec_001",
            timestamp=1710312345.0,
            round_num=10,
            user_command="记下来",
            summary="测试",
            category="algorithm",
            algorithm="算法",
            code="code",
            result="result"
        )
        memory.add_record(record)
        
        assert memory.has_records()
    
    def test_working_memory_to_dict(self):
        """测试工作记忆序列化"""
        memory = WorkingMemory(
            task_id="task_001",
            name="测试任务"
        )
        
        record = MemoryRecord(
            id="rec_001",
            timestamp=1710312345.0,
            round_num=10,
            user_command="记下来",
            summary="测试",
            category="algorithm",
            algorithm="算法",
            code="code",
            result="result"
        )
        memory.add_record(record)
        
        data = memory.to_dict()
        assert data['task_id'] == "task_001"
        assert data['name'] == "测试任务"
        assert len(data['records']) == 1
    
    def test_working_memory_from_dict(self):
        """测试工作记忆反序列化"""
        data = {
            "task_id": "task_001",
            "name": "测试任务",
            "description": "",
            "created_at": 1710312000.0,
            "updated_at": 1710312000.0,
            "data_type": "unknown",
            "data_schema": {},
            "records": [
                {
                    "id": "rec_001",
                    "timestamp": 1710312345.0,
                    "round_num": 10,
                    "user_command": "记下来",
                    "summary": "测试",
                    "category": "algorithm",
                    "algorithm": "算法",
                    "code": "code",
                    "result": "result",
                    "context": {},
                    "related_data_type": "",
                    "tags": []
                }
            ],
            "incremental_skill": None,
            "skill_version": 0,
            "metadata": {}
        }
        
        memory = WorkingMemory.from_dict(data)
        assert memory.task_id == "task_001"
        assert memory.name == "测试任务"
        assert len(memory.records) == 1


class TestWorkingMemoryManager:
    """测试WorkingMemoryManager类"""
    
    @pytest.fixture
    def temp_workspace(self):
        """创建临时工作区"""
        temp_dir = tempfile.mkdtemp()
        yield temp_dir
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def manager(self, temp_workspace):
        """创建管理器实例"""
        return WorkingMemoryManager(temp_workspace)
    
    def test_initialization(self, manager, temp_workspace):
        """测试初始化"""
        assert manager.workspace_path == Path(temp_workspace)
        assert (Path(temp_workspace) / "working_memory" / "named").exists()
        assert (Path(temp_workspace) / "working_memory" / "archived").exists()
        assert (Path(temp_workspace) / "working_memory" / "active").exists()
    
    def test_create_memory(self, manager):
        """测试创建工作记忆"""
        memory = manager.create_memory(
            task_id="task_001",
            name="测试任务",
            description="测试描述"
        )
        
        assert memory.task_id == "task_001"
        assert memory.name == "测试任务"
        assert manager.current_memory == memory
    
    def test_save_with_name(self, manager):
        """测试命名保存"""
        # 创建并添加记录
        memory = manager.create_memory(task_id="task_001")
        record = MemoryRecord(
            id="rec_001",
            timestamp=1710312345.0,
            round_num=10,
            user_command="记下来",
            summary="测试记录",
            category="algorithm",
            algorithm="算法",
            code="code",
            result="result"
        )
        memory.add_record(record)
        
        # 保存
        save_path = manager.save_with_name("我的分析任务", "测试描述")
        
        # 验证
        assert "我的分析任务" in save_path
        assert (manager.named_path / "我的分析任务" / "memory.json").exists()
    
    def test_load_memory(self, manager):
        """测试加载记忆"""
        # 先保存
        memory = manager.create_memory(task_id="task_001")
        record = MemoryRecord(
            id="rec_001",
            timestamp=1710312345.0,
            round_num=10,
            user_command="记下来",
            summary="测试记录",
            category="algorithm",
            algorithm="算法",
            code="code",
            result="result"
        )
        memory.add_record(record)
        manager.save_with_name("测试任务")
        
        # 加载
        loaded = manager.load_memory("测试任务")
        
        assert loaded is not None
        assert loaded.name == "测试任务"
        assert len(loaded.records) == 1
    
    def test_load_memory_not_found(self, manager):
        """测试加载不存在的记忆"""
        loaded = manager.load_memory("不存在的任务")
        assert loaded is None
    
    def test_list_memories(self, manager):
        """测试列出记忆"""
        # 创建并保存两个任务
        for i in range(2):
            memory = manager.create_memory(task_id=f"task_{i}")
            record = MemoryRecord(
                id=f"rec_{i}",
                timestamp=1710312345.0 + i,
                round_num=10,
                user_command="记下来",
                summary=f"记录{i}",
                category="algorithm",
                algorithm="算法",
                code="code",
                result="result"
            )
            memory.add_record(record)
            manager.save_with_name(f"任务{i}")
        
        # 列出
        memories = manager.list_memories()
        
        assert len(memories) == 2
    
    def test_archive_current(self, manager):
        """测试归档当前记忆"""
        memory = manager.create_memory(task_id="task_001")
        record = MemoryRecord(
            id="rec_001",
            timestamp=1710312345.0,
            round_num=10,
            user_command="记下来",
            summary="测试",
            category="algorithm",
            algorithm="算法",
            code="code",
            result="result"
        )
        memory.add_record(record)
        
        # 归档
        archive_path = manager.archive_current()
        
        assert "task_001" in archive_path
        assert (manager.archived_path / "task_001" / "memory.json").exists()
    
    def test_calculate_similarity_same_type(self, manager):
        """测试相似度计算 - 相同类型"""
        score = manager._calculate_similarity(
            "alipay", {"fields": ["时间", "金额", "对方"]},
            "alipay", {"fields": ["时间", "金额", "对方"]}
        )
        
        assert score >= 0.9  # 应该很高
    
    def test_calculate_similarity_similar_type(self, manager):
        """测试相似度计算 - 相似类型"""
        score = manager._calculate_similarity(
            "alipay", {"fields": ["时间", "金额"]},
            "wechat", {"fields": ["时间", "金额"]}
        )
        
        assert 0.5 <= score < 0.9  # 中等相似度
    
    def test_calculate_similarity_different_type(self, manager):
        """测试相似度计算 - 不同类型"""
        score = manager._calculate_similarity(
            "alipay", {"fields": ["a", "b"]},
            "csv", {"fields": ["x", "y"]}
        )
        
        assert score < 0.5  # 应该很低
    
    def test_sanitize_name(self, manager):
        """测试名称标准化"""
        assert manager._sanitize_name("Hello World") == "hello_world"
        assert manager._sanitize_name("Test-Name") == "test_name"
        assert manager._sanitize_name("Special!@#") == "special"


class TestUtilityFunctions:
    """测试工具函数"""
    
    def test_generate_memory_id(self):
        """测试生成记忆ID"""
        import time
        id1 = generate_memory_id()
        time.sleep(0.01)  # 等待10毫秒确保时间戳不同
        id2 = generate_memory_id()
        
        assert id1.startswith("rec_")
        assert id2.startswith("rec_")
        assert id1 != id2  # 应该唯一
    
    def test_generate_task_id(self):
        """测试生成任务ID"""
        task_id = generate_task_id()
        
        assert task_id.startswith("task_")
        assert len(task_id) > 10  # 包含时间戳


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

"""Task Manager 单元测试"""

import pytest
from datetime import datetime

from mini_claw.task.task_manager import TaskManager, Task, TaskStatus


class TestTask:
    """Task 测试类"""
    
    def test_create_task(self):
        """测试创建任务"""
        task = Task(
            id="test123",
            goal="测试任务",
            status=TaskStatus.PENDING,
            created_at=datetime.now(),
            updated_at=datetime.now(),
        )
        
        assert task.id == "test123"
        assert task.goal == "测试任务"
        assert task.status == TaskStatus.PENDING
        assert task.current_step == 0
    
    def test_to_dict(self):
        """测试转换为字典"""
        task = Task(
            id="test123",
            goal="测试",
            status=TaskStatus.COMPLETED,
            created_at=datetime(2024, 1, 1, 12, 0, 0),
            updated_at=datetime(2024, 1, 1, 12, 1, 0),
            result="完成",
        )
        
        data = task.to_dict()
        
        assert data["id"] == "test123"
        assert data["status"] == "completed"
        assert data["result"] == "完成"
    
    def test_from_dict(self):
        """测试从字典创建"""
        data = {
            "id": "test123",
            "goal": "测试",
            "status": "running",
            "created_at": "2024-01-01T12:00:00",
            "updated_at": "2024-01-01T12:01:00",
            "max_steps": 50,
            "current_step": 5,
            "metadata": {},
        }
        
        task = Task.from_dict(data)
        
        assert task.id == "test123"
        assert task.status == TaskStatus.RUNNING
        assert task.current_step == 5


class TestTaskManager:
    """TaskManager 测试类"""
    
    @pytest.fixture
    def manager(self, tmp_path):
        """创建 TaskManager 实例"""
        return TaskManager(tasks_dir=tmp_path)
    
    def test_create_task(self, manager):
        """测试创建任务"""
        task = manager.create_task("测试任务", max_steps=30)
        
        assert task.goal == "测试任务"
        assert task.max_steps == 30
        assert task.status == TaskStatus.PENDING
        assert len(task.id) == 8
    
    def test_start_task(self, manager):
        """测试开始任务"""
        task = manager.create_task("测试")
        started = manager.start_task(task.id)
        
        assert started is not None
        assert started.status == TaskStatus.RUNNING
    
    def test_complete_task(self, manager):
        """测试完成任务"""
        task = manager.create_task("测试")
        completed = manager.complete_task(task.id, "任务完成结果")
        
        assert completed is not None
        assert completed.status == TaskStatus.COMPLETED
        assert completed.result == "任务完成结果"
    
    def test_fail_task(self, manager):
        """测试失败任务"""
        task = manager.create_task("测试")
        failed = manager.fail_task(task.id, "出错了")
        
        assert failed is not None
        assert failed.status == TaskStatus.FAILED
        assert failed.error == "出错了"
    
    def test_update_step(self, manager):
        """测试更新步数"""
        task = manager.create_task("测试")
        updated = manager.update_step(task.id, 5)
        
        assert updated is not None
        assert updated.current_step == 5
    
    def test_load_task(self, manager):
        """测试加载任务"""
        task = manager.create_task("测试")
        loaded = manager.load_task(task.id)
        
        assert loaded is not None
        assert loaded.goal == "测试"
    
    def test_load_task_not_found(self, manager):
        """测试加载不存在的任务"""
        loaded = manager.load_task("nonexistent")
        assert loaded is None
    
    def test_list_tasks(self, manager):
        """测试列出任务"""
        manager.create_task("任务1")
        manager.create_task("任务2")
        manager.create_task("任务3")
        
        tasks = manager.list_tasks(limit=2)
        
        assert len(tasks) == 2
    
    def test_get_task_history(self, manager):
        """测试获取任务历史"""
        task = manager.create_task("测试任务")
        manager.complete_task(task.id, "完成")
        
        history = manager.get_task_history()
        
        assert len(history) == 1
        assert history[0]["goal"] == "测试任务"
        assert history[0]["status"] == "completed"
    
    def test_delete_task(self, manager):
        """测试删除任务"""
        task = manager.create_task("测试")
        deleted = manager.delete_task(task.id)
        
        assert deleted is True
        assert manager.load_task(task.id) is None
    
    def test_delete_task_not_found(self, manager):
        """测试删除不存在的任务"""
        deleted = manager.delete_task("nonexistent")
        assert deleted is False
    
    def test_get_current_task(self, manager):
        """测试获取当前任务"""
        assert manager.get_current_task() is None
        
        task = manager.create_task("测试")
        assert manager.get_current_task() == task

"""Task Manager - 任务管理器

管理任务的创建、存储和恢复：
- 任务创建和初始化
- 任务状态管理
- 任务历史记录
- 任务持久化
"""

import json
import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional, Any

from mini_claw.config.settings import TASKS_DIR


class TaskStatus(Enum):
    """任务状态"""
    PENDING = "pending"      # 待执行
    RUNNING = "running"      # 执行中
    COMPLETED = "completed"  # 已完成
    FAILED = "failed"        # 失败
    CANCELLED = "cancelled"  # 已取消


@dataclass
class Task:
    """任务定义"""
    id: str
    goal: str
    status: TaskStatus
    created_at: datetime
    updated_at: datetime
    max_steps: int = 50
    current_step: int = 0
    result: Optional[str] = None
    error: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict:
        """转换为字典"""
        data = asdict(self)
        data['status'] = self.status.value
        data['created_at'] = self.created_at.isoformat()
        data['updated_at'] = self.updated_at.isoformat()
        return data
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'Task':
        """从字典创建"""
        data = data.copy()
        data['status'] = TaskStatus(data['status'])
        data['created_at'] = datetime.fromisoformat(data['created_at'])
        data['updated_at'] = datetime.fromisoformat(data['updated_at'])
        return cls(**data)


class TaskManager:
    """任务管理器
    
    管理所有任务：
    - 创建新任务
    - 更新任务状态
    - 保存和加载任务
    - 获取任务历史
    """
    
    def __init__(self, tasks_dir: Optional[Path] = None):
        """初始化任务管理器
        
        Args:
            tasks_dir: 任务存储目录
        """
        self.tasks_dir = Path(tasks_dir or TASKS_DIR)
        self.tasks_dir.mkdir(parents=True, exist_ok=True)
        self.current_task: Optional[Task] = None
    
    def create_task(self, goal: str, max_steps: int = 50) -> Task:
        """创建新任务
        
        Args:
            goal: 任务目标
            max_steps: 最大执行步数
            
        Returns:
            创建的任务
        """
        now = datetime.now()
        task = Task(
            id=str(uuid.uuid4())[:8],  # 使用短 ID
            goal=goal,
            status=TaskStatus.PENDING,
            created_at=now,
            updated_at=now,
            max_steps=max_steps,
            current_step=0,
        )
        
        self.current_task = task
        self._save_task(task)
        
        return task
    
    def start_task(self, task_id: str) -> Optional[Task]:
        """开始执行任务
        
        Args:
            task_id: 任务 ID
            
        Returns:
            任务对象，如果不存在返回 None
        """
        task = self.load_task(task_id)
        if not task:
            return None
        
        task.status = TaskStatus.RUNNING
        task.updated_at = datetime.now()
        self._save_task(task)
        
        self.current_task = task
        return task
    
    def complete_task(self, task_id: str, result: str) -> Optional[Task]:
        """完成任务
        
        Args:
            task_id: 任务 ID
            result: 任务结果
            
        Returns:
            任务对象
        """
        task = self.load_task(task_id)
        if not task:
            return None
        
        task.status = TaskStatus.COMPLETED
        task.result = result
        task.updated_at = datetime.now()
        self._save_task(task)
        
        return task
    
    def fail_task(self, task_id: str, error: str) -> Optional[Task]:
        """标记任务失败
        
        Args:
            task_id: 任务 ID
            error: 错误信息
            
        Returns:
            任务对象
        """
        task = self.load_task(task_id)
        if not task:
            return None
        
        task.status = TaskStatus.FAILED
        task.error = error
        task.updated_at = datetime.now()
        self._save_task(task)
        
        return task
    
    def update_step(self, task_id: str, step: int) -> Optional[Task]:
        """更新任务当前步数
        
        Args:
            task_id: 任务 ID
            step: 当前步数
            
        Returns:
            任务对象
        """
        task = self.load_task(task_id)
        if not task:
            return None
        
        task.current_step = step
        task.updated_at = datetime.now()
        self._save_task(task)
        
        return task
    
    def load_task(self, task_id: str) -> Optional[Task]:
        """加载任务
        
        Args:
            task_id: 任务 ID
            
        Returns:
            任务对象，如果不存在返回 None
        """
        task_file = self.tasks_dir / f"{task_id}.json"
        
        if not task_file.exists():
            return None
        
        try:
            with open(task_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            return Task.from_dict(data)
        except Exception:
            return None
    
    def _save_task(self, task: Task) -> None:
        """保存任务到文件
        
        Args:
            task: 任务对象
        """
        task_file = self.tasks_dir / f"{task.id}.json"
        
        with open(task_file, 'w', encoding='utf-8') as f:
            json.dump(task.to_dict(), f, ensure_ascii=False, indent=2)
    
    def list_tasks(self, limit: int = 10) -> List[Task]:
        """列出任务历史
        
        Args:
            limit: 返回的最大数量
            
        Returns:
            任务列表（按时间倒序）
        """
        tasks = []
        
        # 获取所有任务文件
        for task_file in sorted(self.tasks_dir.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
            try:
                with open(task_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                task = Task.from_dict(data)
                tasks.append(task)
            except Exception:
                continue
            
            if len(tasks) >= limit:
                break
        
        return tasks
    
    def get_task_history(self) -> List[Dict]:
        """获取任务历史摘要
        
        Returns:
            任务摘要列表
        """
        tasks = self.list_tasks(limit=20)
        
        history = []
        for task in tasks:
            history.append({
                "id": task.id,
                "goal": task.goal[:50] + "..." if len(task.goal) > 50 else task.goal,
                "status": task.status.value,
                "created_at": task.created_at.strftime("%Y-%m-%d %H:%M"),
                "result": task.result[:50] + "..." if task.result and len(task.result) > 50 else task.result,
            })
        
        return history
    
    def delete_task(self, task_id: str) -> bool:
        """删除任务
        
        Args:
            task_id: 任务 ID
            
        Returns:
            是否成功删除
        """
        task_file = self.tasks_dir / f"{task_id}.json"
        
        if task_file.exists():
            task_file.unlink()
            return True
        
        return False
    
    def get_current_task(self) -> Optional[Task]:
        """获取当前任务
        
        Returns:
            当前任务
        """
        return self.current_task

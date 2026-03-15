"""
工作记忆系统 - Working Memory System

提供用户主导的记忆管理，支持：
- 记录分析成果（用户说"记下来"）
- 命名和保存工作记忆
- 跨任务加载历史记忆
- 渐进式Skill生成
"""

import json
import os
import re
import time
from dataclasses import dataclass, field, asdict
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
import logging

logger = logging.getLogger(__name__)


@dataclass
class MemoryRecord:
    """
    单条记忆记录 - 包含完整上下文
    
    当用户说"记下来"时创建，保存：
    - 成功的算法/代码
    - 完整的上下文（失败尝试、突破点、原理）
    - 关联信息（数据类型、标签）
    """
    
    # 基本信息
    id: str
    timestamp: float
    round_num: int
    
    # 用户指令
    user_command: str
    
    # AI总结
    summary: str  # 一句话总结
    category: str  # "algorithm", "finding", "pattern", "rule"
    
    # 核心内容
    algorithm: str  # 算法描述
    code: str  # 代码片段
    result: str  # 结果摘要
    
    # 完整上下文（关键！）
    context: Dict[str, Any] = field(default_factory=dict)
    # context包含：
    # - data_type: 数据类型
    # - data_schema: 数据结构
    # - attempts: 失败尝试列表 [{"method": "...", "result": "失败", "reason": "..."}]
    # - breakthrough: 突破点描述
    # - why_it_works: 为什么这个方法有效
    
    # 关联信息
    related_data_type: str = ""
    tags: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict:
        """转换为字典"""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict) -> "MemoryRecord":
        """从字典创建"""
        return cls(**data)
    
    def __str__(self) -> str:
        return f"MemoryRecord({self.summary}, {self.category})"


@dataclass
class WorkingMemory:
    """
    工作记忆容器 - 可命名
    
    一个任务对应一个WorkingMemory，包含：
    - 多条MemoryRecord（用户说"记下来"的内容）
    - 渐进式Skill代码
    - 元数据（轮数、成功率等）
    """
    
    # 基本信息
    task_id: str
    name: str = ""  # 用户可命名，如"支付宝资金分析"
    description: str = ""  # 任务描述
    
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    
    # 数据信息（首次分析时记录）
    data_type: str = "unknown"  # "alipay", "wechat", "bank", "unknown"
    data_schema: Dict[str, Any] = field(default_factory=dict)
    
    # 记忆记录列表
    records: List[MemoryRecord] = field(default_factory=list)
    
    # 渐进式Skill
    incremental_skill: Optional[str] = None
    skill_version: int = 0
    
    # 元数据
    metadata: Dict[str, Any] = field(default_factory=dict)
    # metadata包含：
    # - total_rounds: 总轮数
    # - success_count: 成功记录数
    # - failure_count: 失败尝试数
    # - keywords: 关键词列表
    
    def add_record(self, record: MemoryRecord) -> None:
        """添加记录并更新时间"""
        self.records.append(record)
        self.updated_at = time.time()
        
        # 更新元数据
        self.metadata['total_rounds'] = max(
            self.metadata.get('total_rounds', 0),
            record.round_num
        )
        self.metadata['success_count'] = self.metadata.get('success_count', 0) + 1
        
        logger.info(f"添加记忆记录: {record.summary}")
    
    def update_skill(self, skill_code: str, version: int) -> None:
        """更新Skill代码"""
        self.incremental_skill = skill_code
        self.skill_version = version
        self.updated_at = time.time()
        
        logger.info(f"更新Skill至v{version}")
    
    def has_records(self) -> bool:
        """是否有记录"""
        return len(self.records) > 0
    
    def get_record_count(self) -> int:
        """获取记录数量"""
        return len(self.records)
    
    def to_dict(self) -> Dict:
        """转换为字典"""
        data = asdict(self)
        # records需要单独处理
        data['records'] = [r.to_dict() for r in self.records]
        return data
    
    @classmethod
    def from_dict(cls, data: Dict) -> "WorkingMemory":
        """从字典创建"""
        # 处理records
        records_data = data.pop('records', [])
        records = [MemoryRecord.from_dict(r) for r in records_data]
        
        return cls(records=records, **data)
    
    def __str__(self) -> str:
        name_str = f"'{self.name}'" if self.name else self.task_id
        return f"WorkingMemory({name_str}, {len(self.records)} records, Skill v{self.skill_version})"


class WorkingMemoryManager:
    """
    工作记忆管理器
    
    负责：
    - 创建、加载、保存工作记忆
    - 命名和归档
    - 索引管理
    - 相似度匹配
    """
    
    def __init__(self, workspace_path: str = "workspace"):
        self.workspace_path = Path(workspace_path)
        self.memory_path = self.workspace_path / "working_memory"
        self.named_path = self.memory_path / "named"
        self.archived_path = self.memory_path / "archived"
        self.active_path = self.memory_path / "active"
        
        # 确保目录存在
        self._ensure_directories()
        
        # 当前工作记忆
        self.current_memory: Optional[WorkingMemory] = None
        
        # 加载的记忆（跨任务复用）
        self.loaded_memory: Optional[WorkingMemory] = None
        
        logger.info("WorkingMemoryManager初始化完成")
    
    def _ensure_directories(self) -> None:
        """确保目录结构存在"""
        self.named_path.mkdir(parents=True, exist_ok=True)
        self.archived_path.mkdir(parents=True, exist_ok=True)
        self.active_path.mkdir(parents=True, exist_ok=True)
    
    def create_memory(self, task_id: str, name: str = "", 
                     description: str = "") -> WorkingMemory:
        """创建新的工作记忆"""
        memory = WorkingMemory(
            task_id=task_id,
            name=name,
            description=description
        )
        self.current_memory = memory
        
        # 保存为当前活动记忆
        self._save_active_memory()
        
        logger.info(f"创建工作记忆: {memory}")
        return memory
    
    def load_memory(self, name: str) -> Optional[WorkingMemory]:
        """
        加载命名的工作记忆
        
        Args:
            name: 工作记忆名称
        
        Returns:
            WorkingMemory或None
        """
        safe_name = self._sanitize_name(name)
        memory_file = self.named_path / safe_name / "memory.json"
        
        if not memory_file.exists():
            logger.warning(f"未找到工作记忆: {name}")
            return None
        
        try:
            with open(memory_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            memory = WorkingMemory.from_dict(data)
            self.loaded_memory = memory
            
            # 更新最后使用时间
            self._update_last_used(name)
            
            logger.info(f"加载工作记忆: {memory}")
            return memory
            
        except Exception as e:
            logger.error(f"加载工作记忆失败: {e}")
            return None
    
    def save_with_name(self, name: str, description: str = "") -> str:
        """
        命名并保存当前工作记忆
        
        Args:
            name: 名称
            description: 描述
        
        Returns:
            保存路径
        """
        if not self.current_memory:
            raise ValueError("没有当前工作记忆可保存")
        
        # 更新名称和描述
        self.current_memory.name = name
        self.current_memory.description = description
        
        safe_name = self._sanitize_name(name)
        save_dir = self.named_path / safe_name
        save_dir.mkdir(parents=True, exist_ok=True)
        
        # 保存记忆
        memory_file = save_dir / "memory.json"
        with open(memory_file, 'w', encoding='utf-8') as f:
            json.dump(self.current_memory.to_dict(), f, indent=2, ensure_ascii=False)
        
        # 保存Skill（如果有）
        if self.current_memory.incremental_skill:
            skill_file = save_dir / f"skill_v{self.current_memory.skill_version}.py"
            with open(skill_file, 'w', encoding='utf-8') as f:
                f.write(self.current_memory.incremental_skill)
        
        # 更新索引
        self._update_index(name, safe_name, save_dir)
        
        logger.info(f"保存工作记忆: {name} -> {save_dir}")
        return str(save_dir)
    
    def archive_current(self) -> str:
        """
        归档当前工作记忆
        
        Returns:
            归档路径
        """
        if not self.current_memory:
            raise ValueError("没有当前工作记忆可归档")
        
        archive_dir = self.archived_path / self.current_memory.task_id
        archive_dir.mkdir(parents=True, exist_ok=True)
        
        # 保存记忆
        memory_file = archive_dir / "memory.json"
        with open(memory_file, 'w', encoding='utf-8') as f:
            json.dump(self.current_memory.to_dict(), f, indent=2, ensure_ascii=False)
        
        # 保存Skill（如果有）
        if self.current_memory.incremental_skill:
            skill_file = archive_dir / f"skill_v{self.current_memory.skill_version}.py"
            with open(skill_file, 'w', encoding='utf-8') as f:
                f.write(self.current_memory.incremental_skill)
        
        logger.info(f"归档工作记忆: {archive_dir}")
        return str(archive_dir)
    
    def list_memories(self, data_type: str = None) -> List[Dict]:
        """
        列出所有命名的工作记忆
        
        Args:
            data_type: 按数据类型过滤
        
        Returns:
            记忆信息列表
        """
        index = self._load_index()
        memories = index.get('memories', [])
        
        # 按数据类型过滤
        if data_type:
            memories = [m for m in memories if m.get('data_type') == data_type]
        
        # 按最后使用时间排序
        memories.sort(key=lambda x: x.get('last_used', ''), reverse=True)
        
        return memories
    
    def find_similar_memories(self, current_data_type: str,
                             current_schema: Dict) -> List[Dict]:
        """
        查找相似的历史任务
        
        Args:
            current_data_type: 当前数据类型
            current_schema: 当前数据结构
        
        Returns:
            按相似度排序的记忆列表
        """
        all_memories = self.list_memories()
        
        scored_memories = []
        for memory in all_memories:
            score = self._calculate_similarity(
                current_data_type, current_schema,
                memory.get('data_type', 'unknown'),
                memory.get('schema', {})
            )
            if score > 0.5:  # 阈值
                memory['similarity'] = score
                scored_memories.append(memory)
        
        # 按相似度排序
        scored_memories.sort(key=lambda x: x['similarity'], reverse=True)
        
        return scored_memories[:5]  # 返回Top 5
    
    def _calculate_similarity(self, type1: str, schema1: Dict,
                             type2: str, schema2: Dict) -> float:
        """
        计算两个任务的相似度
        
        算法：
        - 数据类型相同：+0.4
        - 数据类型相似（如alipay和wechat）：+0.3
        - 字段重叠度：最高+0.6
        """
        score = 0.0
        
        # 数据类型相似度
        if type1 == type2:
            score += 0.4
        elif self._is_similar_type(type1, type2):
            score += 0.3
        
        # 字段相似度（Jaccard系数）
        fields1 = set(schema1.get('fields', []))
        fields2 = set(schema2.get('fields', []))
        if fields1 and fields2:
            intersection = len(fields1 & fields2)
            union = len(fields1 | fields2)
            if union > 0:
                score += 0.6 * (intersection / union)
        
        return min(score, 1.0)
    
    def _is_similar_type(self, type1: str, type2: str) -> bool:
        """判断两个数据类型是否相似"""
        # 定义相似类型组
        similar_groups = [
            {'alipay', 'wechat', 'bank'},  # 资金类
            {'csv', 'excel', 'json'},      # 数据文件类
        ]
        
        for group in similar_groups:
            if type1 in group and type2 in group:
                return True
        
        return False
    
    def _sanitize_name(self, name: str) -> str:
        """标准化名称（用于文件名）"""
        # 转小写，替换空格为下划线
        safe = name.lower().replace(' ', '_').replace('-', '_')
        # 移除特殊字符
        safe = re.sub(r'[^\w_]', '', safe)
        return safe
    
    def _save_active_memory(self) -> None:
        """保存当前活动记忆"""
        if not self.current_memory:
            return
        
        active_file = self.active_path / "current.json"
        with open(active_file, 'w', encoding='utf-8') as f:
            json.dump(self.current_memory.to_dict(), f, indent=2, ensure_ascii=False)
    
    def _load_index(self) -> Dict:
        """加载记忆索引"""
        index_file = self.workspace_path / "memory_index.json"
        
        if not index_file.exists():
            return {'indexed_at': datetime.now().isoformat(), 'memories': []}
        
        try:
            with open(index_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"加载索引失败: {e}")
            return {'indexed_at': datetime.now().isoformat(), 'memories': []}
    
    def _update_index(self, name: str, safe_name: str, save_dir: Path) -> None:
        """更新记忆索引"""
        index = self._load_index()
        
        # 查找或创建条目
        memory_entry = None
        for m in index['memories']:
            if m['name'] == name:
                memory_entry = m
                break
        
        if not memory_entry:
            memory_entry = {}
            index['memories'].append(memory_entry)
        
        # 更新信息
        memory_entry.update({
            'name': name,
            'safe_name': safe_name,
            'path': str(save_dir.relative_to(self.workspace_path)),
            'data_type': self.current_memory.data_type if self.current_memory else 'unknown',
            'record_count': len(self.current_memory.records) if self.current_memory else 0,
            'created_at': datetime.now().isoformat(),
            'last_used': datetime.now().isoformat()
        })
        
        # 保存索引
        index['indexed_at'] = datetime.now().isoformat()
        index_file = self.workspace_path / "memory_index.json"
        with open(index_file, 'w', encoding='utf-8') as f:
            json.dump(index, f, indent=2, ensure_ascii=False)
    
    def _update_last_used(self, name: str) -> None:
        """更新最后使用时间"""
        index = self._load_index()
        
        for m in index['memories']:
            if m['name'] == name:
                m['last_used'] = datetime.now().isoformat()
                break
        
        # 保存索引
        index_file = self.workspace_path / "memory_index.json"
        with open(index_file, 'w', encoding='utf-8') as f:
            json.dump(index, f, indent=2, ensure_ascii=False)


# 便捷函数
def generate_memory_id() -> str:
    """生成记忆记录ID"""
    return f"rec_{int(time.time() * 1000)}"


def generate_task_id() -> str:
    """生成任务ID"""
    return f"task_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

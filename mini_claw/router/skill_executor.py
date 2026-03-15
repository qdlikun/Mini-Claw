"""Skill Executor - 技能执行器

执行预定义的 skills
"""

import re
from typing import Optional, Dict, Any
from dataclasses import dataclass


@dataclass
class TaskResult:
    """任务执行结果"""
    success: bool
    result: str
    total_steps: int
    error: Optional[str] = None


class SkillExecutor:
    """技能执行器
    
    调用预定义的 skills 执行任务
    """
    
    def __init__(self, skill_manager):
        """初始化
        
        Args:
            skill_manager: Skill 管理器
        """
        self.skill_manager = skill_manager
    
    def run(self, task: str) -> TaskResult:
        """执行 skill 任务
        
        Args:
            task: 任务描述
            
        Returns:
            执行结果
        """
        try:
            # 解析 skill 名称和参数
            skill_name, params = self._parse_skill_task(task)
            
            if not skill_name:
                return TaskResult(
                    success=False,
                    result="",
                    total_steps=1,
                    error="无法识别 skill 名称"
                )
            
            print(f"🔧 执行 skill: {skill_name}")
            
            # 执行 skill
            result = self.skill_manager.execute_skill(skill_name, **params)
            
            return TaskResult(
                success=True,
                result=str(result),
                total_steps=1
            )
            
        except Exception as e:
            return TaskResult(
                success=False,
                result="",
                total_steps=1,
                error=f"Skill 执行失败: {e}"
            )
    
    def _parse_skill_task(self, task: str) -> tuple:
        """解析 skill 任务
        
        从任务描述中提取 skill 名称和参数
        
        Returns:
            (skill_name, params)
        """
        task_lower = task.lower()
        
        # 匹配 "使用 xxx skill" 或 "用 xxx skill"
        match = re.search(r'使用\s+(\w+)\s+skill', task_lower)
        if match:
            skill_name = match.group(1)
            params = self._extract_params(task)
            return skill_name, params
        
        # 匹配 "xxx skill"
        match = re.search(r'(\w+)\s+skill', task_lower)
        if match:
            skill_name = match.group(1)
            params = self._extract_params(task)
            return skill_name, params
        
        # 特定技能关键词
        if '文件操作' in task_lower or 'file' in task_lower:
            return 'file_operations', self._extract_params(task)
        
        if '数据分析' in task_lower or 'data' in task_lower:
            return 'data_analysis', self._extract_params(task)
        
        if '代码执行' in task_lower or 'code' in task_lower:
            return 'code_execution', self._extract_params(task)
        
        return None, {}
    
    def _extract_params(self, task: str) -> Dict[str, Any]:
        """提取参数
        
        从任务描述中提取参数，如文件路径等
        """
        params = {}
        
        # 移除 "使用 xxx skill" 部分，只保留后面的内容
        # 方法：按 skill 分割，取后半部分
        task_lower = task.lower()
        if 'skill' in task_lower:
            parts = task_lower.split('skill', 1)
            clean_task = parts[1] if len(parts) > 1 else task
        else:
            clean_task = task
        
        # 提取文件路径（带引号）
        path_match = re.search(r'["\']([^"\']+)["\']', clean_task)
        if path_match:
            params['path'] = path_match.group(1)
        else:
            # 尝试匹配路径模式
            # 优先匹配 data/xxx.csv 格式
            path_match = re.search(r'data/[\w\-]+\.\w+', clean_task)
            if path_match:
                params['path'] = path_match.group(0)
            else:
                # 匹配其他路径格式 xxx/xxx.xxx
                path_match = re.search(r'[\w\-]+/[\w\-]+\.\w+', clean_task)
                if path_match:
                    params['path'] = path_match.group(0)
        
        # 提取动作
        if '读取' in task or 'read' in task.lower():
            params['action'] = 'read'
        elif '写入' in task or 'write' in task.lower():
            params['action'] = 'write'
        elif '分析' in task or 'analyze' in task.lower():
            params['action'] = 'analyze'
        elif '执行' in task or 'execute' in task.lower():
            params['action'] = 'execute'
        
        return params

"""Task Analyzer - 任务分析器

识别任务类型，提供优化建议和模板
"""

import re
from typing import Dict, Any


class TaskAnalyzer:
    """任务分析器
    
    分析用户任务，识别任务类型，提供优化建议
    """
    
    # 任务模式匹配
    PATTERNS = {
        # 查找类任务
        r'查找.*?文件': 'FILE_SEARCH',
        r'搜索.*?文件': 'FILE_SEARCH',
        r'列出.*?文件': 'FILE_LIST',
        r'find.*?file': 'FILE_SEARCH',
        r'search.*?file': 'FILE_SEARCH',
        r'list.*?file': 'FILE_LIST',
        
        # 目录查看
        r'查看.*?目录': 'DIR_VIEW',
        r'显示.*?结构': 'DIR_VIEW',
        r'show.*?directory': 'DIR_VIEW',
        
        # 代码执行
        r'运行.*?代码': 'CODE_EXEC',
        r'执行.*?脚本': 'CODE_EXEC',
        r'run.*?code': 'CODE_EXEC',
    }
    
    # 任务类型模板
    TEMPLATES = {
        'FILE_SEARCH': {
            'description': '文件查找任务',
            'should_batch': True,
            'hint': '使用BATCH_EXEC: SHELL_EXEC查找 + DONE',
            'example_steps': [
                {'action': 'SHELL_EXEC', 'args': {'command': 'dir /s /b *.csv'}},
                {'action': 'DONE', 'args': {'result': '查找完成'}}
            ]
        },
        'FILE_LIST': {
            'description': '文件列表任务',
            'should_batch': True,
            'hint': '使用BATCH_EXEC: WORKSPACE_TREE + 过滤',
            'example_steps': [
                {'action': 'WORKSPACE_TREE', 'args': {'path': ''}},
                {'action': 'DONE', 'args': {'result': '列表完成'}}
            ]
        },
        'DIR_VIEW': {
            'description': '目录查看任务',
            'should_batch': False,
            'hint': '直接使用WORKSPACE_TREE',
            'example_steps': [
                {'action': 'WORKSPACE_TREE', 'args': {'path': ''}},
                {'action': 'DONE', 'args': {'result': '查看完成'}}
            ]
        },
        'CODE_EXEC': {
            'description': '代码执行任务',
            'should_batch': False,
            'hint': '直接使用PYTHON_EXEC或SHELL_EXEC',
            'example_steps': [
                {'action': 'PYTHON_EXEC', 'args': {'code': 'print("hello")'}},
                {'action': 'DONE', 'args': {'result': '执行完成'}}
            ]
        },
        'GENERAL': {
            'description': '一般任务',
            'should_batch': False,
            'hint': '根据任务复杂度选择工具',
            'example_steps': []
        }
    }
    
    def analyze(self, goal: str) -> Dict[str, Any]:
        """分析任务
        
        Args:
            goal: 任务描述
            
        Returns:
            分析结果，包含类型、建议、是否应该批量执行
        """
        goal_lower = goal.lower()
        
        # 匹配任务类型
        for pattern, task_type in self.PATTERNS.items():
            if re.search(pattern, goal_lower):
                template = self.TEMPLATES.get(task_type, self.TEMPLATES['GENERAL'])
                return {
                    'type': task_type,
                    'description': template['description'],
                    'should_batch': template['should_batch'],
                    'hint': template['hint'],
                    'example_steps': template['example_steps']
                }
        
        # 默认返回一般任务
        return {
            'type': 'GENERAL',
            'description': '一般任务',
            'should_batch': False,
            'hint': '根据任务复杂度选择工具',
            'example_steps': []
        }
    
    def is_file_search(self, goal: str) -> bool:
        """判断是否是文件查找任务
        
        Args:
            goal: 任务描述
            
        Returns:
            是否是文件查找任务
        """
        analysis = self.analyze(goal)
        return analysis['type'] in ['FILE_SEARCH', 'FILE_LIST']

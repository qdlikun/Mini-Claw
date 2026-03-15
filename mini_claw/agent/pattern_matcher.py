"""Pattern Matcher - 任务模式匹配器

识别常见任务模式，直接执行，跳过 LLM 决策
"""

import platform
import re
import time
from typing import Optional, Dict, Any, List
from dataclasses import dataclass


IS_WINDOWS = platform.system() == "Windows"


def _get_find_command(extension: str) -> str:
    """获取跨平台的文件查找命令
    
    Args:
        extension: 文件扩展名（如 csv, txt, py）
        
    Returns:
        对应平台的查找命令
    """
    if IS_WINDOWS:
        return f"dir /s /b *.{extension}"
    else:
        return f"find . -name '*.{extension}'"


@dataclass
class TaskResult:
    """任务执行结果"""
    success: bool
    result: str
    total_steps: int
    error: Optional[str] = None


class TaskPatternMatcher:
    """任务模式匹配器
    
    识别常见任务，直接执行，0 LLM 调用
    """
    
    @property
    def PATTERNS(self) -> Dict[str, Dict[str, Any]]:
        """动态生成任务模式（支持跨平台）"""
        return {
            r'查找.*?csv': {
                "type": "shell",
                "command": _get_find_command("csv"),
                "response": "找到CSV文件:\n{result}",
            },
            r'搜索.*?csv': {
                "type": "shell",
                "command": _get_find_command("csv"),
                "response": "找到CSV文件:\n{result}",
            },
            r'查找.*?txt': {
                "type": "shell",
                "command": _get_find_command("txt"),
                "response": "找到TXT文件:\n{result}",
            },
            r'搜索.*?txt': {
                "type": "shell",
                "command": _get_find_command("txt"),
                "response": "找到TXT文件:\n{result}",
            },
            r'查找.*?py': {
                "type": "shell",
                "command": _get_find_command("py"),
                "response": "找到Python文件:\n{result}",
            },
            r'搜索.*?python': {
                "type": "shell",
                "command": _get_find_command("py"),
                "response": "找到Python文件:\n{result}",
            },
            r'查找.*?json': {
                "type": "shell",
                "command": _get_find_command("json"),
                "response": "找到JSON文件:\n{result}",
            },
            r'查找.*?xlsx': {
                "type": "shell",
                "command": _get_find_command("xlsx"),
                "response": "找到Excel文件:\n{result}",
            },
            r'查找.*?文件': {
                "type": "tool",
                "action": "WORKSPACE_TREE",
                "args": {"path": ""},
            },
            r'查看.*?目录': {
                "type": "tool",
                "action": "WORKSPACE_TREE",
                "args": {"path": ""},
            },
            r'列出.*?目录': {
                "type": "tool",
                "action": "WORKSPACE_TREE",
                "args": {"path": ""},
            },
            r'show.*?directory': {
                "type": "tool",
                "action": "WORKSPACE_TREE",
                "args": {"path": ""},
            },
        }
    
    def __init__(self, shell_executor, action_handlers):
        """初始化
        
        Args:
            shell_executor: Shell 执行器
            action_handlers: 工具处理器映射
        """
        self.shell_executor = shell_executor
        self.action_handlers = action_handlers
    
    def match_and_execute(self, goal: str) -> Optional[TaskResult]:
        """匹配任务模式并执行
        
        Args:
            goal: 任务描述
            
        Returns:
            如果匹配则返回结果，否则返回 None
        """
        goal_lower = goal.lower()
        
        for pattern, config in self.PATTERNS.items():
            if re.search(pattern, goal_lower, re.IGNORECASE):
                return self._execute_template(config)
        
        return None
    
    def _execute_template(self, config: Dict[str, Any]) -> TaskResult:
        """执行模板任务
        
        Args:
            config: 任务配置
            
        Returns:
            执行结果
        """
        task_type = config.get("type")
        
        try:
            if task_type == "shell":
                # 执行 Shell 命令
                cmd = config["command"]
                result = self.shell_executor.execute(cmd)
                output = result.stdout if result.stdout else "未找到文件"
                
                # 格式化响应
                response = config["response"].format(result=output)
                
                return TaskResult(
                    success=True,
                    result=response,
                    total_steps=1,
                )
            
            elif task_type == "tool":
                # 执行工具
                action = config["action"]
                args = config.get("args", {})
                
                handler = self.action_handlers.get(action)
                if handler:
                    result = handler(args)
                    return TaskResult(
                        success=True,
                        result=result,
                        total_steps=1,
                    )
                else:
                    return TaskResult(
                        success=False,
                        result="",
                        total_steps=1,
                        error=f"未知工具: {action}",
                    )
            
            else:
                return TaskResult(
                    success=False,
                    result="",
                    total_steps=1,
                    error=f"未知任务类型: {task_type}",
                )
        
        except Exception as e:
            return TaskResult(
                success=False,
                result="",
                total_steps=1,
                error=f"执行失败: {e}",
            )
    
    def get_matched_pattern(self, goal: str) -> Optional[str]:
        """获取匹配的模式（用于调试）
        
        Args:
            goal: 任务描述
            
        Returns:
            匹配的模式，如果没有则返回 None
        """
        goal_lower = goal.lower()
        
        for pattern in self.PATTERNS.keys():
            if re.search(pattern, goal_lower, re.IGNORECASE):
                return pattern
        
        return None

"""搜索工具 - 文件搜索和内容搜索

修改记录：
- 2026-03-15 04:00:00 - 创建，添加 Glob 和 Grep 工具
"""

import os
import re
import fnmatch
from pathlib import Path
from typing import List, Dict, Any, Optional

from mini_claw.config.settings import WORKSPACE_DIR


class SearchTools:
    """搜索工具类
    
    提供：
    - Glob: 文件模式匹配搜索
    - Grep: 文件内容搜索
    """
    
    def __init__(self, workspace_dir: Path = None):
        """初始化
        
        Args:
            workspace_dir: 工作目录，默认使用配置
        """
        self.workspace_dir = Path(workspace_dir) if workspace_dir else Path(WORKSPACE_DIR)
    
    def glob(
        self,
        pattern: str,
        path: str = None,
        ignore: List[str] = None
    ) -> List[str]:
        """文件模式匹配搜索
        
        Args:
            pattern: glob 模式，如 "*.py", "**/*.md"
            path: 搜索起始路径，默认为 workspace 根目录
            ignore: 忽略的模式列表
            
        Returns:
            匹配的文件路径列表
        """
        # 2026-03-15 04:00:00 - 确定搜索路径
        search_path = Path(path) if path else self.workspace_dir
        if not search_path.is_absolute():
            search_path = self.workspace_dir / search_path
        
        # 2026-03-15 04:00:00 - 默认忽略模式
        if ignore is None:
            ignore = ['__pycache__', '.git', 'node_modules', '.venv', '*.pyc']
        
        results = []
        
        # 2026-03-15 04:00:00 - 使用 rglob 递归搜索
        try:
            for match in search_path.rglob(pattern):
                # 检查是否在忽略列表中
                rel_path = str(match.relative_to(search_path))
                should_ignore = False
                for ignore_pattern in ignore:
                    if fnmatch.fnmatch(rel_path, ignore_pattern):
                        should_ignore = True
                        break
                    if any(fnmatch.fnmatch(part, ignore_pattern) for part in match.parts):
                        should_ignore = True
                        break
                
                if not should_ignore:
                    results.append(str(match))
        except Exception as e:
            return [f"错误: {e}"]
        
        # 2026-03-15 04:00:00 - 按修改时间排序
        results.sort(key=lambda x: os.path.getmtime(x) if os.path.exists(x) else 0, reverse=True)
        
        return results
    
    def grep(
        self,
        pattern: str,
        path: str = None,
        file_pattern: str = "*",
        ignore: List[str] = None,
        output_mode: str = "content",
        n: bool = True,
        head_limit: int = 100
    ) -> str:
        """文件内容搜索
        
        Args:
            pattern: 正则表达式模式
            path: 搜索起始路径
            file_pattern: 文件模式，如 "*.py"
            ignore: 忽略的模式列表
            output_mode: 输出模式 - "content" 显示内容, "files_with_matches" 只显示文件名
            n: 是否显示行号
            head_limit: 限制输出数量
            
        Returns:
            搜索结果
        """
        # 2026-03-15 04:00:00 - 确定搜索路径
        search_path = Path(path) if path else self.workspace_dir
        if not search_path.is_absolute():
            search_path = self.workspace_dir / search_path
        
        # 2026-03-15 04:00:00 - 默认忽略模式
        if ignore is None:
            ignore = ['__pycache__', '.git', 'node_modules', '.venv', '*.pyc']
        
        results = []
        files_with_matches = []
        total_matches = 0
        
        try:
            regex = re.compile(pattern, re.IGNORECASE)
        except re.error as e:
            return f"错误: 正则表达式无效 - {e}"
        
        # 2026-03-15 04:00:00 - 遍历文件
        try:
            for file_path in search_path.rglob(file_pattern):
                if not file_path.is_file():
                    continue
                
                # 检查是否在忽略列表中
                rel_path = str(file_path.relative_to(search_path))
                should_ignore = False
                for ignore_pattern in ignore:
                    if fnmatch.fnmatch(rel_path, ignore_pattern):
                        should_ignore = True
                        break
                    if any(fnmatch.fnmatch(part, ignore_pattern) for part in file_path.parts):
                        should_ignore = True
                        break
                
                if should_ignore:
                    continue
                
                # 2026-03-15 04:00:00 - 读取文件内容
                try:
                    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                        lines = f.readlines()
                except:
                    continue
                
                # 2026-03-15 04:00:00 - 搜索匹配
                file_matches = []
                for i, line in enumerate(lines, 1):
                    if regex.search(line):
                        file_matches.append((i, line.rstrip()))
                        total_matches += 1
                
                if file_matches:
                    files_with_matches.append(str(file_path))
                    
                    if output_mode == "content":
                        for line_num, line_content in file_matches:
                            if len(results) < head_limit:
                                if n:
                                    results.append(f"{file_path}:{line_num}: {line_content}")
                                else:
                                    results.append(f"{file_path}: {line_content}")
        
        except Exception as e:
            return f"错误: {e}"
        
        # 2026-03-15 04:00:00 - 格式化输出
        if output_mode == "files_with_matches":
            return "\n".join(files_with_matches)
        else:
            if not results:
                return "未找到匹配"
            
            output = "\n".join(results)
            if total_matches > head_limit:
                output += f"\n... 共 {total_matches} 个匹配，显示前 {head_limit} 个"
            
            return output

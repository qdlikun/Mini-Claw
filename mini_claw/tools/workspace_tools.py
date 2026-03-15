"""Workspace 工具 - 目录操作和路径验证"""

import os
from pathlib import Path
from typing import List, Optional, Union

from mini_claw.config.settings import WORKSPACE_DIR, MAX_FILE_SIZE


class WorkspaceError(Exception):
    """Workspace 操作错误"""
    pass


class PathSecurityError(WorkspaceError):
    """路径安全错误 - 尝试访问 workspace 外的路径"""
    pass


class WorkspaceTools:
    """Workspace 工具类
    
    提供安全的目录操作功能：
    - 目录遍历
    - 路径验证
    - 安全检查
    """
    
    def __init__(self, workspace_dir: Optional[Path] = None):
        """初始化 Workspace 工具
        
        Args:
            workspace_dir: workspace 目录路径，默认使用配置中的路径
        """
        self.workspace_dir = Path(workspace_dir or WORKSPACE_DIR).resolve()
    
    def tree(self, path: str = "", max_depth: int = 3) -> List[dict]:
        """获取目录树结构
        
        Args:
            path: 相对 workspace 的路径
            max_depth: 最大遍历深度
            
        Returns:
            目录树列表，每个元素包含 name, type, children
            
        Raises:
            PathSecurityError: 路径超出 workspace
            WorkspaceError: 目录不存在或无法访问
        """
        full_path = self._resolve_path(path)
        
        if not full_path.exists():
            raise WorkspaceError(f"路径不存在: {path}")
        
        if not full_path.is_dir():
            raise WorkspaceError(f"不是目录: {path}")
        
        return self._build_tree(full_path, max_depth, current_depth=0)
    
    def _build_tree(self, path: Path, max_depth: int, current_depth: int) -> List[dict]:
        """递归构建目录树
        
        Args:
            path: 当前路径
            max_depth: 最大深度
            current_depth: 当前深度
            
        Returns:
            目录树列表
        """
        if current_depth >= max_depth:
            return []
        
        result = []
        
        try:
            entries = sorted(path.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower()))
        except PermissionError:
            return []
        
        for entry in entries:
            # 跳过隐藏文件
            if entry.name.startswith('.'):
                continue
            
            item = {
                "name": entry.name,
                "type": "directory" if entry.is_dir() else "file",
                "size": entry.stat().st_size if entry.is_file() else None,
            }
            
            if entry.is_dir() and current_depth < max_depth - 1:
                item["children"] = self._build_tree(entry, max_depth, current_depth + 1)
            
            result.append(item)
        
        return result
    
    def list_files(self, path: str = "") -> List[dict]:
        """列出目录中的文件
        
        Args:
            path: 相对 workspace 的路径
            
        Returns:
            文件列表，每个元素包含 name, type, size
        """
        full_path = self._resolve_path(path)
        
        if not full_path.exists():
            raise WorkspaceError(f"路径不存在: {path}")
        
        if not full_path.is_dir():
            raise WorkspaceError(f"不是目录: {path}")
        
        result = []
        try:
            for entry in full_path.iterdir():
                if entry.name.startswith('.'):
                    continue
                
                result.append({
                    "name": entry.name,
                    "type": "directory" if entry.is_dir() else "file",
                    "size": entry.stat().st_size if entry.is_file() else None,
                })
        except PermissionError as e:
            raise WorkspaceError(f"无法访问目录: {e}")
        
        return result
    
    def validate_path(self, path: str) -> bool:
        """验证路径是否在 workspace 内
        
        Args:
            path: 要验证的路径（相对或绝对）
            
        Returns:
            是否在 workspace 内
        """
        try:
            self._resolve_path(path)
            return True
        except PathSecurityError:
            return False
    
    def is_safe_path(self, path: str) -> bool:
        """检查路径是否安全
        
        检查：
        - 路径在 workspace 内
        - 路径存在
        - 不是符号链接（防止目录遍历）
        
        Args:
            path: 要检查的路径
            
        Returns:
            是否安全
        """
        try:
            full_path = self._resolve_path(path)
            
            # 检查是否存在
            if not full_path.exists():
                return False
            
            # 检查是否是符号链接
            if full_path.is_symlink():
                return False
            
            return True
        except (PathSecurityError, OSError):
            return False
    
    def get_relative_path(self, full_path: Union[str, Path]) -> str:
        """获取相对于 workspace 的路径
        
        Args:
            full_path: 完整路径
            
        Returns:
            相对路径
        """
        full_path = Path(full_path).resolve()
        try:
            return str(full_path.relative_to(self.workspace_dir))
        except ValueError:
            raise PathSecurityError(f"路径不在 workspace 内: {full_path}")
    
    def _resolve_path(self, path: str) -> Path:
        """解析并验证路径
        
        将相对路径转换为绝对路径，并验证其在 workspace 内
        
        Args:
            path: 相对 workspace 的路径
            
        Returns:
            绝对路径
            
        Raises:
            PathSecurityError: 路径超出 workspace
        """
        # 清理路径（去除 .. 等）
        path = path.strip()
        
        # 如果是绝对路径，检查是否在 workspace 内
        if os.path.isabs(path):
            full_path = Path(path).resolve()
        else:
            # 相对路径，基于 workspace
            full_path = (self.workspace_dir / path).resolve()
        
        # 安全检查：确保解析后的路径在 workspace 内
        try:
            full_path.relative_to(self.workspace_dir)
        except ValueError:
            raise PathSecurityError(
                f"路径 '{path}' 超出 workspace 范围"
            )
        
        return full_path
    
    def exists(self, path: str) -> bool:
        """检查路径是否存在
        
        Args:
            path: 相对 workspace 的路径
            
        Returns:
            是否存在
        """
        try:
            full_path = self._resolve_path(path)
            return full_path.exists()
        except PathSecurityError:
            return False
    
    def is_file(self, path: str) -> bool:
        """检查是否是文件
        
        Args:
            path: 相对 workspace 的路径
            
        Returns:
            是否是文件
        """
        try:
            full_path = self._resolve_path(path)
            return full_path.is_file()
        except PathSecurityError:
            return False
    
    def is_dir(self, path: str) -> bool:
        """检查是否是目录
        
        Args:
            path: 相对 workspace 的路径
            
        Returns:
            是否是目录
        """
        try:
            full_path = self._resolve_path(path)
            return full_path.is_dir()
        except PathSecurityError:
            return False

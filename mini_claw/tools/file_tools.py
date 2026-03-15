"""文件工具 - 文件读写操作"""

from pathlib import Path
from typing import Optional, Union

from mini_claw.config.settings import MAX_FILE_SIZE
from mini_claw.tools.workspace_tools import WorkspaceTools, PathSecurityError, WorkspaceError


class FileError(Exception):
    """文件操作错误"""
    pass


class FileTooLargeError(FileError):
    """文件过大错误"""
    pass


class FileTools:
    """文件工具类
    
    提供安全的文件操作功能：
    - 读取文件
    - 写入文件
    - 文件大小检查
    - 编码处理
    """
    
    # 支持的文本编码
    SUPPORTED_ENCODINGS = ['utf-8', 'gbk', 'gb2312', 'utf-16', 'ascii']
    
    def __init__(self, workspace_tools: Optional[WorkspaceTools] = None):
        """初始化文件工具
        
        Args:
            workspace_tools: WorkspaceTools 实例，用于路径验证
        """
        self.workspace = workspace_tools or WorkspaceTools()
    
    def read(
        self, 
        path: str, 
        encoding: Optional[str] = None,
        max_size: Optional[int] = None
    ) -> str:
        """读取文本文件
        
        Args:
            path: 相对 workspace 的文件路径
            encoding: 文件编码，None 则自动检测
            max_size: 最大文件大小（字节），默认使用配置
            
        Returns:
            文件内容
            
        Raises:
            PathSecurityError: 路径超出 workspace
            FileError: 文件不存在或无法读取
            FileTooLargeError: 文件过大
        """
        full_path = self.workspace._resolve_path(path)
        
        # 检查文件是否存在
        if not full_path.exists():
            raise FileError(f"文件不存在: {path}")
        
        if not full_path.is_file():
            raise FileError(f"不是文件: {path}")
        
        # 检查文件大小
        file_size = full_path.stat().st_size
        max_size = max_size or MAX_FILE_SIZE
        
        if file_size > max_size:
            raise FileTooLargeError(
                f"文件过大: {path} ({file_size} bytes > {max_size} bytes)"
            )
        
        # 读取文件
        if encoding:
            # 使用指定编码
            try:
                with open(full_path, 'r', encoding=encoding) as f:
                    return f.read()
            except UnicodeDecodeError as e:
                raise FileError(f"文件编码错误: {e}")
        else:
            # 自动检测编码
            return self._read_with_auto_encoding(full_path)
    
    def _read_with_auto_encoding(self, path: Path) -> str:
        """自动检测编码并读取文件
        
        Args:
            path: 文件路径
            
        Returns:
            文件内容
            
        Raises:
            FileError: 无法解码文件
        """
        for encoding in self.SUPPORTED_ENCODINGS:
            try:
                with open(path, 'r', encoding=encoding) as f:
                    return f.read()
            except UnicodeDecodeError:
                continue
        
        raise FileError(f"无法识别文件编码: {path}")
    
    def write(
        self, 
        path: str, 
        content: str, 
        encoding: str = 'utf-8',
        append: bool = False
    ) -> None:
        """写入文本文件
        
        Args:
            path: 相对 workspace 的文件路径
            content: 要写入的内容
            encoding: 文件编码
            append: 是否追加模式
            
        Raises:
            PathSecurityError: 路径超出 workspace
            FileError: 写入失败
        """
        full_path = self.workspace._resolve_path(path)
        
        # 确保父目录存在
        full_path.parent.mkdir(parents=True, exist_ok=True)
        
        mode = 'a' if append else 'w'
        
        try:
            with open(full_path, mode, encoding=encoding) as f:
                f.write(content)
        except IOError as e:
            raise FileError(f"写入文件失败: {e}")
    
    def exists(self, path: str) -> bool:
        """检查文件是否存在
        
        Args:
            path: 相对 workspace 的文件路径
            
        Returns:
            是否存在
        """
        return self.workspace.is_file(path)
    
    def get_size(self, path: str) -> int:
        """获取文件大小
        
        Args:
            path: 相对 workspace 的文件路径
            
        Returns:
            文件大小（字节）
            
        Raises:
            PathSecurityError: 路径超出 workspace
            FileError: 文件不存在
        """
        full_path = self.workspace._resolve_path(path)
        
        if not full_path.exists():
            raise FileError(f"文件不存在: {path}")
        
        return full_path.stat().st_size
    
    def get_info(self, path: str) -> dict:
        """获取文件信息
        
        Args:
            path: 相对 workspace 的文件路径
            
        Returns:
            文件信息字典，包含：
            - name: 文件名
            - size: 文件大小
            - type: 文件类型
            - exists: 是否存在
            - is_file: 是否是文件
            - is_dir: 是否是目录
        """
        try:
            full_path = self.workspace._resolve_path(path)
            
            if not full_path.exists():
                return {
                    "name": Path(path).name,
                    "exists": False,
                }
            
            stat = full_path.stat()
            
            return {
                "name": full_path.name,
                "size": stat.st_size,
                "type": "file" if full_path.is_file() else "directory",
                "exists": True,
                "is_file": full_path.is_file(),
                "is_dir": full_path.is_dir(),
            }
        except PathSecurityError:
            return {
                "name": Path(path).name,
                "exists": False,
                "error": "路径超出 workspace 范围"
            }
    
    def read_binary(self, path: str, max_size: Optional[int] = None) -> bytes:
        """以二进制模式读取文件
        
        Args:
            path: 相对 workspace 的文件路径
            max_size: 最大文件大小
            
        Returns:
            文件二进制内容
        """
        full_path = self.workspace._resolve_path(path)
        
        if not full_path.exists():
            raise FileError(f"文件不存在: {path}")
        
        if not full_path.is_file():
            raise FileError(f"不是文件: {path}")
        
        # 检查文件大小
        file_size = full_path.stat().st_size
        max_size = max_size or MAX_FILE_SIZE
        
        if file_size > max_size:
            raise FileTooLargeError(
                f"文件过大: {path} ({file_size} bytes > {max_size} bytes)"
            )
        
        with open(full_path, 'rb') as f:
            return f.read()
    
    def write_binary(self, path: str, content: bytes) -> None:
        """以二进制模式写入文件
        
        Args:
            path: 相对 workspace 的文件路径
            content: 二进制内容
        """
        full_path = self.workspace._resolve_path(path)
        
        # 确保父目录存在
        full_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(full_path, 'wb') as f:
            f.write(content)

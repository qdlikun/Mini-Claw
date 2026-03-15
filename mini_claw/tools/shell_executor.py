"""Shell 执行器 - 执行白名单内的 Shell 命令"""

import subprocess
import shlex
import platform
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple

from mini_claw.config.settings import (
    SHELL_EXEC_TIMEOUT,
    ALLOWED_SHELL_COMMANDS,
    FORBIDDEN_SHELL_COMMANDS,
    WORKSPACE_DIR
)


IS_WINDOWS = platform.system() == "Windows"


@dataclass
class ShellResult:
    """Shell 执行结果"""
    
    stdout: str
    stderr: str
    returncode: int
    success: bool
    command: str
    
    def __repr__(self) -> str:
        status = "成功" if self.success else "失败"
        return f"ShellResult({status}, returncode={self.returncode})"


class ShellError(Exception):
    """Shell 执行错误"""
    pass


class CommandNotAllowedError(ShellError):
    """命令不被允许"""
    pass


class ShellExecutor:
    """Shell 命令执行器
    
    执行白名单内的 Shell 命令：
    - 命令白名单检查
    - 超时控制
    - 输出捕获
    - 参数过滤
    """
    
    # 允许的命令
    ALLOWED_COMMANDS = ALLOWED_SHELL_COMMANDS
    
    # 禁止的命令（即使部分匹配也拒绝）
    FORBIDDEN_PATTERNS = FORBIDDEN_SHELL_COMMANDS
    
    def __init__(
        self,
        timeout: int = SHELL_EXEC_TIMEOUT,
        workspace_dir: Optional[Path] = None
    ):
        """初始化执行器
        
        Args:
            timeout: 执行超时时间（秒）
            workspace_dir: 工作目录
        """
        self.timeout = timeout
        self.workspace_dir = workspace_dir or WORKSPACE_DIR
    
    def execute(self, command: str) -> ShellResult:
        """执行 Shell 命令
        
        Args:
            command: 要执行的命令字符串
            
        Returns:
            执行结果
            
        Raises:
            CommandNotAllowedError: 命令不在白名单中
        """
        if not self.is_allowed(command):
            return ShellResult(
                stdout="",
                stderr=f"命令不被允许: {command}",
                returncode=1,
                success=False,
                command=command
            )
        
        try:
            if IS_WINDOWS:
                result = subprocess.run(
                    command,
                    shell=True,
                    capture_output=True,
                    text=True,
                    timeout=self.timeout,
                    cwd=self.workspace_dir
                )
            else:
                cmd_parts = self._parse_command(command)
                result = subprocess.run(
                    cmd_parts,
                    shell=False,
                    capture_output=True,
                    text=True,
                    timeout=self.timeout,
                    cwd=self.workspace_dir
                )
            
            return ShellResult(
                stdout=result.stdout,
                stderr=result.stderr,
                returncode=result.returncode,
                success=result.returncode == 0,
                command=command
            )
            
        except subprocess.TimeoutExpired:
            return ShellResult(
                stdout="",
                stderr=f"执行超时（超过 {self.timeout} 秒）",
                returncode=-1,
                success=False,
                command=command
            )
            
        except Exception as e:
            return ShellResult(
                stdout="",
                stderr=f"执行错误: {e}",
                returncode=-1,
                success=False,
                command=command
            )
    
    def _parse_command(self, command: str) -> List[str]:
        """解析命令字符串为列表（用于非 Windows 系统）
        
        Args:
            command: 命令字符串
            
        Returns:
            命令参数列表
        """
        import shlex
        try:
            return shlex.split(command)
        except ValueError:
            return command.split()
    
    def is_allowed(self, command: str) -> bool:
        """检查命令是否允许执行
        
        Args:
            command: 命令字符串
            
        Returns:
            是否允许
        """
        command = command.strip()
        
        if not command:
            return False
        
        # 提取命令名（第一个单词）
        cmd_parts = command.split()
        if not cmd_parts:
            return False
        
        cmd_name = cmd_parts[0].lower()
        
        # 检查是否在禁止列表中
        for forbidden in self.FORBIDDEN_PATTERNS:
            if forbidden.lower() in command.lower():
                return False
        
        # 检查是否在允许列表中
        return cmd_name in [allowed.lower() for allowed in self.ALLOWED_COMMANDS]
    
    def get_allowed_commands(self) -> List[str]:
        """获取允许的命令列表
        
        Returns:
            命令列表
        """
        return self.ALLOWED_COMMANDS.copy()
    
    def validate_command(self, command: str) -> tuple[bool, Optional[str]]:
        """验证命令
        
        Args:
            command: 命令字符串
            
        Returns:
            (是否有效, 错误信息)
        """
        if not command or not command.strip():
            return False, "命令不能为空"
        
        if not self.is_allowed(command):
            allowed = ", ".join(self.ALLOWED_COMMANDS)
            return False, f"命令不被允许。允许的命令: {allowed}"
        
        return True, None

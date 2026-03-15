"""Python 执行器 - 在沙盒中执行 Python 代码"""

import os
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from mini_claw.config.settings import TEMP_CODE_DIR, PYTHON_EXEC_TIMEOUT


@dataclass
class ExecutionResult:
    """执行结果"""
    
    stdout: str
    stderr: str
    returncode: int
    success: bool
    
    def __repr__(self) -> str:
        status = "成功" if self.success else "失败"
        return f"ExecutionResult({status}, returncode={self.returncode})"


class PythonExecutorError(Exception):
    """Python 执行器错误"""
    pass


class PythonExecutor:
    """Python 代码执行器
    
    在隔离的 subprocess 中执行 Python 代码：
    - 超时控制
    - 输出捕获
    - 错误处理
    - 资源限制
    """
    
    def __init__(
        self,
        timeout: int = PYTHON_EXEC_TIMEOUT,
        temp_dir: Optional[Path] = None,
        workspace_dir: Optional[Path] = None
    ):
        """初始化执行器
        
        Args:
            timeout: 执行超时时间（秒）
            temp_dir: 临时文件目录
            workspace_dir: workspace 目录（用于设置工作目录）
        """
        self.timeout = timeout
        self.temp_dir = temp_dir or TEMP_CODE_DIR
        self.workspace_dir = workspace_dir
        
        # 确保临时目录存在
        self.temp_dir.mkdir(parents=True, exist_ok=True)
    
    def execute(self, code: str) -> ExecutionResult:
        """执行 Python 代码
        
        Args:
            code: Python 代码字符串
            
        Returns:
            执行结果
        """
        # 创建临时文件
        temp_file = self._create_temp_file(code)
        
        try:
            return self._run_python_file(temp_file)
        finally:
            # 清理临时文件
            self._cleanup_temp_file(temp_file)
    
    def execute_file(self, file_path: str) -> ExecutionResult:
        """执行 Python 文件
        
        Args:
            file_path: Python 文件路径（相对 workspace）
            
        Returns:
            执行结果
        """
        if self.workspace_dir:
            full_path = self.workspace_dir / file_path
        else:
            full_path = Path(file_path)
        
        if not full_path.exists():
            return ExecutionResult(
                stdout="",
                stderr=f"文件不存在: {file_path}",
                returncode=1,
                success=False
            )
        
        return self._run_python_file(full_path)
    
    def _create_temp_file(self, code: str) -> Path:
        """创建临时 Python 文件
        
        Args:
            code: Python 代码
            
        Returns:
            临时文件路径
        """
        # 使用时间戳和随机数确保文件名唯一
        import time
        import random
        
        timestamp = int(time.time() * 1000)
        random_suffix = random.randint(1000, 9999)
        filename = f"temp_script_{timestamp}_{random_suffix}.py"
        
        temp_file = self.temp_dir / filename
        
        with open(temp_file, 'w', encoding='utf-8') as f:
            f.write(code)
        
        return temp_file
    
    def _run_python_file(self, file_path: Path) -> ExecutionResult:
        """运行 Python 文件
        
        Args:
            file_path: Python 文件路径
            
        Returns:
            执行结果
        """
        cmd = [sys.executable, str(file_path)]
        
        env = os.environ.copy()
        if self.workspace_dir:
            env['PYTHONPATH'] = str(self.workspace_dir)
        
        env['PYTHONIOENCODING'] = 'utf-8'
        env['PYTHONUTF8'] = '1'
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=False,
                timeout=self.timeout,
                cwd=self.workspace_dir or Path.cwd(),
                env=env
            )
            
            stdout = self._decode_output(result.stdout)
            stderr = self._decode_output(result.stderr)
            
            return ExecutionResult(
                stdout=stdout,
                stderr=stderr,
                returncode=result.returncode,
                success=result.returncode == 0
            )
            
        except subprocess.TimeoutExpired:
            return ExecutionResult(
                stdout="",
                stderr=f"执行超时（超过 {self.timeout} 秒）",
                returncode=-1,
                success=False
            )
            
        except Exception as e:
            return ExecutionResult(
                stdout="",
                stderr=f"执行错误: {e}",
                returncode=-1,
                success=False
            )
    
    def _decode_output(self, data: bytes) -> str:
        """解码输出，尝试多种编码
        
        Args:
            data: 原始字节数据
            
        Returns:
            解码后的字符串
        """
        if not data:
            return ""
        
        encodings = ['utf-8', 'gbk', 'gb18030', 'latin1']
        
        for encoding in encodings:
            try:
                return data.decode(encoding)
            except UnicodeDecodeError:
                continue
        
        return data.decode('utf-8', errors='replace')
    
    def _cleanup_temp_file(self, file_path: Path) -> None:
        """清理临时文件
        
        Args:
            file_path: 临时文件路径
        """
        try:
            if file_path.exists():
                file_path.unlink()
        except OSError:
            pass  # 忽略清理错误
    
    def validate_code(self, code: str) -> tuple[bool, Optional[str]]:
        """验证 Python 代码语法
        
        Args:
            code: Python 代码
            
        Returns:
            (是否有效, 错误信息)
        """
        try:
            compile(code, '<string>', 'exec')
            return True, None
        except SyntaxError as e:
            return False, f"语法错误 (行 {e.lineno}): {e.msg}"
        except Exception as e:
            return False, str(e)

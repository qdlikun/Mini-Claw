"""语义化工具封装

将底层 shell 命令封装成语义化工具，降低 LLM 理解难度。

核心改进：
- SHELL_EXEC → FIND_FILES（查找文件）
- SHELL_EXEC → LIST_DIR（列出目录）
- FILE_READ → READ_FILE（读取文件）
- PYTHON_EXEC → RUN_PYTHON（执行代码）
"""

import platform
from typing import Optional
from dataclasses import dataclass, field

from mini_claw.tools.file_tools import FileTools
from mini_claw.tools.workspace_tools import WorkspaceTools
from mini_claw.tools.python_executor import PythonExecutor
from mini_claw.tools.shell_executor import ShellExecutor


IS_WINDOWS = platform.system() == "Windows"


@dataclass
class SemanticToolResult:
    """语义化工具结果"""
    success: bool
    output: str
    error: Optional[str] = None
    metadata: dict = field(default_factory=dict)


class SemanticTools:
    """语义化工具集
    
    提供友好的工具接口，隐藏底层实现细节。
    
    使用方法：
        tools = SemanticTools()
        result = tools.find_files("csv")
        print(result.output)
    """
    
    def __init__(self, workspace_dir: str = None):
        self.workspace = WorkspaceTools(workspace_dir)
        self.files = FileTools(self.workspace)
        self.python = PythonExecutor(workspace_dir=workspace_dir or ".")
        self.shell = ShellExecutor()
    
    def find_files(self, pattern: str) -> SemanticToolResult:
        """查找文件
        
        Args:
            pattern: 文件模式，如 "csv", "txt", "*.json"
            
        Returns:
            SemanticToolResult 包含找到的文件列表
        """
        if pattern.startswith("*."):
            pattern = pattern[2:]
        
        if IS_WINDOWS:
            cmd = f"dir /s /b *.{pattern}"
        else:
            cmd = f"find . -name '*.{pattern}'"
        
        result = self.shell.execute(cmd)
        
        if result.success and result.stdout:
            files = [f for f in result.stdout.strip().split('\n') if f]
            output = f"找到 {len(files)} 个文件:\n" + "\n".join(files[:20])
            if len(files) > 20:
                output += f"\n... 还有 {len(files) - 20} 个文件"
            return SemanticToolResult(
                success=True,
                output=output,
                metadata={"count": len(files), "files": files}
            )
        elif result.success:
            return SemanticToolResult(
                success=True,
                output=f"未找到 .{pattern} 文件",
                metadata={"count": 0, "files": []}
            )
        else:
            return SemanticToolResult(
                success=False,
                output="",
                error=result.stderr or "执行失败"
            )
    
    def list_dir(self, path: str = "") -> SemanticToolResult:
        """列出目录内容
        
        Args:
            path: 目录路径（相对于 workspace）
            
        Returns:
            SemanticToolResult 包含目录结构
        """
        try:
            tree = self.workspace.tree(path)
            
            lines = []
            for item in tree:
                prefix = "📁 " if item.get("type") == "directory" else "📄 "
                lines.append(f"{prefix}{item.get('name')}")
            
            return SemanticToolResult(
                success=True,
                output="\n".join(lines) if lines else "目录为空",
                metadata={"path": path, "tree": tree}
            )
        except Exception as e:
            return SemanticToolResult(
                success=False,
                output="",
                error=str(e)
            )
    
    def read_file(self, path: str) -> SemanticToolResult:
        """读取文件
        
        Args:
            path: 文件路径（相对于 workspace）
            
        Returns:
            SemanticToolResult 包含文件内容
        """
        try:
            content = self.files.read(path)
            return SemanticToolResult(
                success=True,
                output=content,
                metadata={"path": path, "size": len(content)}
            )
        except FileNotFoundError:
            return SemanticToolResult(
                success=False,
                output="",
                error=f"文件不存在: {path}"
            )
        except Exception as e:
            return SemanticToolResult(
                success=False,
                output="",
                error=str(e)
            )
    
    def write_file(self, path: str, content: str) -> SemanticToolResult:
        """写入文件
        
        Args:
            path: 文件路径（相对于 workspace）
            content: 文件内容
            
        Returns:
            SemanticToolResult
        """
        try:
            self.files.write(path, content)
            return SemanticToolResult(
                success=True,
                output=f"文件已写入: {path}",
                metadata={"path": path, "size": len(content)}
            )
        except Exception as e:
            return SemanticToolResult(
                success=False,
                output="",
                error=str(e)
            )
    
    def run_python(self, code: str) -> SemanticToolResult:
        """执行 Python 代码
        
        Args:
            code: Python 代码字符串
            
        Returns:
            SemanticToolResult 包含执行结果
        """
        result = self.python.execute(code)
        
        output_parts = []
        if result.stdout:
            output_parts.append(f"输出:\n{result.stdout}")
        if result.stderr:
            output_parts.append(f"错误:\n{result.stderr}")
        
        return SemanticToolResult(
            success=result.returncode == 0,
            output="\n".join(output_parts) or "执行完成（无输出）",
            metadata={"returncode": result.returncode}
        )
    
    def ask_user(self, question: str) -> SemanticToolResult:
        """询问用户
        
        Args:
            question: 问题内容
            
        Returns:
            SemanticToolResult 包含用户回答
        """
        print(f"\n❓ {question}")
        answer = input("👤 你的回答: ")
        
        return SemanticToolResult(
            success=True,
            output=f"用户回答: {answer}",
            metadata={"question": question, "answer": answer}
        )
    
    def done(self, result: str = "任务完成") -> SemanticToolResult:
        """任务完成
        
        Args:
            result: 结果描述
            
        Returns:
            SemanticToolResult
        """
        return SemanticToolResult(
            success=True,
            output=f"✅ {result}",
            metadata={"done": True}
        )

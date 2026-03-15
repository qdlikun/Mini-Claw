"""Python Executor 单元测试"""

import pytest
from pathlib import Path

from mini_claw.tools.python_executor import PythonExecutor, ExecutionResult


class TestPythonExecutor:
    """PythonExecutor 测试类"""
    
    @pytest.fixture
    def executor(self, tmp_path):
        """创建执行器实例"""
        return PythonExecutor(temp_dir=tmp_path, timeout=5)
    
    def test_execute_simple_print(self, executor):
        """测试执行简单打印"""
        result = executor.execute('print("hello world")')
        
        assert result.success is True
        assert result.returncode == 0
        assert "hello world" in result.stdout
    
    def test_execute_with_variables(self, executor):
        """测试执行带变量的代码"""
        code = '''
x = 10
y = 20
print(f"sum = {x + y}")
'''
        result = executor.execute(code)
        
        assert result.success is True
        assert "sum = 30" in result.stdout
    
    def test_execute_with_error(self, executor):
        """测试执行有错误的代码"""
        result = executor.execute('print(1/0)')
        
        assert result.success is False
        assert result.returncode != 0
        assert "ZeroDivisionError" in result.stderr
    
    def test_execute_syntax_error(self, executor):
        """测试执行语法错误的代码"""
        result = executor.execute('if True print("missing colon")')
        
        assert result.success is False
        assert "SyntaxError" in result.stderr
    
    def test_execute_timeout(self, executor):
        """测试执行超时"""
        code = '''
import time
time.sleep(10)
'''
        result = executor.execute(code)
        
        assert result.success is False
        assert "超时" in result.stderr
    
    def test_execute_file(self, executor, tmp_path):
        """测试执行文件"""
        script = tmp_path / "test_script.py"
        script.write_text('print("from file")')
        
        result = executor.execute_file(str(script))
        
        assert result.success is True
        assert "from file" in result.stdout
    
    def test_execute_nonexistent_file(self, executor):
        """测试执行不存在的文件"""
        result = executor.execute_file("nonexistent.py")
        
        assert result.success is False
        assert "文件不存在" in result.stderr
    
    def test_validate_code_valid(self, executor):
        """测试验证有效代码"""
        is_valid, error = executor.validate_code('print("hello")')
        
        assert is_valid is True
        assert error is None
    
    def test_validate_code_invalid(self, executor):
        """测试验证无效代码"""
        is_valid, error = executor.validate_code('if True print("error")')
        
        assert is_valid is False
        assert error is not None
        assert "语法错误" in error
    
    def test_execution_result_repr(self, executor):
        """测试 ExecutionResult 的字符串表示"""
        result = ExecutionResult(
            stdout="output",
            stderr="",
            returncode=0,
            success=True
        )
        
        repr_str = repr(result)
        assert "成功" in repr_str
        assert "returncode=0" in repr_str


class TestExecutionResult:
    """ExecutionResult 测试类"""
    
    def test_success_result(self):
        """测试成功结果"""
        result = ExecutionResult(
            stdout="hello",
            stderr="",
            returncode=0,
            success=True
        )
        
        assert result.stdout == "hello"
        assert result.stderr == ""
        assert result.returncode == 0
        assert result.success is True
    
    def test_failure_result(self):
        """测试失败结果"""
        result = ExecutionResult(
            stdout="",
            stderr="error message",
            returncode=1,
            success=False
        )
        
        assert result.stdout == ""
        assert result.stderr == "error message"
        assert result.returncode == 1
        assert result.success is False

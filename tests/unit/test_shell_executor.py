"""Shell Executor 单元测试"""

import pytest
from pathlib import Path

from mini_claw.tools.shell_executor import ShellExecutor, ShellResult, ShellError


class TestShellExecutor:
    """ShellExecutor 测试类"""
    
    @pytest.fixture
    def executor(self, tmp_path):
        """创建执行器实例"""
        return ShellExecutor(workspace_dir=tmp_path, timeout=5)
    
    def test_execute_allowed_command(self, executor):
        """测试执行允许的命令"""
        result = executor.execute('python --version')
        
        assert result.success is True
        assert result.returncode == 0
        assert "Python" in result.stdout
    
    def test_execute_forbidden_command(self, executor):
        """测试执行禁止的命令"""
        result = executor.execute('rm -rf /')
        
        assert result.success is False
        assert "不被允许" in result.stderr
    
    def test_execute_not_allowed_command(self, executor):
        """测试执行不在白名单的命令"""
        result = executor.execute('curl http://example.com')
        
        assert result.success is False
        assert "不被允许" in result.stderr
    
    def test_is_allowed_allowed(self, executor):
        """测试允许的命令检查"""
        assert executor.is_allowed('python script.py') is True
        assert executor.is_allowed('ls -la') is True
        assert executor.is_allowed('cat file.txt') is True
        assert executor.is_allowed('grep pattern file') is True
    
    def test_is_allowed_forbidden(self, executor):
        """测试禁止的命令检查"""
        assert executor.is_allowed('rm file.txt') is False
        assert executor.is_allowed('sudo ls') is False
        assert executor.is_allowed('shutdown now') is False
        assert executor.is_allowed('chmod 777 file') is False
    
    def test_is_allowed_not_in_list(self, executor):
        """测试不在白名单的命令"""
        assert executor.is_allowed('wget http://example.com') is False
        assert executor.is_allowed('curl http://example.com') is False
        assert executor.is_allowed('ssh user@host') is False
    
    def test_is_allowed_empty(self, executor):
        """测试空命令"""
        assert executor.is_allowed('') is False
        assert executor.is_allowed('   ') is False
    
    def test_validate_command_allowed(self, executor):
        """测试验证允许的命令"""
        is_valid, error = executor.validate_command('python script.py')
        
        assert is_valid is True
        assert error is None
    
    def test_validate_command_forbidden(self, executor):
        """测试验证禁止的命令"""
        is_valid, error = executor.validate_command('rm file.txt')
        
        assert is_valid is False
        assert error is not None
        assert "不被允许" in error
    
    def test_validate_command_empty(self, executor):
        """测试验证空命令"""
        is_valid, error = executor.validate_command('')
        
        assert is_valid is False
        assert "不能为空" in error
    
    def test_get_allowed_commands(self, executor):
        """测试获取允许的命令列表"""
        commands = executor.get_allowed_commands()
        
        assert 'python' in commands
        assert 'pip' in commands
        assert 'ls' in commands
        assert 'cat' in commands
        assert 'grep' in commands
    
    def test_shell_result_repr(self, executor):
        """测试 ShellResult 的字符串表示"""
        result = ShellResult(
            stdout="output",
            stderr="",
            returncode=0,
            success=True,
            command="test"
        )
        
        repr_str = repr(result)
        assert "成功" in repr_str
        assert "returncode=0" in repr_str


class TestShellResult:
    """ShellResult 测试类"""
    
    def test_success_result(self):
        """测试成功结果"""
        result = ShellResult(
            stdout="hello",
            stderr="",
            returncode=0,
            success=True,
            command="echo hello"
        )
        
        assert result.stdout == "hello"
        assert result.stderr == ""
        assert result.returncode == 0
        assert result.success is True
        assert result.command == "echo hello"
    
    def test_failure_result(self):
        """测试失败结果"""
        result = ShellResult(
            stdout="",
            stderr="error",
            returncode=1,
            success=False,
            command="false"
        )
        
        assert result.stdout == ""
        assert result.stderr == "error"
        assert result.returncode == 1
        assert result.success is False

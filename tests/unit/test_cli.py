"""CLI 单元测试"""

import pytest
from unittest.mock import patch, MagicMock
import sys

from mini_claw.cli import CLI, main


class TestCLI:
    """CLI 测试类"""

    @pytest.fixture
    def cli(self):
        """创建测试 CLI"""
        with patch("mini_claw.cli.ensure_directories"):
            return CLI()

    def test_version(self, cli, capsys):
        """测试版本显示"""
        with pytest.raises(SystemExit) as exc_info:
            cli.run(["--version"])

        assert exc_info.value.code == 0
        captured = capsys.readouterr()
        assert "0.1.0" in captured.out

    def test_help(self, cli, capsys):
        """测试帮助显示"""
        with pytest.raises(SystemExit) as exc_info:
            cli.run(["--help"])

        assert exc_info.value.code == 0
        captured = capsys.readouterr()
        assert "Mini-Claw" in captured.out

    def test_no_command(self, cli, capsys):
        """测试无命令时显示帮助"""
        result = cli.run([])
        assert result == 0
        captured = capsys.readouterr()
        assert "Mini-Claw" in captured.out

    def test_task_command(self, cli, capsys):
        """测试 task 命令"""
        # Mock AgentLoop
        mock_result = MagicMock()
        mock_result.success = True
        mock_result.result = "任务完成"
        mock_result.total_steps = 1
        
        with patch("mini_claw.agent.agent_loop.AgentLoop") as mock_agent_class:
            mock_agent = MagicMock()
            mock_agent.run.return_value = mock_result
            mock_agent_class.return_value = mock_agent
            
            result = cli.run(["task", "测试任务"])

        assert result == 0
        captured = capsys.readouterr()
        # 默认简洁模式，只显示结果
        assert "任务完成" in captured.out

    def test_task_with_verbose(self, cli, capsys):
        """测试 task 命令带 verbose"""
        mock_result = MagicMock()
        mock_result.success = True
        mock_result.result = "完成"
        mock_result.total_steps = 1
        
        with patch("mini_claw.agent.agent_loop.AgentLoop") as mock_agent_class:
            mock_agent = MagicMock()
            mock_agent.run.return_value = mock_result
            mock_agent_class.return_value = mock_agent
            
            result = cli.run(["task", "测试任务", "--verbose"])

        assert result == 0
        captured = capsys.readouterr()
        # 详细模式显示更多信息
        assert "启动任务" in captured.out
        assert "测试任务" in captured.out

    def test_task_with_max_steps(self, cli, capsys):
        """测试 task 命令带 max-steps"""
        mock_result = MagicMock()
        mock_result.success = True
        mock_result.result = "完成"
        mock_result.total_steps = 1
        
        with patch("mini_claw.agent.agent_loop.AgentLoop") as mock_agent_class:
            mock_agent = MagicMock()
            mock_agent.run.return_value = mock_result
            mock_agent_class.return_value = mock_agent
            
            result = cli.run(["task", "测试任务", "--max-steps", "10", "--verbose"])

        assert result == 0
        captured = capsys.readouterr()
        # 详细模式才显示最大步数
        assert "最大步数: 10" in captured.out

    def test_chat_command(self, cli, capsys):
        """测试 chat 命令"""
        mock_result = MagicMock()
        mock_result.success = True
        mock_result.result = "完成"
        
        with patch("mini_claw.agent.agent_loop.AgentLoop") as mock_agent_class:
            mock_agent = MagicMock()
            mock_agent.run.return_value = mock_result
            mock_agent_class.return_value = mock_agent
            
            with patch("builtins.input", side_effect=["exit"]):
                result = cli.run(["chat"])

        assert result == 0
        captured = capsys.readouterr()
        assert "交互模式" in captured.out
        assert "再见" in captured.out

    def test_chat_quit_variants(self, cli):
        """测试 chat 命令退出变体"""
        mock_result = MagicMock()
        mock_result.success = True
        mock_result.result = "完成"
        
        with patch("mini_claw.agent.agent_loop.AgentLoop") as mock_agent_class:
            mock_agent = MagicMock()
            mock_agent.run.return_value = mock_result
            mock_agent_class.return_value = mock_agent
            
            for quit_cmd in ["exit", "quit", "q", "EXIT", "Quit"]:
                with patch("builtins.input", side_effect=[quit_cmd]):
                    result = cli.run(["chat"])
                    assert result == 0

    def test_chat_empty_input(self, cli, capsys):
        """测试 chat 命令空输入"""
        mock_result = MagicMock()
        mock_result.success = True
        mock_result.result = "完成"
        
        with patch("mini_claw.agent.agent_loop.AgentLoop") as mock_agent_class:
            mock_agent = MagicMock()
            mock_agent.run.return_value = mock_result
            mock_agent_class.return_value = mock_agent
            
            with patch("builtins.input", side_effect=["", "", "exit"]):
                result = cli.run(["chat"])

        assert result == 0

    def test_keyboard_interrupt_task(self, cli):
        """测试 task 命令键盘中断"""
        with patch.object(cli, "_run_task", side_effect=KeyboardInterrupt()):
            result = cli.run(["task", "测试"])
            assert result == 130

    def test_keyboard_interrupt_chat(self, cli):
        """测试 chat 命令键盘中断"""
        mock_result = MagicMock()
        mock_result.success = True
        mock_result.result = "完成"
        
        with patch("mini_claw.agent.agent_loop.AgentLoop") as mock_agent_class:
            mock_agent = MagicMock()
            mock_agent.run.return_value = mock_result
            mock_agent_class.return_value = mock_agent
            
            with patch("builtins.input", side_effect=KeyboardInterrupt()):
                result = cli.run(["chat"])
                assert result == 130

    def test_eof_error_chat(self, cli):
        """测试 chat 命令 EOF 错误"""
        mock_result = MagicMock()
        mock_result.success = True
        mock_result.result = "完成"
        
        with patch("mini_claw.agent.agent_loop.AgentLoop") as mock_agent_class:
            mock_agent = MagicMock()
            mock_agent.run.return_value = mock_result
            mock_agent_class.return_value = mock_agent
            
            with patch("builtins.input", side_effect=EOFError()):
                result = cli.run(["chat"])
                assert result == 0

    def test_general_exception(self, cli):
        """测试一般异常处理"""
        with patch.object(cli, "_run_task", side_effect=Exception("Test error")):
            result = cli.run(["task", "测试"])
            assert result == 1

    def test_show_version(self, cli, capsys):
        """测试 show_version 方法"""
        cli.show_version()
        captured = capsys.readouterr()
        assert "0.1.0" in captured.out

    def test_show_help(self, cli, capsys):
        """测试 show_help 方法"""
        cli.show_help()
        captured = capsys.readouterr()
        assert "Mini-Claw" in captured.out


class TestMain:
    """main 函数测试类"""

    def test_main(self):
        """测试 main 函数"""
        with patch.object(sys, "exit") as mock_exit:
            with patch("mini_claw.cli.CLI.run", return_value=0):
                main()
                mock_exit.assert_called_once_with(0)

"""CLI 单元测试"""

import pytest
import os
from unittest.mock import patch, MagicMock
import sys

from mini_claw.cli_v3 import MiniClawV3, main, cmd_task, cmd_chat


class TestMiniClawV3:
    """MiniClawV3 测试类"""

    @pytest.fixture
    def cli(self):
        """创建测试 CLI"""
        with patch("mini_claw.cli_v3.HybridRouter"):
            with patch("mini_claw.cli_v3.ChatExecutor"):
                with patch("mini_claw.cli_v3.ScriptExecutor"):
                    with patch("mini_claw.cli_v3.DataExploreExecutor"):
                        with patch("mini_claw.cli_v3.AgentLoop"):
                            with patch("mini_claw.cli_v3.SkillExecutor"):
                                with patch("mini_claw.cli_v3.SkillGenerator"):
                                    with patch("mini_claw.cli_v3.WorkingMemoryManager"):
                                        cli = MiniClawV3()
                                        cli.session = MagicMock()
                                        return cli

    def test_init(self, cli):
        """测试初始化"""
        assert cli.router is not None
        assert cli.chat_executor is not None

    def test_process_calls_router(self, cli):
        """测试 process 方法调用 router"""
        mock_decision = MagicMock()
        mock_decision.task_type = "chat"
        mock_decision.confidence = 0.9
        mock_decision.reasoning = "test"
        mock_decision.needs_question.return_value = False
        mock_decision.file_name = None
        mock_decision.skill_name = None
        mock_decision.skill_params = None
        
        cli.router.route.return_value = mock_decision
        cli.chat_executor.execute.return_value = MagicMock(output="回复")
        
        result = cli.process("你好")
        
        cli.router.route.assert_called_once_with("你好")
        assert result == "回复"


class TestCommands:
    """命令测试类"""

    def test_cmd_task_success(self):
        """测试 task 命令成功"""
        args = MagicMock()
        args.task = "测试任务"
        
        with patch("mini_claw.cli_v3.MiniClawV3") as MockCLI:
            mock_instance = MockCLI.return_value
            mock_instance.process.return_value = "结果"
            
            result = cmd_task(args)
            assert result == 0

    def test_cmd_task_no_task(self):
        """测试 task 命令无任务"""
        args = MagicMock()
        args.task = None
        
        with patch("mini_claw.cli_v3.MiniClawV3"):
            result = cmd_task(args)
            assert result == 1

    def test_cmd_task_keyboard_interrupt(self):
        """测试 task 命令键盘中断"""
        args = MagicMock()
        args.task = "测试"
        
        with patch("mini_claw.cli_v3.MiniClawV3") as MockCLI:
            MockCLI.return_value.process.side_effect = KeyboardInterrupt()
            result = cmd_task(args)
            assert result == 130


class TestMain:
    """main 函数测试类"""

    def test_main_function_exists(self):
        """测试 main 函数存在"""
        assert callable(main)

    def test_main_no_command(self):
        """测试无命令时默认进入 chat"""
        with patch("sys.argv", ["cli_v3.py"]):
            with patch("mini_claw.cli_v3.cmd_chat", return_value=0) as mock_chat:
                with patch("argparse.ArgumentParser.parse_args") as mock_parse:
                    mock_args = MagicMock()
                    mock_args.command = None
                    mock_parse.return_value = mock_args
                    
                    result = main()
                    assert result == 0


class TestCLIVersion:
    """版本测试"""

    def test_version_constant(self):
        """测试版本常量"""
        from mini_claw.config.settings import VERSION
        assert VERSION is not None
        assert isinstance(VERSION, str)

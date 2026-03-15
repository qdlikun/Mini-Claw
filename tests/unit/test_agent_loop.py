"""Agent Loop 单元测试"""

import pytest
from unittest.mock import Mock, patch, MagicMock

from mini_claw.agent.agent_loop import AgentLoop, TaskResult
from mini_claw.agent.protocol_parser import ParsedStep


class TestAgentLoop:
    """AgentLoop 测试类"""
    
    @pytest.fixture
    def agent(self):
        """创建 Agent 实例（mock LLM）"""
        with patch('mini_claw.agent.agent_loop.DeepSeekClient'):
            agent = AgentLoop(max_steps=5, api_key="test-key")
            return agent
    
    def test_init(self, agent):
        """测试初始化"""
        assert agent.max_steps == 5
        assert agent.current_step == 0
        assert agent.llm is not None
        assert agent.parser is not None
        assert agent.prompt_builder is not None
        assert agent.memory is not None
    
    def test_run_successful_task(self, agent):
        """测试成功执行任务"""
        # Mock LLM 响应 - 直接返回 DONE
        mock_response = """
THOUGHT:
任务完成

ACTION:
DONE

ARGS:
{"result": "任务成功完成"}

EXPECT:
无
"""
        agent.llm.generate.return_value = mock_response
        
        result = agent.run("测试任务")
        
        assert result.success is True
        assert result.result == "任务成功完成"
        assert result.total_steps == 1
    
    def test_run_max_steps_reached(self, agent):
        """测试达到最大步数"""
        # Mock LLM 响应 - 永远不返回 DONE
        mock_response = """
THOUGHT:
继续执行

ACTION:
REFLECT

ARGS:
{}

EXPECT:
无
"""
        agent.llm.generate.return_value = mock_response
        
        result = agent.run("测试任务")
        
        assert result.success is False
        assert "最大步数" in result.error
        assert result.total_steps == 5
    
    def test_run_llm_error(self, agent):
        """测试 LLM 调用错误"""
        agent.llm.generate.side_effect = Exception("API 错误")
        
        result = agent.run("测试任务")
        
        assert result.success is False
        assert "API 错误" in result.error
    
    def test_execute_action_workspace_tree(self, agent):
        """测试执行 workspace_tree 动作"""
        with patch.object(agent.workspace_tools, 'tree', return_value=[{"name": "test"}]):
            step = ParsedStep(
                thought="",
                action="WORKSPACE_TREE",
                args={"path": ""},
                expect="",
                raw_response="",
            )
            
            result = agent._execute_action(step)
            
            assert "test" in result
    
    def test_execute_action_file_read(self, agent):
        """测试执行 file_read 动作"""
        with patch.object(agent.file_tools, 'read', return_value="文件内容"):
            step = ParsedStep(
                thought="",
                action="FILE_READ",
                args={"path": "test.txt"},
                expect="",
                raw_response="",
            )
            
            result = agent._execute_action(step)
            
            assert result == "文件内容"
    
    def test_execute_action_file_write(self, agent):
        """测试执行 file_write 动作"""
        with patch.object(agent.file_tools, 'write') as mock_write:
            step = ParsedStep(
                thought="",
                action="FILE_WRITE",
                args={"path": "test.txt", "content": "内容"},
                expect="",
                raw_response="",
            )
            
            result = agent._execute_action(step)
            
            mock_write.assert_called_once()
            assert "已写入" in result
    
    def test_execute_action_python_exec(self, agent):
        """测试执行 python_exec 动作"""
        mock_result = Mock()
        mock_result.stdout = "输出"
        mock_result.stderr = ""
        
        with patch.object(agent.python_executor, 'execute', return_value=mock_result):
            step = ParsedStep(
                thought="",
                action="PYTHON_EXEC",
                args={"code": "print('hello')"},
                expect="",
                raw_response="",
            )
            
            result = agent._execute_action(step)
            
            assert "输出" in result
    
    def test_execute_action_shell_exec(self, agent):
        """测试执行 shell_exec 动作"""
        mock_result = Mock()
        mock_result.stdout = "输出"
        mock_result.stderr = ""
        
        with patch.object(agent.shell_executor, 'execute', return_value=mock_result):
            step = ParsedStep(
                thought="",
                action="SHELL_EXEC",
                args={"command": "ls"},
                expect="",
                raw_response="",
            )
            
            result = agent._execute_action(step)
            
            assert "输出" in result
    
    def test_execute_action_ask_user(self, agent):
        """测试执行 ask_user 动作"""
        with patch('builtins.input', return_value="用户回答"):
            step = ParsedStep(
                thought="",
                action="ASK_USER",
                args={"question": "问题？"},
                expect="",
                raw_response="",
            )
            
            result = agent._execute_action(step)
            
            assert "用户回答" in result
    
    def test_execute_action_reflect(self, agent):
        """测试执行 reflect 动作"""
        step = ParsedStep(
            thought="",
            action="REFLECT",
            args={},
            expect="",
            raw_response="",
        )
        
        result = agent._execute_action(step)
        
        assert "执行反思" in result
    
    def test_execute_action_done(self, agent):
        """测试执行 DONE 动作"""
        step = ParsedStep(
            thought="",
            action="DONE",
            args={"result": "完成"},
            expect="",
            raw_response="",
        )
        
        result = agent._execute_action(step)
        
        assert "任务完成" in result
        assert "完成" in result
    
    def test_execute_action_unknown(self, agent):
        """测试执行未知动作"""
        step = ParsedStep(
            thought="",
            action="UNKNOWN_ACTION",
            args={},
            expect="",
            raw_response="",
        )
        
        result = agent._execute_action(step)
        
        assert "未知动作" in result
    
    def test_execute_action_error(self, agent):
        """测试执行动作出错"""
        with patch.object(agent.file_tools, 'read', side_effect=Exception("文件错误")):
            step = ParsedStep(
                thought="",
                action="FILE_READ",
                args={"path": "test.txt"},
                expect="",
                raw_response="",
            )
            
            result = agent._execute_action(step)
            
            assert "错误" in result or "执行失败" in result


class TestTaskResult:
    """TaskResult 测试类"""
    
    def test_success_result(self):
        """测试成功结果"""
        result = TaskResult(
            success=True,
            result="完成",
            total_steps=3,
        )
        
        assert result.success is True
        assert result.result == "完成"
        assert result.total_steps == 3
        assert result.error is None
    
    def test_failure_result(self):
        """测试失败结果"""
        result = TaskResult(
            success=False,
            result="",
            total_steps=5,
            error="出错了",
        )
        
        assert result.success is False
        assert result.result == ""
        assert result.total_steps == 5
        assert result.error == "出错了"

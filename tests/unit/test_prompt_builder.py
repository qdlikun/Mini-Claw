"""Prompt Builder 单元测试"""

import pytest

from mini_claw.agent.prompt_builder import PromptBuilder
from mini_claw.memory.memory_manager import MemoryManager


class TestPromptBuilder:
    """PromptBuilder 测试类"""
    
    @pytest.fixture
    def builder(self):
        """创建 PromptBuilder 实例"""
        return PromptBuilder(max_steps=50)
    
    def test_build_system_prompt(self, builder):
        """测试构建系统 Prompt"""
        prompt = builder.build_system_prompt()
        
        assert "Mini-Claw" in prompt
        assert "BATCH_EXEC" in prompt
        assert "零幻觉原则" in prompt or "禁止猜测" in prompt
        assert "WORKSPACE_TREE" in prompt
        assert "FILE_READ" in prompt
        assert "FILE_WRITE" in prompt
        assert "PYTHON_EXEC" in prompt
    
    def test_build_task_prompt_simple(self, builder):
        """测试构建简单任务 Prompt"""
        prompt = builder.build_task_prompt("测试任务")
        
        assert "任务目标" in prompt
        assert "测试任务" in prompt
        assert "当前步骤" in prompt
    
    def test_build_task_prompt_with_memory(self, builder):
        """测试构建带记忆的任务 Prompt"""
        memory = MemoryManager()
        memory.add_step(
            thought="思考",
            action="FILE_READ",
            args={"path": "test.txt"},
            expect="内容",
            observation="文件内容",
        )
        memory.store_knowledge("key", "value")
        
        prompt = builder.build_task_prompt("测试任务", memory=memory)
        
        assert "任务目标" in prompt
        assert "执行上下文" in prompt or "执行历史" in prompt or "最近执行记录" in prompt
    
    def test_build_step_prompt(self, builder):
        """测试构建步骤 Prompt"""
        memory = MemoryManager()
        memory.add_step(
            thought="思考",
            action="FILE_READ",
            args={},
            expect="",
            observation="",
        )
        
        prompt = builder.build_step_prompt("任务", memory, current_step=2)
        
        assert "任务: 任务" in prompt
        assert "当前步数: 2/50" in prompt
        assert "最近执行记录" in prompt
    
    def test_build_observation_prompt(self, builder):
        """测试构建观察结果 Prompt"""
        prompt = builder.build_observation_prompt("观察结果")
        
        assert "OBSERVE:" in prompt
        assert "观察结果" in prompt
    
    def test_tools_description_format(self, builder):
        """测试工具描述格式"""
        desc = builder._build_tools_description()
        
        assert "WORKSPACE_TREE" in desc
        assert "FILE_READ" in desc
        assert "FILE_WRITE" in desc
        assert "PYTHON_EXEC" in desc
        assert "SHELL_EXEC" in desc
        assert "ASK_USER" in desc
        assert "REFLECT" in desc
        assert "DONE" in desc
    
    def test_add_custom_tool(self, builder):
        """测试添加自定义工具"""
        builder.add_tool_to_prompt("custom_tool", "自定义工具描述")
        
        prompt = builder.build_system_prompt()
        assert "custom_tool" in prompt
        assert "自定义工具描述" in prompt

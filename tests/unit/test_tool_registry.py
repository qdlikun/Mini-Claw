"""ToolRegistry 单元测试"""

import pytest
from mini_claw.tools.tool_registry import (
    ToolRegistry, ToolDefinition, ToolSchema, ToolValidationError,
    get_registry, register_tool
)


class TestToolSchema:
    
    def test_create_schema(self):
        """测试创建 Schema"""
        schema = ToolSchema(
            name="path",
            type="string",
            description="文件路径",
            required=True
        )
        
        assert schema.name == "path"
        assert schema.type == "string"
        assert schema.required is True


class TestToolDefinition:
    
    def test_get_prompt_description(self):
        """测试生成 Prompt 描述"""
        tool = ToolDefinition(
            name="FILE_READ",
            description="读取文件内容",
            parameters=[
                ToolSchema(name="path", type="string", description="文件路径", required=True)
            ],
            handler=lambda path: "content",
            examples=['{"path": "test.txt"}']
        )
        
        desc = tool.get_prompt_description()
        
        assert "FILE_READ" in desc
        assert "读取文件内容" in desc
        assert "path" in desc
    
    def test_to_dict(self):
        """测试转换为字典"""
        tool = ToolDefinition(
            name="TEST",
            description="测试工具",
            parameters=[],
            handler=lambda: None
        )
        
        data = tool.to_dict()
        
        assert data["name"] == "TEST"
        assert data["description"] == "测试工具"


class TestToolRegistry:
    
    def test_register_and_get(self):
        """测试注册和获取工具"""
        registry = ToolRegistry()
        
        tool = ToolDefinition(
            name="TEST_TOOL",
            description="测试工具",
            parameters=[],
            handler=lambda: "ok"
        )
        
        registry.register(tool)
        
        assert registry.has("TEST_TOOL")
        assert registry.get("TEST_TOOL") == tool
    
    def test_case_insensitive_lookup(self):
        """测试大小写不敏感查找"""
        registry = ToolRegistry()
        
        tool = ToolDefinition(
            name="FILE_READ",
            description="读取文件",
            parameters=[],
            handler=lambda: "ok"
        )
        
        registry.register(tool)
        
        assert registry.has("file_read")
        assert registry.has("FILE_READ")
        assert registry.has("File_Read")
        assert registry.get("file_read") == tool
    
    def test_validate_args_missing_required(self):
        """测试缺少必需参数"""
        registry = ToolRegistry()
        
        tool = ToolDefinition(
            name="TEST",
            description="测试",
            parameters=[
                ToolSchema(name="required_arg", type="string", required=True)
            ],
            handler=lambda **kwargs: None
        )
        
        registry.register(tool)
        
        errors = registry.validate_args("TEST", {})
        assert len(errors) > 0
        assert "required_arg" in errors[0]
    
    def test_validate_args_correct(self):
        """测试参数正确"""
        registry = ToolRegistry()
        
        tool = ToolDefinition(
            name="TEST",
            description="测试",
            parameters=[
                ToolSchema(name="arg1", type="string", required=True)
            ],
            handler=lambda **kwargs: None
        )
        
        registry.register(tool)
        
        errors = registry.validate_args("TEST", {"arg1": "value"})
        assert len(errors) == 0
    
    def test_execute(self):
        """测试执行工具"""
        registry = ToolRegistry()
        
        tool = ToolDefinition(
            name="TEST",
            description="测试",
            parameters=[
                ToolSchema(name="arg1", type="string", required=True)
            ],
            handler=lambda arg1: f"result: {arg1}"
        )
        
        registry.register(tool)
        
        result = registry.execute("TEST", {"arg1": "hello"})
        assert result == "result: hello"
    
    def test_execute_validation_error(self):
        """测试执行时验证错误"""
        registry = ToolRegistry()
        
        tool = ToolDefinition(
            name="TEST",
            description="测试",
            parameters=[
                ToolSchema(name="required_arg", type="string", required=True)
            ],
            handler=lambda **kwargs: None
        )
        
        registry.register(tool)
        
        with pytest.raises(ToolValidationError):
            registry.execute("TEST", {})
    
    def test_unregister(self):
        """测试注销工具"""
        registry = ToolRegistry()
        
        tool = ToolDefinition(
            name="TEST",
            description="测试",
            parameters=[],
            handler=lambda: None
        )
        
        registry.register(tool)
        assert registry.has("TEST")
        
        result = registry.unregister("TEST")
        assert result is True
        assert not registry.has("TEST")
    
    def test_list_tools(self):
        """测试列出工具"""
        registry = ToolRegistry()
        
        registry.register(ToolDefinition(
            name="TOOL1", description="工具1", parameters=[], handler=lambda: None
        ))
        registry.register(ToolDefinition(
            name="TOOL2", description="工具2", parameters=[], handler=lambda: None
        ))
        
        tools = registry.list_tools()
        assert len(tools) == 2
        assert "TOOL1" in tools
        assert "TOOL2" in tools
    
    def test_get_tools_prompt(self):
        """测试生成工具 Prompt"""
        registry = ToolRegistry()
        
        registry.register(ToolDefinition(
            name="TEST",
            description="测试工具",
            parameters=[],
            handler=lambda: None
        ))
        
        prompt = registry.get_tools_prompt()
        
        assert "可用工具" in prompt
        assert "TEST" in prompt


class TestGlobalRegistry:
    
    def test_get_registry(self):
        """测试获取全局注册中心"""
        registry1 = get_registry()
        registry2 = get_registry()
        
        assert registry1 is registry2

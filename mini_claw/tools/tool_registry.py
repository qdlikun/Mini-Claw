"""ToolRegistry - 工具注册中心

统一管理所有工具的注册、验证、执行
"""

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional
import json


@dataclass
class ToolSchema:
    """工具参数 Schema"""
    name: str
    type: str
    description: str = ""
    required: bool = True
    default: Any = None


@dataclass
class ToolDefinition:
    """工具定义"""
    name: str  # 使用大写，与现有系统一致
    description: str
    parameters: List[ToolSchema]
    handler: Callable
    examples: List[str] = field(default_factory=list)
    category: str = "general"
    
    def get_prompt_description(self) -> str:
        lines = [f"### {self.name}", f"描述: {self.description}"]
        
        if self.parameters:
            lines.append("参数:")
            for param in self.parameters:
                required_str = "(必需)" if param.required else "(可选)"
                default_str = f", 默认: {param.default}" if param.default is not None else ""
                lines.append(f"  - {param.name}: {param.type} {required_str}{default_str}")
                if param.description:
                    lines.append(f"    {param.description}")
        else:
            lines.append("参数: 无")
        
        if self.examples:
            lines.append("示例:")
            for example in self.examples:
                lines.append(f"  {example}")
        
        return "\n".join(lines)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "parameters": [
                {
                    "name": p.name,
                    "type": p.type,
                    "description": p.description,
                    "required": p.required,
                    "default": p.default
                }
                for p in self.parameters
            ],
            "examples": self.examples,
            "category": self.category
        }


class ToolValidationError(Exception):
    """工具参数验证错误"""
    pass


class ToolRegistry:
    """工具注册中心
    
    使用大写工具名，与现有系统保持一致。
    """
    
    def __init__(self):
        self._tools: Dict[str, ToolDefinition] = {}
    
    def register(self, tool: ToolDefinition) -> None:
        if tool.name in self._tools:
            raise ValueError(f"工具已存在: {tool.name}")
        self._tools[tool.name] = tool
    
    def unregister(self, name: str) -> bool:
        if name in self._tools:
            del self._tools[name]
            return True
        return False
    
    def get(self, name: str) -> Optional[ToolDefinition]:
        # 统一转大写查找
        return self._tools.get(name.upper())
    
    def has(self, name: str) -> bool:
        return name.upper() in self._tools
    
    def list_tools(self) -> List[str]:
        return list(self._tools.keys())
    
    def validate_args(self, name: str, args: Dict[str, Any]) -> List[str]:
        tool = self.get(name)
        if not tool:
            return [f"工具不存在: {name}"]
        
        errors = []
        
        for param in tool.parameters:
            if param.required and param.name not in args:
                errors.append(f"缺少必需参数: {param.name}")
        
        for param in tool.parameters:
            if param.name in args:
                value = args[param.name]
                expected_type = param.type
                
                if expected_type == "string" and not isinstance(value, str):
                    errors.append(f"参数 {param.name} 应为字符串")
                elif expected_type == "number" and not isinstance(value, (int, float)):
                    errors.append(f"参数 {param.name} 应为数字")
                elif expected_type == "boolean" and not isinstance(value, bool):
                    errors.append(f"参数 {param.name} 应为布尔值")
                elif expected_type == "array" and not isinstance(value, list):
                    errors.append(f"参数 {param.name} 应为数组")
                elif expected_type == "object" and not isinstance(value, dict):
                    errors.append(f"参数 {param.name} 应为对象")
        
        return errors
    
    def execute(self, name: str, args: Dict[str, Any]) -> Any:
        tool = self.get(name)
        if not tool:
            raise ValueError(f"工具不存在: {name}")
        
        errors = self.validate_args(name, args)
        if errors:
            raise ToolValidationError(f"参数验证失败: {'; '.join(errors)}")
        
        return tool.handler(**args)
    
    def get_tools_prompt(self, tools: List[str] = None) -> str:
        if tools:
            tool_defs = [self._tools.get(t.upper()) for t in tools if t.upper() in self._tools]
        else:
            tool_defs = list(self._tools.values())
        
        if not tool_defs:
            return "（暂无可用工具）"
        
        lines = ["可用工具："]
        for tool in tool_defs:
            lines.append("")
            lines.append(tool.get_prompt_description())
        
        return "\n".join(lines)
    
    def get_tools_json(self) -> str:
        tools_data = [tool.to_dict() for tool in self._tools.values()]
        return json.dumps(tools_data, ensure_ascii=False, indent=2)


_global_registry: Optional[ToolRegistry] = None


def get_registry() -> ToolRegistry:
    global _global_registry
    if _global_registry is None:
        _global_registry = ToolRegistry()
    return _global_registry


def register_tool(tool: ToolDefinition) -> None:
    get_registry().register(tool)

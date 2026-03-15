"""Tool Base - 工具基础类

定义统一的工具接口和结果类型
"""

from dataclasses import dataclass, field
from typing import Any, Dict, Optional
from enum import Enum


class ToolErrorType(Enum):
    """工具错误类型"""
    NONE = "none"
    INVALID_ARGS = "invalid_args"
    EXECUTION_ERROR = "execution_error"
    TIMEOUT = "timeout"
    PERMISSION_DENIED = "permission_denied"
    NOT_FOUND = "not_found"
    UNKNOWN = "unknown"


@dataclass
class ToolResult:
    """工具执行结果
    
    所有工具执行后都应返回此结构。
    """
    
    success: bool
    output: str = ""
    error: Optional[str] = None
    error_type: ToolErrorType = ToolErrorType.NONE
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @classmethod
    def success(cls, output: str, metadata: Dict[str, Any] = None) -> "ToolResult":
        return cls(
            success=True,
            output=output,
            error=None,
            error_type=ToolErrorType.NONE,
            metadata=metadata or {}
        )
    
    @classmethod
    def failure(
        cls,
        error: str,
        error_type: ToolErrorType = ToolErrorType.UNKNOWN,
        output: str = "",
        metadata: Dict[str, Any] = None
    ) -> "ToolResult":
        return cls(
            success=False,
            output=output,
            error=error,
            error_type=error_type,
            metadata=metadata or {}
        )
    
    def to_observation(self) -> str:
        """转换为 Agent 可理解的 observation 文本"""
        if self.success:
            return self.output
        else:
            return f"【执行失败】\n错误类型: {self.error_type.value}\n错误信息: {self.error}"
    
    def __bool__(self) -> bool:
        return self.success
    
    def __str__(self) -> str:
        status = "成功" if self.success else f"失败({self.error_type.value})"
        return f"ToolResult({status})"


def to_observation(result: Any) -> str:
    """兼容层：将任意结果转换为 observation
    
    支持：
    - ToolResult 对象
    - 字符串（旧版本兼容）
    
    Args:
        result: 工具执行结果
        
    Returns:
        observation 文本
    """
    if isinstance(result, ToolResult):
        return result.to_observation()
    return str(result)

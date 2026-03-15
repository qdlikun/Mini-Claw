"""ToolResult 单元测试"""

import pytest
from mini_claw.tools.base import ToolResult, ToolErrorType, to_observation


class TestToolResult:
    
    def test_success_creation(self):
        """测试成功结果创建"""
        result = ToolResult.success(output="文件内容")
        
        assert result.success is True
        assert result.output == "文件内容"
        assert result.error is None
        assert result.error_type == ToolErrorType.NONE
        assert bool(result) is True
    
    def test_failure_creation(self):
        """测试失败结果创建"""
        result = ToolResult.failure(
            error="文件不存在",
            error_type=ToolErrorType.NOT_FOUND
        )
        
        assert result.success is False
        assert result.error == "文件不存在"
        assert result.error_type == ToolErrorType.NOT_FOUND
        assert bool(result) is False
    
    def test_to_observation_success(self):
        """测试成功结果的 observation"""
        result = ToolResult.success(output="内容")
        obs = result.to_observation()
        
        assert obs == "内容"
    
    def test_to_observation_failure(self):
        """测试失败结果的 observation"""
        result = ToolResult.failure(
            error="文件不存在",
            error_type=ToolErrorType.NOT_FOUND
        )
        obs = result.to_observation()
        
        assert "执行失败" in obs
        assert "文件不存在" in obs
        assert "not_found" in obs
    
    def test_metadata(self):
        """测试元数据"""
        result = ToolResult.success(
            output="内容",
            metadata={"path": "test.txt", "size": 100}
        )
        
        assert result.metadata["path"] == "test.txt"
        assert result.metadata["size"] == 100
    
    def test_str_representation(self):
        """测试字符串表示"""
        success = ToolResult.success(output="ok")
        failure = ToolResult.failure(error="fail")
        
        assert "成功" in str(success)
        assert "失败" in str(failure)
    
    def test_bool_conversion(self):
        """测试布尔转换"""
        success = ToolResult.success(output="ok")
        failure = ToolResult.failure(error="fail")
        
        assert bool(success) is True
        assert bool(failure) is False
        assert not failure
        assert success


class TestToObservation:
    
    def test_tool_result_input(self):
        """测试 ToolResult 输入"""
        result = ToolResult.success(output="内容")
        obs = to_observation(result)
        
        assert obs == "内容"
    
    def test_string_input(self):
        """测试字符串输入（兼容旧版本）"""
        obs = to_observation("普通字符串")
        
        assert obs == "普通字符串"
    
    def test_failure_result_input(self):
        """测试失败结果输入"""
        result = ToolResult.failure(
            error="错误",
            error_type=ToolErrorType.EXECUTION_ERROR
        )
        obs = to_observation(result)
        
        assert "执行失败" in obs
        assert "错误" in obs


class TestToolErrorType:
    
    def test_error_types_exist(self):
        """测试错误类型存在"""
        assert ToolErrorType.NONE.value == "none"
        assert ToolErrorType.INVALID_ARGS.value == "invalid_args"
        assert ToolErrorType.EXECUTION_ERROR.value == "execution_error"
        assert ToolErrorType.TIMEOUT.value == "timeout"
        assert ToolErrorType.PERMISSION_DENIED.value == "permission_denied"
        assert ToolErrorType.NOT_FOUND.value == "not_found"
        assert ToolErrorType.UNKNOWN.value == "unknown"

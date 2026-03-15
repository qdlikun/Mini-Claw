"""Workspace Tools 单元测试"""

import os
import pytest
from pathlib import Path

from mini_claw.tools.workspace_tools import WorkspaceTools, PathSecurityError, WorkspaceError


class TestWorkspaceTools:
    """WorkspaceTools 测试类"""
    
    @pytest.fixture
    def temp_workspace(self, tmp_path):
        """创建临时 workspace"""
        # 创建测试目录结构
        (tmp_path / "data").mkdir()
        (tmp_path / "output").mkdir()
        (tmp_path / "data" / "test.txt").write_text("test content")
        (tmp_path / "data" / "subdir").mkdir()
        (tmp_path / "data" / "subdir" / "nested.txt").write_text("nested")
        
        return tmp_path
    
    @pytest.fixture
    def tools(self, temp_workspace):
        """创建测试工具实例"""
        return WorkspaceTools(workspace_dir=temp_workspace)
    
    def test_init_default(self):
        """测试默认初始化"""
        tools = WorkspaceTools()
        assert tools.workspace_dir is not None
    
    def test_init_custom(self, temp_workspace):
        """测试自定义 workspace"""
        tools = WorkspaceTools(workspace_dir=temp_workspace)
        assert tools.workspace_dir == temp_workspace.resolve()
    
    def test_tree_root(self, tools):
        """测试获取根目录树"""
        tree = tools.tree("")
        
        assert len(tree) == 2  # data 和 output
        names = [item["name"] for item in tree]
        assert "data" in names
        assert "output" in names
    
    def test_tree_subdirectory(self, tools):
        """测试获取子目录树"""
        tree = tools.tree("data")
        
        names = [item["name"] for item in tree]
        assert "test.txt" in names
        assert "subdir" in names
    
    def test_tree_max_depth(self, tools):
        """测试目录树深度限制"""
        tree = tools.tree("", max_depth=1)
        
        # 第一层应该有 data 和 output
        data_dir = next((item for item in tree if item["name"] == "data"), None)
        assert data_dir is not None
        # 深度为1，不应该有 children
        assert "children" not in data_dir or not data_dir.get("children")
    
    def test_tree_nonexistent(self, tools):
        """测试获取不存在的目录"""
        with pytest.raises(WorkspaceError, match="路径不存在"):
            tools.tree("nonexistent")
    
    def test_tree_not_directory(self, tools):
        """测试获取文件作为目录"""
        with pytest.raises(WorkspaceError, match="不是目录"):
            tools.tree("data/test.txt")
    
    def test_list_files(self, tools):
        """测试列出文件"""
        files = tools.list_files("data")
        
        names = [f["name"] for f in files]
        assert "test.txt" in names
        assert "subdir" in names
    
    def test_validate_path_valid(self, tools):
        """测试验证有效路径"""
        assert tools.validate_path("data") is True
        assert tools.validate_path("data/test.txt") is True
        assert tools.validate_path("") is True
    
    def test_validate_path_invalid(self, tools):
        """测试验证无效路径"""
        assert tools.validate_path("../outside") is False
        assert tools.validate_path("data/../../../etc") is False
    
    def test_is_safe_path_valid(self, tools):
        """测试安全路径检查（有效）"""
        assert tools.is_safe_path("data") is True
        assert tools.is_safe_path("data/test.txt") is True
    
    def test_is_safe_path_nonexistent(self, tools):
        """测试安全路径检查（不存在）"""
        assert tools.is_safe_path("nonexistent") is False
    
    def test_get_relative_path(self, tools, temp_workspace):
        """测试获取相对路径"""
        full_path = temp_workspace / "data" / "test.txt"
        relative = tools.get_relative_path(full_path)
        
        # Windows 使用反斜杠，转换为正斜杠进行比较
        assert relative.replace("\\", "/") == "data/test.txt"
    
    def test_get_relative_path_outside(self, tools):
        """测试获取外部路径的相对路径"""
        with pytest.raises(PathSecurityError):
            tools.get_relative_path("/etc/passwd")
    
    def test_exists(self, tools):
        """测试路径存在检查"""
        assert tools.exists("data") is True
        assert tools.exists("data/test.txt") is True
        assert tools.exists("nonexistent") is False
    
    def test_is_file(self, tools):
        """测试文件检查"""
        assert tools.is_file("data/test.txt") is True
        assert tools.is_file("data") is False  # 是目录
        assert tools.is_file("nonexistent") is False
    
    def test_is_dir(self, tools):
        """测试目录检查"""
        assert tools.is_dir("data") is True
        assert tools.is_dir("data/test.txt") is False  # 是文件
        assert tools.is_dir("nonexistent") is False
    
    def test_resolve_path_traversal(self, tools):
        """测试路径遍历攻击防护"""
        with pytest.raises(PathSecurityError):
            tools._resolve_path("../outside")
        
        with pytest.raises(PathSecurityError):
            tools._resolve_path("data/../../../etc/passwd")
    
    def test_resolve_path_absolute(self, tools, temp_workspace):
        """测试绝对路径解析"""
        abs_path = str(temp_workspace / "data")
        resolved = tools._resolve_path(abs_path)
        
        assert resolved == temp_workspace / "data"
    
    def test_resolve_path_absolute_outside(self, tools):
        """测试外部绝对路径"""
        with pytest.raises(PathSecurityError):
            tools._resolve_path("/etc/passwd")

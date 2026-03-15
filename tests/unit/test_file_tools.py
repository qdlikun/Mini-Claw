"""File Tools 单元测试"""

import pytest
from pathlib import Path

from mini_claw.tools.file_tools import FileTools, FileError, FileTooLargeError
from mini_claw.tools.workspace_tools import PathSecurityError


class TestFileTools:
    """FileTools 测试类"""
    
    @pytest.fixture
    def temp_workspace(self, tmp_path):
        """创建临时 workspace"""
        (tmp_path / "data").mkdir()
        (tmp_path / "output").mkdir()
        (tmp_path / "data" / "test.txt").write_text("test content", encoding='utf-8')
        return tmp_path
    
    @pytest.fixture
    def file_tools(self, temp_workspace):
        """创建文件工具实例"""
        from mini_claw.tools.workspace_tools import WorkspaceTools
        workspace = WorkspaceTools(workspace_dir=temp_workspace)
        return FileTools(workspace_tools=workspace)
    
    def test_read_existing_file(self, file_tools):
        """测试读取存在的文件"""
        content = file_tools.read("data/test.txt")
        assert content == "test content"
    
    def test_read_nonexistent_file(self, file_tools):
        """测试读取不存在的文件"""
        with pytest.raises(FileError, match="文件不存在"):
            file_tools.read("nonexistent.txt")
    
    def test_read_directory(self, file_tools):
        """测试读取目录（应该失败）"""
        with pytest.raises(FileError, match="不是文件"):
            file_tools.read("data")
    
    def test_read_with_encoding(self, file_tools, temp_workspace):
        """测试指定编码读取"""
        # 创建 GBK 编码文件
        gbk_file = temp_workspace / "data" / "gbk.txt"
        gbk_file.write_bytes("中文内容".encode('gbk'))
        
        content = file_tools.read("data/gbk.txt", encoding='gbk')
        assert content == "中文内容"
    
    def test_read_auto_encoding_utf8(self, file_tools):
        """测试自动检测 UTF-8 编码"""
        content = file_tools.read("data/test.txt")
        assert content == "test content"
    
    def test_write_new_file(self, file_tools, temp_workspace):
        """测试写入新文件"""
        file_tools.write("output/new.txt", "new content")
        
        written = (temp_workspace / "output" / "new.txt").read_text()
        assert written == "new content"
    
    def test_write_nested_directory(self, file_tools, temp_workspace):
        """测试写入嵌套目录"""
        file_tools.write("output/nested/deep/file.txt", "deep content")
        
        written = (temp_workspace / "output" / "nested" / "deep" / "file.txt").read_text()
        assert written == "deep content"
    
    def test_write_append(self, file_tools, temp_workspace):
        """测试追加写入"""
        file_tools.write("data/test.txt", " appended", append=True)
        
        content = (temp_workspace / "data" / "test.txt").read_text()
        assert content == "test content appended"
    
    def test_write_outside_workspace(self, file_tools):
        """测试写入 workspace 外（应该失败）"""
        with pytest.raises(PathSecurityError):
            file_tools.write("../outside.txt", "content")
    
    def test_exists(self, file_tools):
        """测试文件存在检查"""
        assert file_tools.exists("data/test.txt") is True
        assert file_tools.exists("nonexistent.txt") is False
    
    def test_get_size(self, file_tools):
        """测试获取文件大小"""
        size = file_tools.get_size("data/test.txt")
        assert size == len("test content")
    
    def test_get_size_nonexistent(self, file_tools):
        """测试获取不存在文件的大小"""
        with pytest.raises(FileError, match="文件不存在"):
            file_tools.get_size("nonexistent.txt")
    
    def test_get_info_existing(self, file_tools):
        """测试获取文件信息（存在）"""
        info = file_tools.get_info("data/test.txt")
        
        assert info["name"] == "test.txt"
        assert info["exists"] is True
        assert info["is_file"] is True
        assert info["size"] == len("test content")
    
    def test_get_info_nonexistent(self, file_tools):
        """测试获取文件信息（不存在）"""
        info = file_tools.get_info("nonexistent.txt")
        
        assert info["name"] == "nonexistent.txt"
        assert info["exists"] is False
    
    def test_get_info_directory(self, file_tools):
        """测试获取目录信息"""
        info = file_tools.get_info("data")
        
        assert info["name"] == "data"
        assert info["exists"] is True
        assert info["is_dir"] is True
    
    def test_read_binary(self, file_tools):
        """测试二进制读取"""
        content = file_tools.read_binary("data/test.txt")
        assert content == b"test content"
    
    def test_write_binary(self, file_tools, temp_workspace):
        """测试二进制写入"""
        file_tools.write_binary("output/binary.bin", b"\x00\x01\x02\x03")
        
        written = (temp_workspace / "output" / "binary.bin").read_bytes()
        assert written == b"\x00\x01\x02\x03"
    
    def test_read_large_file(self, file_tools, temp_workspace):
        """测试读取大文件（应该失败）"""
        # 创建大文件
        large_file = temp_workspace / "data" / "large.txt"
        large_file.write_text("x" * 100)
        
        # 设置很小的限制
        with pytest.raises(FileTooLargeError):
            file_tools.read("data/large.txt", max_size=50)

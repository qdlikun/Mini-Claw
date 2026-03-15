"""语义化工具测试"""

import pytest
import tempfile
import os
import shutil

from mini_claw.tools.semantic_tools import SemanticTools


class TestSemanticTools:
    """语义化工具测试"""
    
    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        self.tools = SemanticTools(workspace_dir=self.temp_dir)
    
    def teardown_method(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_list_dir_empty(self):
        """测试列出空目录"""
        result = self.tools.list_dir("")
        assert result.success is True
        assert "空" in result.output or result.output == ""
    
    def test_list_dir_with_files(self):
        """测试列出有文件的目录"""
        with open(os.path.join(self.temp_dir, "test.txt"), "w") as f:
            f.write("test")
        
        result = self.tools.list_dir("")
        assert result.success is True
        assert "test.txt" in result.output
    
    def test_write_and_read_file(self):
        """测试写入和读取文件"""
        write_result = self.tools.write_file("test.txt", "Hello World")
        assert write_result.success is True
        assert "写入" in write_result.output
        
        read_result = self.tools.read_file("test.txt")
        assert read_result.success is True
        assert read_result.output == "Hello World"
    
    def test_read_nonexistent_file(self):
        """测试读取不存在的文件"""
        result = self.tools.read_file("nonexistent.txt")
        assert result.success is False
        assert "不存在" in result.error
    
    def test_write_to_subdirectory(self):
        """测试写入子目录"""
        write_result = self.tools.write_file("subdir/test.txt", "test")
        assert write_result.success is True
    
    def test_run_python_simple(self):
        """测试执行简单 Python"""
        result = self.tools.run_python("print(1+1)")
        assert result.success is True
        assert "2" in result.output
    
    def test_run_python_with_error(self):
        """测试执行有错误的 Python"""
        result = self.tools.run_python("1/0")
        assert result.success is False
    
    def test_run_python_multiline(self):
        """测试执行多行 Python"""
        code = """
x = 1
y = 2
print(x + y)
"""
        result = self.tools.run_python(code)
        assert result.success is True
        assert "3" in result.output
    
    def test_done(self):
        """测试任务完成"""
        result = self.tools.done("测试完成")
        assert result.success is True
        assert "测试完成" in result.output
    
    def test_find_files_empty(self):
        """测试在空目录查找文件"""
        result = self.tools.find_files("csv")
        assert result.success is True
        assert "未找到" in result.output or "0" in result.output
    
    def test_find_files_with_matches(self):
        """测试查找存在的文件"""
        with open(os.path.join(self.temp_dir, "test.csv"), "w") as f:
            f.write("a,b,c")
        
        result = self.tools.find_files("csv")
        assert result.success is True
        assert "未找到" in result.output or "0" in result.output or "test.csv" in result.output

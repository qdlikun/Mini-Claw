"""Router V25 测试"""

import pytest
from unittest.mock import Mock

from mini_claw.router.router_v25 import RouterV25, RouteResult


class TestRouterV25:
    """Router V25 测试"""
    
    def setup_method(self):
        self.router = RouterV25()
    
    # ==================== Layer 1: Regex 测试 ====================
    
    def test_greeting_nihao(self):
        """测试问候语：你好"""
        result = self.router.route("你好")
        assert result.task_type == "chat"
        assert result.layer == "regex"
    
    def test_greeting_hello(self):
        """测试问候语：hello"""
        result = self.router.route("hello")
        assert result.task_type == "chat"
        assert result.layer == "regex"
    
    def test_greeting_hi(self):
        """测试问候语：hi"""
        result = self.router.route("hi")
        assert result.task_type == "chat"
        assert result.layer == "regex"
    
    def test_memory(self):
        """测试记忆操作"""
        result = self.router.route("记下来这个方法")
        assert result.task_type == "memory"
        assert result.layer == "regex"
    
    def test_memory_variant(self):
        """测试记忆操作变体"""
        result = self.router.route("保存方法")
        assert result.task_type == "memory"
        assert result.layer == "regex"
    
    def test_skill_generation(self):
        """测试 Skill 生成"""
        result = self.router.route("生成skill测试")
        assert result.task_type == "skill_generation"
        assert result.layer == "regex"
    
    # ==================== Layer 2: Keyword 测试 ====================
    
    def test_find_csv(self):
        """测试文件查找：找csv"""
        result = self.router.route("找csv")
        assert result.task_type == "simple"
        assert result.layer == "keyword"
    
    def test_find_csv_variant_1(self):
        """测试文件查找变体：找一下csv"""
        result = self.router.route("找一下csv")
        assert result.task_type == "simple"
        assert result.layer == "keyword"
    
    def test_find_csv_variant_2(self):
        """测试文件查找变体：帮我找csv"""
        result = self.router.route("帮我找csv")
        assert result.task_type == "simple"
        assert result.layer == "keyword"
    
    def test_find_csv_variant_3(self):
        """测试文件查找变体：csv文件在哪"""
        result = self.router.route("csv文件在哪")
        assert result.task_type == "simple"
        assert result.layer == "keyword"
    
    def test_find_csv_variant_4(self):
        """测试文件查找变体：有没有csv"""
        result = self.router.route("有没有csv")
        assert result.task_type == "simple"
        assert result.layer == "keyword"
    
    def test_find_txt(self):
        """测试文件查找：txt"""
        result = self.router.route("查找txt文件")
        assert result.task_type == "simple"
        assert result.layer == "keyword"
    
    def test_find_json(self):
        """测试文件查找：json"""
        result = self.router.route("搜索json")
        assert result.task_type == "simple"
        assert result.layer == "keyword"
    
    def test_directory(self):
        """测试目录操作：列出目录"""
        result = self.router.route("列出目录")
        assert result.task_type == "simple"
        assert result.layer == "keyword"
    
    def test_directory_variant_1(self):
        """测试目录操作变体：目录里有什么"""
        result = self.router.route("目录里有什么")
        assert result.task_type == "simple"
        assert result.layer == "keyword"
    
    def test_directory_variant_2(self):
        """测试目录操作变体：看看目录"""
        result = self.router.route("看看目录")
        assert result.task_type == "simple"
        assert result.layer == "keyword"
    
    def test_directory_variant_3(self):
        """测试目录操作变体：当前目录有什么"""
        result = self.router.route("当前目录有什么")
        assert result.task_type == "simple"
        assert result.layer == "keyword"
    
    def test_data_analysis(self):
        """测试数据分析"""
        result = self.router.route("分析销售数据")
        assert result.task_type == "data_explore"
        assert result.layer == "keyword"
    
    def test_data_statistics(self):
        """测试数据统计"""
        result = self.router.route("统计销售额")
        assert result.task_type == "data_explore"
        assert result.layer == "keyword"
    
    def test_script(self):
        """测试脚本执行"""
        result = self.router.route("执行脚本")
        assert result.task_type == "script"
        assert result.layer == "keyword"
    
    # ==================== Layer 3: LLM 测试 ====================
    
    def test_llm_fallback(self):
        """测试 LLM 兜底"""
        result = self.router.route("复杂任务需要多步处理")
        assert result.task_type == "react"
        assert result.layer == "llm"
    
    def test_llm_with_client(self):
        """测试 LLM 路由"""
        mock_llm = Mock()
        mock_llm.generate.return_value = "react"
        
        router = RouterV25(llm_client=mock_llm)
        result = router.route("帮我做一个复杂的多步骤任务")
        
        assert result.task_type == "react"
        assert result.layer == "llm"
    
    # ==================== 边界测试 ====================
    
    def test_empty_input(self):
        """测试空输入"""
        result = self.router.route("")
        assert result.task_type == "react"
    
    def test_whitespace_input(self):
        """测试空白输入"""
        result = self.router.route("   ")
        assert result.task_type == "react"

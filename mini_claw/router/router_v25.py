"""Router V25 - 三层漏斗路由器

架构：regex → keyword → llm

设计思路：
1. Layer 1: Regex 匹配确定性任务（<1ms）
2. Layer 2: Keyword 匹配核心任务（<5ms）
3. Layer 3: LLM 路由兜底（~500ms）
"""

import re
from typing import Optional
from dataclasses import dataclass


@dataclass
class RouteResult:
    """路由结果"""
    task_type: str
    confidence: float
    layer: str
    reasoning: str


class RouterV25:
    """三层漏斗路由器 V2.5
    
    使用方法：
        router = RouterV25(llm_client)
        result = router.route("找csv文件")
        print(result.task_type)  # "simple"
    """
    
    GREETING_PATTERNS = [
        r'^你好[，。！]?$',
        r'^您好[，。！]?$',
        r'^hello[!\.]?$',
        r'^hi[!\.]?$',
        r'^在吗[？?]?$',
        r'^嗨[，。！]?$',
    ]
    
    MEMORY_PATTERNS = ['记下来', '保存方法', '记录方法', '记住这个']
    SKILL_GEN_PATTERNS = ['生成skill', '创建skill', '新建skill']
    
    FILE_EXTENSIONS = [
        'csv', 'txt', 'json', 'py', 'xlsx', 'xls',
        'md', 'xml', 'yaml', 'yml', 'log', 'ini',
        'html', 'css', 'js', 'ts', 'pdf', 'doc',
    ]
    
    FIND_KEYWORDS = [
        '找', '查找', '搜索', '搜', '寻找', '定位',
        '找一下', '帮我找', '找找', '搜一下',
        '有没有', '在哪', '在哪里', '看看有什么',
        '看看有没有', '查一下', '查查',
    ]
    
    DIR_KEYWORDS = [
        '目录', '文件夹', '路径', 'workspace',
        '工作区', '当前目录', '当前路径',
    ]
    
    DIR_ACTIONS = [
        '列出', '查看', '看看', '显示', '有什么',
        '里面有什么', '里面', '结构', '内容',
        '下面有什么', '里有什么', '有哪些',
    ]
    
    DATA_KEYWORDS = ['分析', '统计', '计算', '汇总', '处理数据', '数据概览', '数据分布']
    SCRIPT_KEYWORDS = ['执行脚本', '运行代码', '写个脚本', '批量处理']
    
    LLM_ROUTER_PROMPT = """判断用户任务类型。

类型定义：
- chat: 问候、闲聊
- simple: 查找文件、列出目录
- data: 分析数据、统计数据
- script: 执行脚本、运行代码
- memory: 记下来、保存方法
- skill: 生成skill
- react: 复杂任务，需要多步推理

只输出类型名称，不要其他内容。

用户输入：{input}

类型："""
    
    def __init__(self, llm_client=None):
        self.llm = llm_client
        self._greeting_re = [re.compile(p, re.IGNORECASE) for p in self.GREETING_PATTERNS]
    
    def route(self, text: str) -> RouteResult:
        text_lower = text.lower().strip()
        
        result = self._regex_match(text_lower)
        if result:
            return result
        
        result = self._keyword_match(text_lower)
        if result:
            return result
        
        return self._llm_route(text)
    
    def _regex_match(self, text: str) -> Optional[RouteResult]:
        for pattern in self._greeting_re:
            if pattern.match(text):
                return RouteResult('chat', 0.95, 'regex', '问候语匹配')
        
        for keyword in self.MEMORY_PATTERNS:
            if keyword in text:
                return RouteResult('memory', 0.95, 'regex', f'记忆关键词: {keyword}')
        
        for keyword in self.SKILL_GEN_PATTERNS:
            if text.startswith(keyword):
                return RouteResult('skill_generation', 0.95, 'regex', f'Skill生成: {keyword}')
        
        return None
    
    def _keyword_match(self, text: str) -> Optional[RouteResult]:
        result = self._match_file_find(text)
        if result:
            return result
        
        result = self._match_directory(text)
        if result:
            return result
        
        result = self._match_data(text)
        if result:
            return result
        
        result = self._match_script(text)
        if result:
            return result
        
        return None
    
    def _match_file_find(self, text: str) -> Optional[RouteResult]:
        has_ext = False
        matched_ext = None
        
        for ext in self.FILE_EXTENSIONS:
            patterns = [
                f'.{ext}',
                f'{ext}文件',
                f' {ext} ',
                f' {ext}',
                f'{ext} ',
                ext,
            ]
            for p in patterns:
                if p in text:
                    has_ext = True
                    matched_ext = ext
                    break
            if has_ext:
                break
        
        if not has_ext and '文件' in text:
            has_ext = True
            matched_ext = '文件'
        
        if not has_ext:
            return None
        
        for kw in self.FIND_KEYWORDS:
            if kw in text:
                return RouteResult('simple', 0.90, 'keyword', f'文件查找: [{kw}] + [{matched_ext}]')
        
        return None
    
    def _match_directory(self, text: str) -> Optional[RouteResult]:
        has_dir = False
        matched_dir = None
        
        for kw in self.DIR_KEYWORDS:
            if kw in text:
                has_dir = True
                matched_dir = kw
                break
        
        if not has_dir:
            return None
        
        for action in self.DIR_ACTIONS:
            if action in text:
                return RouteResult('simple', 0.88, 'keyword', f'目录操作: [{matched_dir}] + [{action}]')
        
        return None
    
    def _match_data(self, text: str) -> Optional[RouteResult]:
        for kw in self.DATA_KEYWORDS:
            if kw in text:
                return RouteResult('data_explore', 0.85, 'keyword', f'数据分析: {kw}')
        return None
    
    def _match_script(self, text: str) -> Optional[RouteResult]:
        for kw in self.SCRIPT_KEYWORDS:
            if kw in text:
                return RouteResult('script', 0.85, 'keyword', f'脚本执行: {kw}')
        return None
    
    def _llm_route(self, text: str) -> RouteResult:
        if not self.llm:
            return RouteResult('react', 0.5, 'llm', '无LLM，默认react')
        
        try:
            prompt = self.LLM_ROUTER_PROMPT.format(input=text)
            response = self.llm.generate(prompt)
            task_type = response.strip().lower()
            
            valid_types = ['chat', 'simple', 'data', 'script', 'memory', 'skill', 'react']
            if task_type not in valid_types:
                task_type = 'react'
            
            return RouteResult(task_type, 0.80, 'llm', 'LLM判断')
        except Exception as e:
            return RouteResult('react', 0.5, 'llm', f'LLM错误: {e}')

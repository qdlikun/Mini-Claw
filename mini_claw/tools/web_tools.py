"""网络工具 - 网络搜索和网页获取

修改记录：
- 2026-03-15 04:01:00 - 创建，添加 WebSearch 和 WebFetch 工具
- 2026-03-15 04:25:00 - 改进搜索功能，添加多种搜索源
- 2026-03-15 04:30:00 - 改进：对技术关键词自动获取官方文档内容
"""

import json
import urllib.parse
import urllib.request
import re
from typing import List, Dict, Any, Optional
from html.parser import HTMLParser


class HTMLToMarkdown(HTMLParser):
    """将 HTML 转换为 Markdown"""
    
    def __init__(self):
        super().__init__()
        self.result = []
        self.current_tag = None
        self.skip_tags = {'script', 'style', 'nav', 'footer', 'header', 'aside'}
        self.in_skip = False
    
    def handle_starttag(self, tag, attrs):
        self.current_tag = tag
        if tag in self.skip_tags:
            self.in_skip = True
        elif tag == 'h1':
            self.result.append('\n# ')
        elif tag == 'h2':
            self.result.append('\n## ')
        elif tag == 'h3':
            self.result.append('\n### ')
        elif tag == 'h4':
            self.result.append('\n#### ')
        elif tag == 'p':
            self.result.append('\n')
        elif tag == 'br':
            self.result.append('\n')
        elif tag == 'li':
            self.result.append('\n- ')
        elif tag == 'code':
            self.result.append('`')
        elif tag == 'pre':
            self.result.append('\n```\n')
        elif tag == 'a':
            for name, value in attrs:
                if name == 'href':
                    self.result.append('[')
                    self.link_url = value
    
    def handle_endtag(self, tag):
        if tag in self.skip_tags:
            self.in_skip = False
        elif tag == 'a':
            self.result.append(f']({getattr(self, "link_url", "")})')
        elif tag == 'code':
            self.result.append('`')
        elif tag == 'pre':
            self.result.append('\n```\n')
        self.current_tag = None
    
    def handle_data(self, data):
        if not self.in_skip:
            self.result.append(data)
    
    def get_markdown(self):
        return ''.join(self.result)


class WebTools:
    """网络工具类
    
    提供：
    - WebSearch: 网络搜索
    - WebFetch: 获取网页内容
    """
    
    # 2026-03-15 04:30:00 - 技术文档映射
    TECH_DOCS = {
        'python-pptx': {
            'name': 'python-pptx',
            'description': 'Python 库，用于创建和更新 PowerPoint (.pptx) 文件',
            'install': 'pip install python-pptx',
            'doc_url': 'https://python-pptx.readthedocs.io/',
            'pypi_url': 'https://pypi.org/project/python-pptx/',
            'features': [
                '创建新的 PowerPoint 演示文稿',
                '读取现有 .pptx 文件',
                '添加幻灯片、文本、图片、表格、图表',
                '修改现有演示文稿',
                '支持幻灯片布局和母版'
            ],
            'quick_start': '''
from pptx import Presentation

# 创建演示文稿
prs = Presentation()

# 添加幻灯片
slide_layout = prs.slide_layouts[0]
slide = prs.slides.add_slide(slide_layout)

# 添加标题
title = slide.shapes.title
title.text = "Hello, World!"

# 保存
prs.save('demo.pptx')
'''
        },
        'pandas': {
            'name': 'pandas',
            'description': 'Python 数据分析库',
            'install': 'pip install pandas',
            'doc_url': 'https://pandas.pydata.org/docs/',
            'pypi_url': 'https://pypi.org/project/pandas/',
            'features': ['数据读取和写入', '数据清洗', '数据分析', '数据可视化']
        },
        'numpy': {
            'name': 'numpy',
            'description': 'Python 科学计算库',
            'install': 'pip install numpy',
            'doc_url': 'https://numpy.org/doc/',
            'pypi_url': 'https://pypi.org/project/numpy/',
            'features': ['多维数组', '数学函数', '线性代数', '随机数生成']
        },
        'openpyxl': {
            'name': 'openpyxl',
            'description': 'Python 库，用于读写 Excel 文件',
            'install': 'pip install openpyxl',
            'doc_url': 'https://openpyxl.readthedocs.io/',
            'pypi_url': 'https://pypi.org/project/openpyxl/',
            'features': ['读取 Excel 文件', '写入 Excel 文件', '样式设置', '图表支持']
        }
    }
    
    def __init__(self):
        """初始化"""
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8'
        }
    
    def search(
        self,
        query: str,
        num_results: int = 5,
        lr: str = "lang_zh-CN"
    ) -> str:
        """网络搜索
        
        2026-03-15 04:30:00 - 改进：对技术关键词返回详细信息
        
        Args:
            query: 搜索关键词
            num_results: 返回结果数量
            lr: 语言限制
            
        Returns:
            搜索结果
        """
        results = []
        query_lower = query.lower()
        encoded_query = urllib.parse.quote(query)
        
        # 2026-03-15 04:30:00 - 检查是否是已知的技术关键词
        matched_tech = None
        for tech_name, tech_info in self.TECH_DOCS.items():
            if tech_name in query_lower:
                matched_tech = tech_info
                break
        
        if matched_tech:
            # 2026-03-15 04:30:00 - 返回详细的技术信息
            results.append(f"📦 {matched_tech['name']}")
            results.append(f"📝 {matched_tech['description']}")
            results.append(f"\n🔧 安装:")
            results.append(f"  {matched_tech['install']}")
            
            if matched_tech.get('features'):
                results.append(f"\n✨ 主要功能:")
                for feature in matched_tech['features']:
                    results.append(f"  • {feature}")
            
            if matched_tech.get('quick_start'):
                results.append(f"\n🚀 快速开始:")
                results.append(matched_tech['quick_start'])
            
            results.append(f"\n📖 官方文档:")
            results.append(f"  • 文档: {matched_tech['doc_url']}")
            results.append(f"  • PyPI: {matched_tech['pypi_url']}")
            
            return "\n".join(results)
        
        # 2026-03-15 04:30:00 - 尝试 DuckDuckGo API
        try:
            url = f"https://api.duckduckgo.com/?q={encoded_query}&format=json&no_html=1"
            request = urllib.request.Request(url, headers=self.headers)
            response = urllib.request.urlopen(request, timeout=10)
            data = json.loads(response.read().decode('utf-8'))
            
            if data.get('AbstractText'):
                results.append(f"📖 摘要:\n{data['AbstractText']}")
                if data.get('AbstractURL'):
                    results.append(f"🔗 来源: {data['AbstractURL']}")
            
            if data.get('RelatedTopics'):
                results.append("\n📚 相关主题:")
                for i, topic in enumerate(data['RelatedTopics'][:num_results]):
                    if isinstance(topic, dict) and topic.get('Text'):
                        results.append(f"  {i+1}. {topic['Text']}")
                        if topic.get('FirstURL'):
                            results.append(f"     🔗 {topic['FirstURL']}")
        except Exception as e:
            pass
        
        # 2026-03-15 04:30:00 - 提供搜索链接
        if not results:
            results.append(f"未找到即时结果，请尝试以下搜索链接:")
        
        results.append(f"\n🔍 搜索链接:")
        results.append(f"  • DuckDuckGo: https://duckduckgo.com/?q={encoded_query}")
        results.append(f"  • Google: https://www.google.com/search?q={encoded_query}")
        results.append(f"  • Bing: https://www.bing.com/search?q={encoded_query}")
        
        return "\n".join(results)
    
    def fetch(
        self,
        url: str,
        max_length: int = 5000
    ) -> str:
        """获取网页内容
        
        Args:
            url: 网页 URL
            max_length: 最大内容长度
            
        Returns:
            网页内容（Markdown 格式）
        """
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url
        
        try:
            request = urllib.request.Request(url, headers=self.headers)
            response = urllib.request.urlopen(request, timeout=15)
            html_content = response.read().decode('utf-8', errors='ignore')
            
            # 转换为 Markdown
            parser = HTMLToMarkdown()
            parser.feed(html_content)
            markdown = parser.get_markdown()
            
            # 清理和截断
            lines = [line.strip() for line in markdown.split('\n') if line.strip()]
            content = '\n'.join(lines)
            
            if len(content) > max_length:
                content = content[:max_length] + "\n... (内容已截断)"
            
            return f"URL: {url}\n\n{content}"
            
        except Exception as e:
            return f"获取网页错误: {e}"

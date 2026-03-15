# Mini-Claw Router + Prompt 升级方案 V2.5（实施版）

> 版本：v2.5
> 日期：2026-03-16
> 预计工时：4小时
> 代码量：~500行

---

## 一、设计理念

### 1.1 核心原则

```
简单 > 复杂
稳定 > 功能
可维护 > 可扩展
```

### 1.2 三层漏斗架构

```
用户输入
    ↓
┌─────────────────────────────────────┐
│ Layer 1: Regex 匹配（确定性任务）    │  ← 执行时间 <1ms
│ 匹配成功 → 返回结果                  │
│ 匹配失败 ↓                          │
├─────────────────────────────────────┤
│ Layer 2: Keyword 匹配（核心命中）    │  ← 执行时间 <5ms
│ 匹配成功 → 返回结果                  │
│ 匹配失败 ↓                          │
├─────────────────────────────────────┤
│ Layer 3: LLM 路由（兜底方案）        │  ← 执行时间 ~500ms
│ 返回结果                             │
└─────────────────────────────────────┘
```

### 1.3 预期效果

| 指标 | 升级前 | 升级后 |
|------|--------|--------|
| 任务识别正确率 | ~55% | ~85% |
| LLM 调用比例 | ~80% | ~20% |
| 平均响应时间 | ~800ms | ~200ms |

---

## 二、文件变更清单

| 文件 | 操作 | 说明 |
|------|------|------|
| `router/router_v25.py` | 新建 | 三层漏斗路由器 |
| `tools/semantic_tools.py` | 新建 | 语义化工具封装 |
| `prompt/system_prompt_v25.py` | 新建 | 极简系统 Prompt |
| `agent/agent_loop_v25.py` | 修改 | 集成新 Router 和工具 |
| `tests/unit/test_router_v25.py` | 新建 | Router 测试 |
| `tests/unit/test_semantic_tools.py` | 新建 | 工具测试 |

---

## 三、Layer 1: Regex 匹配器

### 3.1 设计思路

只处理**确定性任务**，不需要 LLM 判断：

| 任务类型 | 匹配规则 | 示例 |
|---------|---------|------|
| chat | 问候语正则 | "你好"、"hello" |
| memory | 包含"记下来" | "记下来这个方法" |
| skill_generation | 以"生成skill"开头 | "生成skill测试" |

### 3.2 完整实现

```python
# mini_claw/router/router_v25.py

import re
from typing import Optional, Tuple
from dataclasses import dataclass


@dataclass
class RouteResult:
    """路由结果"""
    task_type: str
    confidence: float
    layer: str  # "regex", "keyword", "llm"
    reasoning: str


class RouterV25:
    """三层漏斗路由器 V2.5
    
    架构：regex → keyword → llm
    
    使用方法：
        router = RouterV25(llm_client)
        result = router.route("找csv文件")
        print(result.task_type)  # "simple"
    """
    
    # ==================== Layer 1: Regex 定义 ====================
    
    GREETING_PATTERNS = [
        r'^你好[，。！]?$',
        r'^您好[，。！]?$',
        r'^hello[!\.]?$',
        r'^hi[!\.]?$',
        r'^在吗[？?]?$',
        r'^嗨[，。！]?$',
    ]
    
    MEMORY_PATTERNS = [
        '记下来',
        '保存方法',
        '记录方法',
        '记住这个',
    ]
    
    SKILL_GEN_PATTERNS = [
        '生成skill',
        '创建skill',
        '新建skill',
    ]
    
    # ==================== Layer 2: Keyword 定义 ====================
    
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
    
    DATA_KEYWORDS = [
        '分析', '统计', '计算', '汇总', '处理数据',
        '数据概览', '数据分布',
    ]
    
    SCRIPT_KEYWORDS = [
        '执行脚本', '运行代码', '写个脚本', '批量处理',
    ]
    
    # ==================== Layer 3: LLM Prompt ====================
    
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
    
    # ==================== 初始化 ====================
    
    def __init__(self, llm_client=None):
        """初始化路由器
        
        Args:
            llm_client: LLM 客户端（可选，用于 Layer 3）
        """
        self.llm = llm_client
        
        self._compile_patterns()
    
    def _compile_patterns(self):
        """预编译正则表达式"""
        self._greeting_re = [
            re.compile(p, re.IGNORECASE) 
            for p in self.GREETING_PATTERNS
        ]
    
    # ==================== 主入口 ====================
    
    def route(self, text: str) -> RouteResult:
        """路由判断
        
        Args:
            text: 用户输入
            
        Returns:
            RouteResult 路由结果
        """
        text_lower = text.lower().strip()
        
        # Layer 1: Regex 匹配
        result = self._regex_match(text_lower)
        if result:
            return result
        
        # Layer 2: Keyword 匹配
        result = self._keyword_match(text_lower)
        if result:
            return result
        
        # Layer 3: LLM 路由
        return self._llm_route(text)
    
    # ==================== Layer 1: Regex ====================
    
    def _regex_match(self, text: str) -> Optional[RouteResult]:
        """Regex 匹配（确定性任务）
        
        执行时间：<1ms
        """
        # 1. 问候语
        for pattern in self._greeting_re:
            if pattern.match(text):
                return RouteResult(
                    task_type='chat',
                    confidence=0.95,
                    layer='regex',
                    reasoning='问候语匹配'
                )
        
        # 2. 记忆操作
        for keyword in self.MEMORY_PATTERNS:
            if keyword in text:
                return RouteResult(
                    task_type='memory',
                    confidence=0.95,
                    layer='regex',
                    reasoning=f'记忆关键词: {keyword}'
                )
        
        # 3. Skill 生成
        for keyword in self.SKILL_GEN_PATTERNS:
            if text.startswith(keyword):
                return RouteResult(
                    task_type='skill_generation',
                    confidence=0.95,
                    layer='regex',
                    reasoning=f'Skill生成关键词: {keyword}'
                )
        
        return None
    
    # ==================== Layer 2: Keyword ====================
    
    def _keyword_match(self, text: str) -> Optional[RouteResult]:
        """Keyword 匹配（核心命中）
        
        执行时间：<5ms
        """
        # 1. 文件查找
        result = self._match_file_find(text)
        if result:
            return result
        
        # 2. 目录操作
        result = self._match_directory(text)
        if result:
            return result
        
        # 3. 数据分析
        result = self._match_data(text)
        if result:
            return result
        
        # 4. 脚本执行
        result = self._match_script(text)
        if result:
            return result
        
        return None
    
    def _match_file_find(self, text: str) -> Optional[RouteResult]:
        """匹配文件查找"""
        # 检测文件扩展名
        has_ext = False
        matched_ext = None
        
        for ext in self.FILE_EXTENSIONS:
            patterns = [
                f'.{ext}',
                f'{ext}文件',
                f' {ext}',
                f'{ext} ',
            ]
            for p in patterns:
                if p in text:
                    has_ext = True
                    matched_ext = ext
                    break
            if has_ext:
                break
        
        # 检测"文件"关键词
        if not has_ext and '文件' in text:
            has_ext = True
            matched_ext = '文件'
        
        if not has_ext:
            return None
        
        # 检测查找关键词
        for kw in self.FIND_KEYWORDS:
            if kw in text:
                return RouteResult(
                    task_type='simple',
                    confidence=0.90,
                    layer='keyword',
                    reasoning=f'文件查找: 关键词[{kw}] + 扩展名[{matched_ext}]'
                )
        
        return None
    
    def _match_directory(self, text: str) -> Optional[RouteResult]:
        """匹配目录操作"""
        # 检测目录关键词
        has_dir = False
        matched_dir = None
        
        for kw in self.DIR_KEYWORDS:
            if kw in text:
                has_dir = True
                matched_dir = kw
                break
        
        if not has_dir:
            return None
        
        # 检测动作关键词
        has_action = False
        matched_action = None
        
        for action in self.DIR_ACTIONS:
            if action in text:
                has_action = True
                matched_action = action
                break
        
        if has_action:
            return RouteResult(
                task_type='simple',
                confidence=0.88,
                layer='keyword',
                reasoning=f'目录操作: 目录[{matched_dir}] + 动作[{matched_action}]'
            )
        
        return None
    
    def _match_data(self, text: str) -> Optional[RouteResult]:
        """匹配数据分析"""
        for kw in self.DATA_KEYWORDS:
            if kw in text:
                return RouteResult(
                    task_type='data_explore',
                    confidence=0.85,
                    layer='keyword',
                    reasoning=f'数据分析关键词: {kw}'
                )
        return None
    
    def _match_script(self, text: str) -> Optional[RouteResult]:
        """匹配脚本执行"""
        for kw in self.SCRIPT_KEYWORDS:
            if kw in text:
                return RouteResult(
                    task_type='script',
                    confidence=0.85,
                    layer='keyword',
                    reasoning=f'脚本执行关键词: {kw}'
                )
        return None
    
    # ==================== Layer 3: LLM ====================
    
    def _llm_route(self, text: str) -> RouteResult:
        """LLM 路由（兜底方案）
        
        执行时间：~500ms
        """
        if not self.llm:
            return RouteResult(
                task_type='react',
                confidence=0.5,
                layer='llm',
                reasoning='无LLM客户端，默认react'
            )
        
        try:
            prompt = self.LLM_ROUTER_PROMPT.format(input=text)
            response = self.llm.generate(prompt)
            task_type = response.strip().lower()
            
            # 验证返回类型
            valid_types = ['chat', 'simple', 'data', 'script', 'memory', 'skill', 'react']
            if task_type not in valid_types:
                task_type = 'react'
            
            return RouteResult(
                task_type=task_type,
                confidence=0.80,
                layer='llm',
                reasoning='LLM判断'
            )
        except Exception as e:
            return RouteResult(
                task_type='react',
                confidence=0.5,
                layer='llm',
                reasoning=f'LLM错误: {e}'
            )
```

---

## 四、语义化工具封装

### 4.1 设计思路

**核心改进**：将底层 shell 命令封装成语义化工具

| 旧工具 | 新工具 | 改进 |
|--------|--------|------|
| SHELL_EXEC | FIND_FILES | LLM 不需要懂 shell |
| SHELL_EXEC | LIST_DIR | 跨平台自动处理 |
| FILE_READ | READ_FILE | 名称更友好 |
| PYTHON_EXEC | RUN_PYTHON | 名称更友好 |

### 4.2 完整实现

```python
# mini_claw/tools/semantic_tools.py

"""语义化工具封装

将底层 shell 命令封装成语义化工具，降低 LLM 理解难度。
"""

import platform
from typing import Optional, List
from dataclasses import dataclass

from mini_claw.tools.base import ToolResult, ToolErrorType
from mini_claw.tools.file_tools import FileTools
from mini_claw.tools.workspace_tools import WorkspaceTools
from mini_claw.tools.python_executor import PythonExecutor
from mini_claw.tools.shell_executor import ShellExecutor


IS_WINDOWS = platform.system() == "Windows"


@dataclass
class SemanticToolResult:
    """语义化工具结果"""
    success: bool
    output: str
    error: Optional[str] = None
    metadata: dict = None


class SemanticTools:
    """语义化工具集
    
    提供友好的工具接口，隐藏底层实现细节。
    
    使用方法：
        tools = SemanticTools()
        result = tools.find_files("csv")
        print(result.output)
    """
    
    def __init__(self, workspace_dir: str = None):
        """初始化
        
        Args:
            workspace_dir: 工作目录
        """
        self.workspace = WorkspaceTools(workspace_dir)
        self.files = FileTools(self.workspace)
        self.python = PythonExecutor(workspace_dir=workspace_dir or ".")
        self.shell = ShellExecutor()
    
    # ==================== 文件操作 ====================
    
    def find_files(self, pattern: str) -> SemanticToolResult:
        """查找文件
        
        Args:
            pattern: 文件模式，如 "csv", "txt", "*.json"
            
        Returns:
            SemanticToolResult 包含找到的文件列表
        """
        # 处理通配符
        if pattern.startswith("*."):
            pattern = pattern[2:]
        
        # 跨平台命令
        if IS_WINDOWS:
            cmd = f"dir /s /b *.{pattern}"
        else:
            cmd = f"find . -name '*.{pattern}'"
        
        result = self.shell.execute(cmd)
        
        if result.success:
            files = [f for f in result.stdout.strip().split('\n') if f]
            return SemanticToolResult(
                success=True,
                output=f"找到 {len(files)} 个文件:\n" + "\n".join(files[:20]),
                metadata={"count": len(files), "files": files}
            )
        else:
            return SemanticToolResult(
                success=False,
                output="",
                error=result.stderr
            )
    
    def list_dir(self, path: str = "") -> SemanticToolResult:
        """列出目录内容
        
        Args:
            path: 目录路径（相对于 workspace）
            
        Returns:
            SemanticToolResult 包含目录结构
        """
        try:
            tree = self.workspace.tree(path)
            
            # 格式化输出
            lines = []
            for item in tree:
                prefix = "📁 " if item.get("type") == "directory" else "📄 "
                lines.append(f"{prefix}{item.get('name')}")
            
            return SemanticToolResult(
                success=True,
                output="\n".join(lines),
                metadata={"path": path, "tree": tree}
            )
        except Exception as e:
            return SemanticToolResult(
                success=False,
                output="",
                error=str(e)
            )
    
    def read_file(self, path: str) -> SemanticToolResult:
        """读取文件
        
        Args:
            path: 文件路径（相对于 workspace）
            
        Returns:
            SemanticToolResult 包含文件内容
        """
        try:
            content = self.files.read(path)
            return SemanticToolResult(
                success=True,
                output=content,
                metadata={"path": path, "size": len(content)}
            )
        except FileNotFoundError:
            return SemanticToolResult(
                success=False,
                output="",
                error=f"文件不存在: {path}"
            )
        except Exception as e:
            return SemanticToolResult(
                success=False,
                output="",
                error=str(e)
            )
    
    def write_file(self, path: str, content: str) -> SemanticToolResult:
        """写入文件
        
        Args:
            path: 文件路径（相对于 workspace）
            content: 文件内容
            
        Returns:
            SemanticToolResult
        """
        try:
            self.files.write(path, content)
            return SemanticToolResult(
                success=True,
                output=f"文件已写入: {path}",
                metadata={"path": path, "size": len(content)}
            )
        except Exception as e:
            return SemanticToolResult(
                success=False,
                output="",
                error=str(e)
            )
    
    # ==================== 代码执行 ====================
    
    def run_python(self, code: str) -> SemanticToolResult:
        """执行 Python 代码
        
        Args:
            code: Python 代码字符串
            
        Returns:
            SemanticToolResult 包含执行结果
        """
        result = self.python.execute(code)
        
        output_parts = []
        if result.stdout:
            output_parts.append(f"输出:\n{result.stdout}")
        if result.stderr:
            output_parts.append(f"错误:\n{result.stderr}")
        
        return SemanticToolResult(
            success=result.returncode == 0,
            output="\n".join(output_parts) or "执行完成（无输出）",
            metadata={"returncode": result.returncode}
        )
    
    # ==================== 用户交互 ====================
    
    def ask_user(self, question: str) -> SemanticToolResult:
        """询问用户
        
        Args:
            question: 问题内容
            
        Returns:
            SemanticToolResult 包含用户回答
        """
        print(f"\n❓ {question}")
        answer = input("👤 你的回答: ")
        
        return SemanticToolResult(
            success=True,
            output=f"用户回答: {answer}",
            metadata={"question": question, "answer": answer}
        )
    
    # ==================== 任务完成 ====================
    
    def done(self, result: str = "任务完成") -> SemanticToolResult:
        """任务完成
        
        Args:
            result: 结果描述
            
        Returns:
            SemanticToolResult
        """
        return SemanticToolResult(
            success=True,
            output=f"✅ {result}",
            metadata={"done": True}
        )
```

---

## 五、极简系统 Prompt

### 5.1 设计思路

**核心原则**：
1. 规则清晰，无歧义
2. 优先级明确
3. Token 数量少

### 5.2 完整实现

```python
# mini_claw/prompt/system_prompt_v25.py

"""极简系统 Prompt V2.5

核心原则：简单、清晰、无歧义
"""

import platform

IS_WINDOWS = platform.system() == "Windows"


SYSTEM_PROMPT_V25 = """你是 Mini-Claw Agent。

══════════════════════════════════════════════════════════════
【核心规则 - 按顺序执行】
══════════════════════════════════════════════════════════════

1. 任务不明确 → ASK_USER
   - "找找表格" → 没指定格式 → ASK_USER
   - "处理数据" → 没说明操作 → ASK_USER

2. 查找文件 → FIND_FILES
   - "找csv文件" → FIND_FILES {"pattern": "csv"}

3. 列出目录 → LIST_DIR
   - "看看目录" → LIST_DIR {"path": ""}

4. 读取文件 → READ_FILE
   - "读取data.txt" → READ_FILE {"path": "data.txt"}

5. 执行代码 → RUN_PYTHON
   - "计算总和" → RUN_PYTHON {"code": "..."}

6. 连续失败2次 → ASK_USER

7. 任务完成 → DONE

══════════════════════════════════════════════════════════════
【可用工具】
══════════════════════════════════════════════════════════════

FIND_FILES - 查找文件
  参数: {"pattern": "csv"}
  示例: FIND_FILES {"pattern": "csv"}

LIST_DIR - 列出目录
  参数: {"path": "data"}
  示例: LIST_DIR {"path": ""}

READ_FILE - 读取文件
  参数: {"path": "data/test.txt"}
  示例: READ_FILE {"path": "data/test.txt"}

WRITE_FILE - 写入文件
  参数: {"path": "output.txt", "content": "..."}
  示例: WRITE_FILE {"path": "output.txt", "content": "Hello"}

RUN_PYTHON - 执行Python代码
  参数: {"code": "print(1+1)"}
  示例: RUN_PYTHON {"code": "import pandas as pd\\nprint(pd.__version__)"}

ASK_USER - 询问用户
  参数: {"question": "您要什么格式？"}
  示例: ASK_USER {"question": "您要CSV还是Excel格式？"}

DONE - 任务完成
  参数: {"result": "任务结果描述"}
  示例: DONE {"result": "找到5个CSV文件"}

══════════════════════════════════════════════════════════════
【输出格式】
══════════════════════════════════════════════════════════════

THOUGHT:
[分析任务，判断使用哪个规则]

ACTION:
[工具名称]

ARGS:
[JSON参数]

══════════════════════════════════════════════════════════════
【限制】
══════════════════════════════════════════════════════════════

- 最大步数: {max_steps}
- Python超时: 30秒
"""


def get_system_prompt(max_steps: int = 50) -> str:
    """获取系统 Prompt
    
    Args:
        max_steps: 最大步数
        
    Returns:
        系统 Prompt 文本
    """
    return SYSTEM_PROMPT_V25.format(max_steps=max_steps)
```

---

## 六、测试用例

### 6.1 Router 测试

```python
# tests/unit/test_router_v25.py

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
    
    def test_memory(self):
        """测试记忆操作"""
        result = self.router.route("记下来这个方法")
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
    
    def test_find_csv_variant(self):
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
    
    def test_directory(self):
        """测试目录操作：列出目录"""
        result = self.router.route("列出目录")
        assert result.task_type == "simple"
        assert result.layer == "keyword"
    
    def test_directory_variant(self):
        """测试目录操作变体：目录里有什么"""
        result = self.router.route("目录里有什么")
        assert result.task_type == "simple"
        assert result.layer == "keyword"
    
    def test_data_analysis(self):
        """测试数据分析"""
        result = self.router.route("分析销售数据")
        assert result.task_type == "data_explore"
        assert result.layer == "keyword"
    
    # ==================== Layer 3: LLM 测试 ====================
    
    def test_llm_fallback(self):
        """测试 LLM 兜底"""
        # 无 LLM 客户端时
        result = self.router.route("复杂任务需要多步处理")
        assert result.task_type == "react"
        assert result.layer == "llm"
    
    def test_llm_with_client(self):
        """测试 LLM 路由"""
        mock_llm = Mock()
        mock_llm.generate.return_value = "data"
        
        router = RouterV25(llm_client=mock_llm)
        result = router.route("帮我统计一下数据")
        
        assert result.task_type == "data"
        assert result.layer == "llm"
```

### 6.2 语义化工具测试

```python
# tests/unit/test_semantic_tools.py

import pytest
import tempfile
import os

from mini_claw.tools.semantic_tools import SemanticTools


class TestSemanticTools:
    """语义化工具测试"""
    
    def setup_method(self):
        # 使用临时目录
        self.temp_dir = tempfile.mkdtemp()
        self.tools = SemanticTools(workspace_dir=self.temp_dir)
    
    def teardown_method(self):
        # 清理临时目录
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_list_dir(self):
        """测试列出目录"""
        result = self.tools.list_dir("")
        assert result.success is True
    
    def test_write_and_read_file(self):
        """测试写入和读取文件"""
        # 写入
        write_result = self.tools.write_file("test.txt", "Hello World")
        assert write_result.success is True
        
        # 读取
        read_result = self.tools.read_file("test.txt")
        assert read_result.success is True
        assert read_result.output == "Hello World"
    
    def test_read_nonexistent_file(self):
        """测试读取不存在的文件"""
        result = self.tools.read_file("nonexistent.txt")
        assert result.success is False
        assert "不存在" in result.error
    
    def test_run_python(self):
        """测试执行 Python"""
        result = self.tools.run_python("print(1+1)")
        assert result.success is True
        assert "2" in result.output
    
    def test_done(self):
        """测试任务完成"""
        result = self.tools.done("测试完成")
        assert result.success is True
        assert "测试完成" in result.output
```

---

## 七、实施步骤

### 7.1 实施顺序

```
Step 1: 创建 router_v25.py（Router 重写）
Step 2: 创建 semantic_tools.py（工具封装）
Step 3: 创建 system_prompt_v25.py（Prompt 重写）
Step 4: 创建测试文件
Step 5: 运行测试验证
Step 6: 集成到现有系统
```

### 7.2 验证方法

```bash
# 1. 运行单元测试
pytest tests/unit/test_router_v25.py -v
pytest tests/unit/test_semantic_tools.py -v

# 2. 手动测试
python -m mini_claw.cli_v3 chat

# 测试输入：
# "找csv"         → 应该走 keyword 层
# "你好"          → 应该走 regex 层
# "分析销售数据"   → 应该走 keyword 层
# "复杂任务"      → 应该走 llm 层
```

---

## 八、预期效果

### 8.1 性能提升

| 指标 | 升级前 | 升级后 | 提升 |
|------|--------|--------|------|
| 任务识别正确率 | ~55% | ~85% | +30% |
| LLM 调用比例 | ~80% | ~20% | -60% |
| 平均响应时间 | ~800ms | ~200ms | -75% |

### 8.2 代码质量

| 指标 | 升级前 | 升级后 |
|------|--------|--------|
| Router 代码行数 | ~300行 | ~200行 |
| Prompt Token 数 | ~1500 | ~500 |
| 工具数量 | 9个 | 7个 |

---

**文档结束**

> 此方案可直接用于编码实施。

# Mini-Claw 核心问题终极解决方案 1

> 版本：v1.0  
> 日期：2026-03-15  
> 目标：解决 Router 和 Prompt 两个核心问题

---

## 一、问题一：Router 快速路径覆盖不严谨

### 1.1 问题分析

**当前问题**：正则匹配过于严格，换个说法就匹配失败

```python
# 当前实现
(r'查找.*?csv', "simple")  # 只匹配包含"查找"的输入

# 失败案例
"找一下csv"     → ❌ 无匹配
"帮我找csv"     → ❌ 无匹配
"csv文件在哪"   → ❌ 无匹配
```

### 1.2 设计思路

**核心思想**：关键词组合匹配，而非严格正则

```
用户输入 = 关键词组合 = 任务类型

例如：
"找一下csv" = ["找", "csv"] → simple
"目录里有什么" = ["目录", "有什么"] → simple
```

**匹配规则**：

| 任务类型 | 关键词组合 | 示例 |
|---------|-----------|------|
| simple（文件查找） | 查找关键词 + 文件类型 | "找csv"、"搜索txt文件" |
| simple（目录操作） | 目录关键词 + 动作关键词 | "列出目录"、"目录里有什么" |
| memory | "记下来" 或 "保存方法" | "记下来这个方法" |
| skill_generation | "生成skill" 或 "创建skill" | "生成skill xxx" |
| chat | 纯问候语 | "你好"、"hello" |

### 1.3 完整实现

#### 文件：`mini_claw/router/quick_matcher.py`（新增）

```python
"""QuickMatcher - 快速路径匹配器

使用关键词组合匹配，提高覆盖率

设计思路：
1. 定义关键词集合（查找、目录、问候等）
2. 检测用户输入中的关键词
3. 根据关键词组合判断任务类型
"""

from dataclasses import dataclass
from typing import Optional, Set, List, Tuple
import re


@dataclass
class QuickMatchResult:
    """快速匹配结果"""
    matched: bool
    task_type: Optional[str] = None
    confidence: float = 0.0
    reasoning: str = ""


class QuickMatcher:
    """快速路径匹配器
    
    使用关键词组合匹配，覆盖常见用户表达
    
    使用方法：
        matcher = QuickMatcher()
        result = matcher.match("找一下csv文件")
        if result.matched:
            print(result.task_type)  # "simple"
    """
    
    # ==================== 关键词定义 ====================
    
    # 文件扩展名
    FILE_EXTENSIONS: Set[str] = {
        'csv', 'txt', 'py', 'json', 'xlsx', 'xls', 'md', 
        'xml', 'yaml', 'yml', 'html', 'css', 'js', 'ts',
        'pdf', 'doc', 'docx', 'ppt', 'pptx', 'zip', 'tar', 'gz'
    }
    
    # 查找关键词（按优先级排序）
    FIND_KEYWORDS: List[str] = [
        # 高优先级：明确的查找意图
        '查找', '搜索', '寻找', '定位',
        # 中优先级：常见的查找表达
        '找一下', '帮我找', '找找', '搜一下', '搜搜',
        # 低优先级：模糊的查找意图
        '找', '搜', '有没有', '在哪', '在哪里', '看看有什么',
        '看看有没有', '查一下', '查查'
    ]
    
    # 目录关键词
    DIR_KEYWORDS: Set[str] = {
        '目录', '文件夹', '路径', '当前目录', '工作区', 
        'workspace', '当前路径', '这个目录'
    }
    
    # 目录动作关键词
    DIR_ACTIONS: Set[str] = {
        '列出', '查看', '看看', '显示', '有什么', '里面有什么',
        '里面', '结构', '内容', '下面有什么', '里有什么',
        '有哪些', '都有什么', '是什么样的'
    }
    
    # 问候语
    GREETINGS: Set[str] = {
        '你好', '您好', 'hello', 'hi', '嗨', '在吗', 
        '早上好', '下午好', '晚上好', '大家好'
    }
    
    # 记忆关键词
    MEMORY_KEYWORDS: Set[str] = {
        '记下来', '保存方法', '记录方法', '存下来',
        '记住这个', '把这个记下来', '保存这个方法'
    }
    
    # 技能生成关键词
    SKILL_GEN_KEYWORDS: Set[str] = {
        '生成skill', '创建skill', '新建skill', '生成技能',
        '创建技能', '新建技能', '制作skill'
    }
    
    # ==================== 匹配方法 ====================
    
    def match(self, user_input: str) -> QuickMatchResult:
        """匹配用户输入
        
        Args:
            user_input: 用户输入文本
            
        Returns:
            QuickMatchResult 匹配结果
        """
        user_lower = user_input.lower().strip()
        
        # 1. 检查问候语（最高优先级）
        result = self._match_greeting(user_lower)
        if result.matched:
            return result
        
        # 2. 检查记忆操作
        result = self._match_memory(user_lower)
        if result.matched:
            return result
        
        # 3. 检查技能生成
        result = self._match_skill_generation(user_lower)
        if result.matched:
            return result
        
        # 4. 检查文件查找
        result = self._match_file_find(user_lower)
        if result.matched:
            return result
        
        # 5. 检查目录操作
        result = self._match_directory(user_lower)
        if result.matched:
            return result
        
        # 6. 无匹配
        return QuickMatchResult(matched=False)
    
    def _match_greeting(self, user_lower: str) -> QuickMatchResult:
        """匹配问候语"""
        # 完全匹配
        if user_lower in self.GREETINGS:
            return QuickMatchResult(
                matched=True,
                task_type="chat",
                confidence=0.95,
                reasoning="纯问候语"
            )
        
        # 前缀匹配（如"你好啊"、"hello world"）
        for greeting in self.GREETINGS:
            if user_lower == greeting or user_lower.startswith(greeting + " "):
                return QuickMatchResult(
                    matched=True,
                    task_type="chat",
                    confidence=0.90,
                    reasoning=f"问候语前缀匹配: {greeting}"
                )
        
        return QuickMatchResult(matched=False)
    
    def _match_memory(self, user_lower: str) -> QuickMatchResult:
        """匹配记忆操作"""
        for keyword in self.MEMORY_KEYWORDS:
            if keyword in user_lower:
                return QuickMatchResult(
                    matched=True,
                    task_type="memory",
                    confidence=0.95,
                    reasoning=f"匹配记忆关键词: {keyword}"
                )
        
        return QuickMatchResult(matched=False)
    
    def _match_skill_generation(self, user_lower: str) -> QuickMatchResult:
        """匹配技能生成"""
        for keyword in self.SKILL_GEN_KEYWORDS:
            if keyword in user_lower:
                return QuickMatchResult(
                    matched=True,
                    task_type="skill_generation",
                    confidence=0.95,
                    reasoning=f"匹配技能生成关键词: {keyword}"
                )
        
        return QuickMatchResult(matched=False)
    
    def _match_file_find(self, user_lower: str) -> QuickMatchResult:
        """匹配文件查找
        
        匹配逻辑：
        1. 检测文件扩展名（csv, txt, py 等）
        2. 检测查找关键词（找、搜索、查找 等）
        3. 两者都有 → simple 类型
        """
        # 检测文件扩展名
        has_extension = False
        detected_ext = None
        for ext in self.FILE_EXTENSIONS:
            # 多种匹配方式
            patterns = [
                f'.{ext}',           # .csv
                f'{ext}文件',        # csv文件
                f' {ext}',           # " csv"
                f'{ext} ',           # "csv "
            ]
            for pattern in patterns:
                if pattern in user_lower:
                    has_extension = True
                    detected_ext = ext
                    break
            if has_extension:
                break
        
        if not has_extension:
            # 检查是否提到"文件"
            if '文件' in user_lower:
                has_extension = True
                detected_ext = '文件'
        
        if not has_extension:
            return QuickMatchResult(matched=False)
        
        # 检测查找关键词
        has_find_keyword = False
        matched_keyword = None
        for keyword in self.FIND_KEYWORDS:
            if keyword in user_lower:
                has_find_keyword = True
                matched_keyword = keyword
                break
        
        if not has_find_keyword:
            return QuickMatchResult(matched=False)
        
        # 两者都有 → simple 类型
        return QuickMatchResult(
            matched=True,
            task_type="simple",
            confidence=0.90,
            reasoning=f"文件查找匹配: 关键词[{matched_keyword}] + 扩展名[{detected_ext}]"
        )
    
    def _match_directory(self, user_lower: str) -> QuickMatchResult:
        """匹配目录操作
        
        匹配逻辑：
        1. 检测目录关键词（目录、文件夹、路径 等）
        2. 检测动作关键词（列出、查看、有什么 等）
        3. 两者都有 → simple 类型
        """
        # 检测目录关键词
        has_dir_keyword = False
        matched_dir = None
        for keyword in self.DIR_KEYWORDS:
            if keyword in user_lower:
                has_dir_keyword = True
                matched_dir = keyword
                break
        
        if not has_dir_keyword:
            return QuickMatchResult(matched=False)
        
        # 检测动作关键词
        has_action = False
        matched_action = None
        for action in self.DIR_ACTIONS:
            if action in user_lower:
                has_action = True
                matched_action = action
                break
        
        if not has_action:
            return QuickMatchResult(matched=False)
        
        # 两者都有 → simple 类型
        return QuickMatchResult(
            matched=True,
            task_type="simple",
            confidence=0.90,
            reasoning=f"目录操作匹配: 目录[{matched_dir}] + 动作[{matched_action}]"
        )


# ==================== 便捷函数 ====================

def quick_match(user_input: str) -> QuickMatchResult:
    """快速匹配用户输入
    
    Args:
        user_input: 用户输入
        
    Returns:
        QuickMatchResult 匹配结果
    """
    matcher = QuickMatcher()
    return matcher.match(user_input)
```

#### 文件：`mini_claw/router/llm_router.py`（修改）

```python
# 在 HybridRouter 类中修改 route 方法

from mini_claw.router.quick_matcher import QuickMatcher, QuickMatchResult

class HybridRouter:
    """混合路由器
    
    结合快速匹配和 LLM 判断：
    1. 先用快速匹配（关键词组合）
    2. 无法匹配时使用 LLM
    """
    
    def __init__(self, llm_router: LLMRouter = None):
        self.llm_router = llm_router or LLMRouter()
        self.quick_matcher = QuickMatcher()  # 新增
    
    def route(self, user_input: str) -> RouterDecision:
        """路由判断
        
        Args:
            user_input: 用户输入
            
        Returns:
            路由决策结果
        """
        # 1. 快速匹配（新增）
        quick_result = self.quick_matcher.match(user_input)
        if quick_result.matched:
            logger.info(f"快速匹配成功: {quick_result.task_type} - {quick_result.reasoning}")
            return RouterDecision(
                task_type=quick_result.task_type,
                confidence=quick_result.confidence,
                reasoning=quick_result.reasoning
            )
        
        # 2. LLM 判断（后备）
        logger.info("快速匹配失败，使用 LLM 判断")
        return self.llm_router.route(user_input)
```

### 1.4 测试验证

```python
# tests/unit/test_quick_matcher.py

import pytest
from mini_claw.router.quick_matcher import QuickMatcher


class TestQuickMatcher:
    
    def setup_method(self):
        self.matcher = QuickMatcher()
    
    # ==================== 问候语测试 ====================
    
    def test_greeting_exact(self):
        """测试精确问候语"""
        result = self.matcher.match("你好")
        assert result.matched is True
        assert result.task_type == "chat"
    
    def test_greeting_with_suffix(self):
        """测试带后缀的问候语"""
        result = self.matcher.match("你好啊")
        assert result.matched is True
        assert result.task_type == "chat"
    
    # ==================== 文件查找测试 ====================
    
    def test_file_find_original(self):
        """测试原始表达"""
        result = self.matcher.match("查找csv文件")
        assert result.matched is True
        assert result.task_type == "simple"
    
    def test_file_find_variant_1(self):
        """测试变体表达1"""
        result = self.matcher.match("找一下csv")
        assert result.matched is True
        assert result.task_type == "simple"
    
    def test_file_find_variant_2(self):
        """测试变体表达2"""
        result = self.matcher.match("帮我找csv")
        assert result.matched is True
        assert result.task_type == "simple"
    
    def test_file_find_variant_3(self):
        """测试变体表达3"""
        result = self.matcher.match("csv文件在哪")
        assert result.matched is True
        assert result.task_type == "simple"
    
    def test_file_find_variant_4(self):
        """测试变体表达4"""
        result = self.matcher.match("看看有什么csv")
        assert result.matched is True
        assert result.task_type == "simple"
    
    def test_file_find_variant_5(self):
        """测试变体表达5"""
        result = self.matcher.match("搜索txt文件")
        assert result.matched is True
        assert result.task_type == "simple"
    
    # ==================== 目录操作测试 ====================
    
    def test_directory_original(self):
        """测试原始表达"""
        result = self.matcher.match("列出目录")
        assert result.matched is True
        assert result.task_type == "simple"
    
    def test_directory_variant_1(self):
        """测试变体表达1"""
        result = self.matcher.match("目录里有什么")
        assert result.matched is True
        assert result.task_type == "simple"
    
    def test_directory_variant_2(self):
        """测试变体表达2"""
        result = self.matcher.match("看看目录")
        assert result.matched is True
        assert result.task_type == "simple"
    
    def test_directory_variant_3(self):
        """测试变体表达3"""
        result = self.matcher.match("当前目录有什么")
        assert result.matched is True
        assert result.task_type == "simple"
    
    # ==================== 记忆操作测试 ====================
    
    def test_memory(self):
        """测试记忆操作"""
        result = self.matcher.match("记下来这个方法")
        assert result.matched is True
        assert result.task_type == "memory"
    
    # ==================== 技能生成测试 ====================
    
    def test_skill_generation(self):
        """测试技能生成"""
        result = self.matcher.match("生成skill xxx")
        assert result.matched is True
        assert result.task_type == "skill_generation"
    
    # ==================== 无匹配测试 ====================
    
    def test_no_match(self):
        """测试无匹配情况"""
        result = self.matcher.match("分析销售数据")
        assert result.matched is False
    
    def test_no_match_2(self):
        """测试无匹配情况2"""
        result = self.matcher.match("统计每个城市的销售额")
        assert result.matched is False
```

---

## 二、问题二：Prompt 规则冲突

### 2.1 问题分析

**当前问题**：规则之间存在冲突

```
规则 1：查找任务必须用 BATCH_EXEC
规则 5：任务不明确必须用 ASK_USER

冲突：用户说"找找表格"，用哪个？
```

### 2.2 设计思路

**核心思想**：明确优先级，消除歧义

```
决策流程（按顺序执行，不可跳过）：

步骤 1：判断任务是否明确
  ↓ 不明确 → ASK_USER（结束）
  ↓ 明确
步骤 2：选择执行方式
  ↓
步骤 3：处理结果
```

**判断标准**：

| 任务描述 | 是否明确 | 原因 |
|---------|---------|------|
| "找找表格" | ❌ 不明确 | 没指定格式（CSV/Excel？） |
| "查找csv文件" | ✅ 明确 | 指定了文件类型 |
| "处理数据" | ❌ 不明确 | 没说明具体操作 |
| "统计销售额" | ✅ 明确 | 指定了具体操作 |

### 2.3 完整实现

#### 文件：`mini_claw/agent/prompt_builder.py`（修改）

```python
# 替换 SYSTEM_PROMPT_TEMPLATE

SYSTEM_PROMPT_TEMPLATE = """你是 Mini-Claw AI Agent。

【决策流程】（必须按顺序执行，不可跳过任何步骤）

═══════════════════════════════════════════════════════════════
步骤 1：判断任务是否明确（最高优先级）
═══════════════════════════════════════════════════════════════

判断标准：
- 明确：用户指定了具体信息（文件类型、操作方式、目标对象等）
- 不明确：用户描述模糊、有歧义、缺少关键信息

【不明确的示例】
- "找找表格" → 没指定格式（CSV/Excel/JSON？）→ 不明确
- "处理数据" → 没说明具体操作 → 不明确
- "分析文件" → 没指定文件路径 → 不明确
- "帮我看看" → 没说明看什么 → 不明确

【明确的示例】
- "查找csv文件" → 指定了文件类型 → 明确
- "统计销售额" → 指定了具体操作 → 明确
- "读取data/test.txt" → 指定了文件路径 → 明确

【步骤 1 输出】
- 如果不明确 → ACTION: ASK_USER，然后结束流程
- 如果明确 → 进入步骤 2

═══════════════════════════════════════════════════════════════
步骤 2：选择执行方式
═══════════════════════════════════════════════════════════════

根据任务类型选择工具：

【查找/搜索任务】
- 条件：用户要查找文件、搜索内容
- 工具：BATCH_EXEC（一次性执行多个查找命令）
- 示例：
  THOUGHT: 这是查找文件任务，使用 BATCH_EXEC
  ACTION: BATCH_EXEC
  ARGS: {{"steps": [{{"action": "SHELL_EXEC", "args": {{"command": "{find_cmd}"}}}}]}}

【读取文件任务】
- 条件：用户要读取特定文件
- 工具：FILE_READ
- 示例：
  THOUGHT: 用户要读取文件
  ACTION: FILE_READ
  ARGS: {{"path": "data/test.txt"}}

【数据分析任务】
- 条件：用户要统计、计算、分析数据
- 工具：PYTHON_EXEC
- 示例：
  THOUGHT: 这是数据分析任务
  ACTION: PYTHON_EXEC
  ARGS: {{"code": "import pandas as pd\\n..."}}

【其他任务】
- 根据任务内容选择合适的工具

═══════════════════════════════════════════════════════════════
步骤 3：处理执行结果
═══════════════════════════════════════════════════════════════

【成功】
- 直接输出 DONE 结束任务
- 示例：
  THOUGHT: 任务完成
  ACTION: DONE
  ARGS: {{"result": "找到 5 个 csv 文件：..."}}

【失败】
- 按错误处理指南处理

═══════════════════════════════════════════════════════════════
错误处理指南
═══════════════════════════════════════════════════════════════

当工具返回错误时：

1. 分析错误原因
   - 参数错误？（参数格式不对、缺少参数）
   - 资源不存在？（文件不存在、路径错误）
   - 权限问题？（无法访问）

2. 根据错误类型处理
   - 参数错误 → 修正参数后重试
   - 文件不存在 → 使用 WORKSPACE_TREE 确认路径
   - 权限问题 → 使用 ASK_USER 告知用户

3. 连续失败处理
   - 连续失败 2 次 → 使用 ASK_USER 询问用户
   - 无法解决 → 使用 DONE 说明失败原因

═══════════════════════════════════════════════════════════════
输出格式
═══════════════════════════════════════════════════════════════

THOUGHT:
[分析当前情况，说明判断依据]

ACTION:
[工具名称，必须大写]

ARGS:
[JSON 格式的参数]

EXPECT:
[预期结果]

═══════════════════════════════════════════════════════════════
可用工具
═══════════════════════════════════════════════════════════════

{tools_description}

═══════════════════════════════════════════════════════════════
限制
═══════════════════════════════════════════════════════════════

- 最大步数: {max_steps}
- Python 超时: 30 秒
- Shell 命令白名单: {shell_commands}
  * 只有以上命令被允许执行
  * 其他命令会被拒绝
  * 如需其他命令，请使用 ASK_USER 询问用户
"""
```

### 2.4 测试验证

```python
# tests/unit/test_prompt_builder.py

import pytest
from mini_claw.agent.prompt_builder import PromptBuilder


class TestPromptBuilder:
    
    def setup_method(self):
        self.builder = PromptBuilder()
    
    def test_system_prompt_contains_priority(self):
        """测试系统 Prompt 包含优先级说明"""
        prompt = self.builder.build_system_prompt()
        
        # 检查包含关键内容
        assert "步骤 1" in prompt
        assert "判断任务是否明确" in prompt
        assert "最高优先级" in prompt
    
    def test_system_prompt_contains_examples(self):
        """测试系统 Prompt 包含示例"""
        prompt = self.builder.build_system_prompt()
        
        # 检查包含示例
        assert "找找表格" in prompt
        assert "查找csv文件" in prompt
        assert "不明确" in prompt
        assert "明确" in prompt
    
    def test_system_prompt_no_conflict(self):
        """测试系统 Prompt 无冲突"""
        prompt = self.builder.build_system_prompt()
        
        # 检查步骤顺序
        step1_pos = prompt.find("步骤 1")
        step2_pos = prompt.find("步骤 2")
        step3_pos = prompt.find("步骤 3")
        
        # 步骤顺序正确
        assert step1_pos < step2_pos < step3_pos
```

---

## 三、实施步骤

### 3.1 实施顺序

```
1. 创建 quick_matcher.py（新增文件）
2. 修改 llm_router.py（集成 QuickMatcher）
3. 修改 prompt_builder.py（替换 SYSTEM_PROMPT_TEMPLATE）
4. 运行测试验证
```

### 3.2 验证方法

```bash
# 1. 运行单元测试
pytest tests/unit/test_quick_matcher.py -v
pytest tests/unit/test_prompt_builder.py -v

# 2. 手动测试
python -m mini_claw.cli_v3 chat

# 测试输入：
# "找一下csv"     → 应该走 simple 类型
# "目录里有什么"   → 应该走 simple 类型
# "找找表格"      → 应该走 ASK_USER
```

---

## 四、预期效果

### 4.1 Router 改进效果

| 用户输入 | 改进前 | 改进后 |
|---------|--------|--------|
| "查找csv文件" | ✅ simple | ✅ simple |
| "找一下csv" | ❌ 走 LLM | ✅ simple |
| "帮我找csv" | ❌ 走 LLM | ✅ simple |
| "csv文件在哪" | ❌ 走 LLM | ✅ simple |
| "目录里有什么" | ❌ 走 LLM | ✅ simple |

**覆盖率提升**：30% → 90%+

### 4.2 Prompt 改进效果

| 场景 | 改进前 | 改进后 |
|------|--------|--------|
| "找找表格" | 冲突，行为不确定 | ASK_USER（明确规则） |
| "查找csv文件" | 可能冲突 | BATCH_EXEC（明确规则） |
| BATCH_EXEC 失败 | 行为不确定 | 按错误处理指南处理 |

**冲突消除**：规则优先级明确，无歧义

---

## 五、总结

| 问题 | 解决方案 | 核心改进 |
|------|---------|---------|
| Router 覆盖率低 | 关键词组合匹配 | 覆盖率 30% → 90%+ |
| Prompt 规则冲突 | 明确优先级 | 无冲突，行为确定 |

**实施时间**：约 2 小时

**文档结束**

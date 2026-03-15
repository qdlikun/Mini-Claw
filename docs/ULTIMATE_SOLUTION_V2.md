# Mini-Claw 核心问题终极解决方案 V2

> 版本：v2.0
> 日期：2026-03-15
> 状态：待实施

---

## 一、问题概述

| 问题 | 根因 | 影响 |
|------|------|------|
| 快速路径覆盖不严谨 | 严格正则匹配，缺乏语义理解 | 用户换个说法就失败 |
| Prompt 规则冲突 | 规则优先级不明确，条件判断有歧义 | LLM 理解错误，执行失败 |

---

## 二、问题一：混合路由策略 V2

### 2.1 设计理念

**三层漏斗模型**：

```
用户输入
    ↓
┌─────────────────────────────────────┐
│ Layer 1: 关键词组合匹配（0 成本）     │
│ 匹配成功 → 返回结果                   │
│ 匹配失败 ↓                           │
├─────────────────────────────────────┤
│ Layer 2: 语义相似度匹配（低成本）     │
│ 置信度 > 0.8 → 返回结果               │
│ 置信度 ≤ 0.8 ↓                       │
├─────────────────────────────────────┤
│ Layer 3: LLM 分类（高准确率）         │
│ 返回结果                             │
└─────────────────────────────────────┘
```

### 2.2 核心数据结构

```python
# 文件扩展名配置
FILE_EXTENSIONS = [
    'csv', 'txt', 'py', 'json', 'xlsx', 'xls', 
    'md', 'xml', 'yaml', 'yml', 'log', 'ini'
]

# 查找关键词（语义分组）
FIND_KEYWORDS = {
    'direct': ['查找', '搜索', '找', '搜', '寻找', '定位'],
    'polite': ['帮我找', '请找', '能不能找', '可以找'],
    'casual': ['找一下', '看看', '有没有', '在哪', '在哪里'],
    'explore': ['看看有什么', '里面有什么', '都有什么'],
}

# 目录关键词
DIR_KEYWORDS = ['目录', '文件夹', '路径', 'workspace', '工作区', '当前']

# 目录动作
DIR_ACTIONS = ['列出', '查看', '看看', '显示', '结构', '内容', '里面']

# 问候语模式
GREETING_PATTERNS = [
    r'^你好[，。！]?$',
    r'^您好[，。！]?$',
    r'^hello[!\.]?$',
    r'^hi[!\.]?$',
    r'^在吗[？?]?$',
    r'^嗨[，。！]?$',
]

# 任务类型语义向量（用于语义匹配）
TASK_TYPE_DESCRIPTIONS = {
    'chat': '问候、闲聊、打招呼、问好',
    'simple': '查找文件、搜索文件、列出目录、查看目录结构',
    'data_explore': '分析数据、查看数据、统计数据、数据概览',
    'script': '执行脚本、运行代码、处理数据、批量操作',
    'memory': '记下来、保存方法、记住这个、记录信息',
    'skill_generation': '生成skill、创建技能、新建skill',
}
```

### 2.3 Layer 1: 关键词组合匹配器 V2

```python
class KeywordMatcherV2:
    """关键词组合匹配器 V2
    
    设计思路：
    1. 不使用严格正则，而是关键词组合
    2. 支持多种说法的同义表达
    3. 快速失败，不拖泥带水
    """
    
    FILE_EXTENSIONS = ['csv', 'txt', 'py', 'json', 'xlsx', 'xls', 
                       'md', 'xml', 'yaml', 'yml', 'log', 'ini']
    
    FIND_KEYWORDS = ['查找', '搜索', '找', '搜', '寻找', '定位',
                     '帮我找', '请找', '找一下', '看看', '有没有',
                     '在哪', '在哪里', '看看有什么', '里面有什么']
    
    DIR_KEYWORDS = ['目录', '文件夹', '路径', 'workspace', '工作区', '当前']
    DIR_ACTIONS = ['列出', '查看', '看看', '显示', '结构', '内容', '里面']
    
    GREETING_PATTERNS = [
        r'^你好[，。！]?$',
        r'^您好[，。！]?$',
        r'^hello[!\.]?$',
        r'^hi[!\.]?$',
        r'^在吗[？?]?$',
        r'^嗨[，。！]?$',
    ]
    
    def match(self, user_input: str) -> Optional[Tuple[str, float]]:
        """匹配用户输入
        
        Returns:
            (task_type, confidence) 或 None
        """
        text = user_input.lower().strip()
        
        # 1. 问候语检测
        for pattern in self.GREETING_PATTERNS:
            if re.match(pattern, text):
                return ('chat', 0.95)
        
        # 2. 记忆操作检测
        if '记下来' in text or ('保存' in text and '方法' in text):
            return ('memory', 0.95)
        
        # 3. Skill 生成检测
        if text.startswith('生成skill') or text.startswith('创建skill'):
            return ('skill_generation', 0.95)
        
        # 4. 文件查找检测（核心改进）
        for ext in self.FILE_EXTENSIONS:
            # 检查扩展名出现
            ext_patterns = [
                f'.{ext}',
                f'{ext}文件',
                f' {ext}',
                f'{ext}的',
            ]
            if any(p in text for p in ext_patterns):
                # 检查是否有查找关键词
                for kw in self.FIND_KEYWORDS:
                    if kw in text:
                        return ('simple', 0.90)
        
        # 5. 目录操作检测
        has_dir = any(kw in text for kw in self.DIR_KEYWORDS)
        has_action = any(act in text for act in self.DIR_ACTIONS)
        
        if has_dir and has_action:
            return ('simple', 0.88)
        
        # 特殊模式
        if '当前目录' in text or '目录结构' in text or '有什么文件' in text:
            return ('simple', 0.85)
        
        return None
```

### 2.4 Layer 2: 语义相似度匹配器 V2

```python
class SemanticMatcherV2:
    """语义相似度匹配器 V2
    
    设计思路：
    1. 使用预计算的向量，避免每次调用都计算
    2. 支持轻量级向量模型（如 sentence-transformers）
    3. 相似度阈值可配置
    """
    
    SIMILARITY_THRESHOLD = 0.75
    
    # 任务类型描述（用于计算向量）
    TASK_DESCRIPTIONS = {
        'chat': '问候、闲聊、打招呼、问好、你好、hello、hi',
        'simple': '查找文件、搜索文件、列出目录、查看目录结构、找csv、找txt',
        'data_explore': '分析数据、查看数据、统计数据、数据概览、数据分布',
        'script': '执行脚本、运行代码、处理数据、批量操作、自动化',
        'memory': '记下来、保存方法、记住这个、记录信息、备忘',
        'skill_generation': '生成skill、创建技能、新建skill、添加技能',
    }
    
    def __init__(self, embedding_model=None):
        """初始化
        
        Args:
            embedding_model: 可选的嵌入模型，如果不提供则使用轻量级方案
        """
        self.model = embedding_model
        self.task_vectors = {}
        
        if self.model:
            self._precompute_vectors()
    
    def _precompute_vectors(self):
        """预计算任务类型向量"""
        for task_type, description in self.TASK_DESCRIPTIONS.items():
            self.task_vectors[task_type] = self.model.encode(description)
    
    def match(self, user_input: str) -> Optional[Tuple[str, float]]:
        """语义匹配
        
        Returns:
            (task_type, confidence) 或 None
        """
        if not self.model:
            return None
        
        # 计算输入向量
        input_vector = self.model.encode(user_input)
        
        # 计算相似度
        best_match = None
        best_score = 0
        
        for task_type, task_vector in self.task_vectors.items():
            score = self._cosine_similarity(input_vector, task_vector)
            if score > best_score:
                best_score = score
                best_match = task_type
        
        if best_score >= self.SIMILARITY_THRESHOLD:
            return (best_match, best_score)
        
        return None
    
    @staticmethod
    def _cosine_similarity(a, b) -> float:
        """计算余弦相似度"""
        import numpy as np
        return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))
```

### 2.5 Layer 3: LLM 分类器 V2

```python
class LLMClassifierV2:
    """LLM 分类器 V2
    
    设计思路：
    1. 使用结构化输出（JSON）
    2. 提供清晰的分类标准
    3. 返回置信度
    """
    
    CLASSIFY_PROMPT = """分析以下用户输入，判断任务类型。

任务类型定义：
1. chat - 问候、闲聊、打招呼
2. simple - 查找文件、搜索文件、列出目录、查看目录结构
3. data_explore - 分析数据、查看数据、统计数据
4. script - 执行脚本、运行代码、处理数据
5. memory - 记下来、保存方法、记录信息
6. skill_generation - 生成skill、创建技能
7. react - 复杂任务，需要多步推理

用户输入：{user_input}

请以 JSON 格式返回：
{{"task_type": "类型", "confidence": 0.95, "reasoning": "判断理由"}}
"""

    def __init__(self, llm_client):
        self.llm = llm_client
    
    def classify(self, user_input: str) -> Tuple[str, float, str]:
        """LLM 分类
        
        Returns:
            (task_type, confidence, reasoning)
        """
        prompt = self.CLASSIFY_PROMPT.format(user_input=user_input)
        response = self.llm.generate(prompt)
        
        # 解析 JSON
        try:
            result = json.loads(response)
            return (
                result.get('task_type', 'react'),
                result.get('confidence', 0.5),
                result.get('reasoning', '')
            )
        except:
            return ('react', 0.5, '解析失败')
```

### 2.6 混合路由器 V2（整合三层）

```python
class HybridRouterV2:
    """混合路由器 V2
    
    三层漏斗模型：
    1. 关键词匹配（0 成本）
    2. 语义匹配（低成本）
    3. LLM 分类（高准确率）
    """
    
    def __init__(self, llm_client, embedding_model=None):
        self.keyword_matcher = KeywordMatcherV2()
        self.semantic_matcher = SemanticMatcherV2(embedding_model)
        self.llm_classifier = LLMClassifierV2(llm_client)
    
    def route(self, user_input: str) -> RouterDecision:
        """路由判断
        
        流程：
        1. 关键词匹配 → 成功则返回
        2. 语义匹配 → 置信度 > 0.75 则返回
        3. LLM 分类 → 返回结果
        """
        # Layer 1: 关键词匹配
        result = self.keyword_matcher.match(user_input)
        if result:
            task_type, confidence = result
            return RouterDecision(
                task_type=task_type,
                confidence=confidence,
                reasoning="关键词匹配"
            )
        
        # Layer 2: 语义匹配
        result = self.semantic_matcher.match(user_input)
        if result:
            task_type, confidence = result
            return RouterDecision(
                task_type=task_type,
                confidence=confidence,
                reasoning="语义匹配"
            )
        
        # Layer 3: LLM 分类
        task_type, confidence, reasoning = self.llm_classifier.classify(user_input)
        return RouterDecision(
            task_type=task_type,
            confidence=confidence,
            reasoning=f"LLM判断: {reasoning}"
        )
```

---

## 三、问题二：决策树 Prompt V2

### 3.1 设计理念

**核心原则**：

1. **决策树结构**：明确的 If-Then 分支
2. **优先级明确**：高优先级规则在前
3. **Few-shot 示例**：用具体示例说明
4. **边界条件**：明确什么情况用什么规则

### 3.2 决策树结构

```
【决策树】

Step 1: 任务明确性判断（最高优先级）
├─ 任务描述模糊/有歧义？
│   ├─ 是 → ASK_USER（询问澄清）
│   └─ 否 → 继续 Step 2

Step 2: 任务类型判断
├─ 查找/搜索/列出类任务？
│   ├─ 是 → BATCH_EXEC 执行
│   │   ├─ 成功 → DONE
│   │   └─ 失败 → 错误处理
│   └─ 否 → 继续 Step 3
│
├─ 数据分析类任务？
│   ├─ 是 → FILE_READ → 分析 → DONE
│   └─ 否 → 继续 Step 4
│
├─ 脚本执行类任务？
│   ├─ 是 → PYTHON_EXEC → DONE
│   └─ 否 → 继续 Step 5
│
└─ 复杂任务？
    └─ 是 → ReAct 循环

Step 3: 错误处理
├─ 参数错误 → 修正参数重试
├─ 文件不存在 → WORKSPACE_TREE 确认路径
├─ 连续失败 2 次 → ASK_USER
└─ 无法解决 → DONE 说明失败原因
```

### 3.3 新版 System Prompt V2

```python
SYSTEM_PROMPT_V2 = """你是 Mini-Claw AI Agent，一个智能任务执行助手。

══════════════════════════════════════════════════════════════
【决策树 - 按顺序执行】
══════════════════════════════════════════════════════════════

┌─ Step 1: 任务明确性判断（最高优先级）─────────────────────┐
│                                                           │
│  判断标准：                                                │
│  - 用户说"找找表格"但没指定格式 → 不明确                   │
│  - 用户说"处理数据"但没说明具体操作 → 不明确               │
│  - 用户说"分析文件"但没指定文件路径 → 不明确               │
│                                                           │
│  IF 任务不明确:                                            │
│      → ACTION: ASK_USER                                   │
│      → 询问缺失的信息                                     │
│  ELSE:                                                    │
│      → 继续 Step 2                                        │
└───────────────────────────────────────────────────────────┘

┌─ Step 2: 查找/搜索任务处理 ───────────────────────────────┐
│                                                           │
│  判断标准：                                                │
│  - 明确指定了文件类型（如"查找csv文件"）                   │
│  - 明确指定了路径或条件                                    │
│                                                           │
│  IF 是查找任务 AND 任务明确:                               │
│      → ACTION: BATCH_EXEC                                 │
│      → ARGS: {"steps": [{"action": "SHELL_EXEC", ...}]}   │
│      → 执行后根据结果处理：                                │
│          IF 成功: → ACTION: DONE                          │
│          IF 失败: → 错误处理流程                           │
│  ELSE:                                                    │
│      → 继续 Step 3                                        │
└───────────────────────────────────────────────────────────┘

┌─ Step 3: 数据分析任务处理 ────────────────────────────────┐
│                                                           │
│  判断标准：                                                │
│  - 用户要求分析、统计、查看数据                            │
│  - 已明确文件路径                                          │
│                                                           │
│  IF 是数据分析任务:                                        │
│      → ACTION: FILE_READ（读取数据）                       │
│      → 然后 PYTHON_EXEC（分析处理）                        │
│      → 最后 DONE（返回结果）                               │
│  ELSE:                                                    │
│      → 继续 Step 4                                        │
└───────────────────────────────────────────────────────────┘

┌─ Step 4: 错误处理流程 ─────────────────────────────────────┐
│                                                           │
│  当任何工具返回错误时：                                    │
│                                                           │
│  1. 分析错误类型：                                         │
│     - INVALID_ARGS: 参数错误 → 修正参数重试               │
│     - NOT_FOUND: 文件不存在 → WORKSPACE_TREE 确认路径     │
│     - EXECUTION_ERROR: 执行错误 → 分析原因                │
│                                                           │
│  2. 重试策略：                                             │
│     - 同一错误重试最多 2 次                                │
│     - 连续失败 2 次 → ASK_USER 询问用户                   │
│                                                           │
│  3. 最终处理：                                             │
│     - 无法解决 → DONE 说明失败原因                        │
└───────────────────────────────────────────────────────────┘

══════════════════════════════════════════════════════════════
【Few-shot 示例】
══════════════════════════════════════════════════════════════

示例 1: 任务不明确 → ASK_USER
────────────────────────────────────────
用户输入: "找找表格"

THOUGHT: 用户要找表格，但没有指定格式（CSV/Excel/JSON？），任务不明确
ACTION: ASK_USER
ARGS: {"question": "您要找什么格式的表格？CSV、Excel 还是其他格式？"}
EXPECT: 用户回答文件格式

示例 2: 任务明确 → BATCH_EXEC
────────────────────────────────────────
用户输入: "查找 data 目录下的 csv 文件"

THOUGHT: 用户明确指定了路径（data 目录）和格式（csv），任务明确
ACTION: BATCH_EXEC
ARGS: {
  "steps": [
    {"action": "SHELL_EXEC", "args": {"command": "dir /s /b data\\*.csv"}}
  ]
}
EXPECT: 返回找到的 CSV 文件列表

示例 3: BATCH_EXEC 失败 → 错误处理
────────────────────────────────────────
用户输入: "查找 report.csv"

THOUGHT: 用户要查找特定文件
ACTION: BATCH_EXEC
ARGS: {"steps": [{"action": "SHELL_EXEC", "args": {"command": "dir /s /b report.csv"}}]}
OBSERVE: 未找到文件

THOUGHT: 文件不存在，使用 WORKSPACE_TREE 确认目录结构
ACTION: WORKSPACE_TREE
ARGS: {"path": ""}
EXPECT: 查看 workspace 目录结构

示例 4: 连续失败 → ASK_USER
────────────────────────────────────────
THOUGHT: 已连续失败 2 次，需要用户帮助
ACTION: ASK_USER
ARGS: {"question": "我无法找到该文件，请确认文件名或路径是否正确？"}
EXPECT: 用户提供正确信息

══════════════════════════════════════════════════════════════
【可用工具】
══════════════════════════════════════════════════════════════

{tools_description}

══════════════════════════════════════════════════════════════
【限制】
══════════════════════════════════════════════════════════════

- 最大步数: {max_steps}
- Python 超时: 30 秒
- Shell 命令白名单: {shell_commands}
  * 只有以上命令被允许执行
  * 其他命令会被拒绝
  * 如需其他命令，请使用 ASK_USER 询问用户

══════════════════════════════════════════════════════════════
【输出格式】
══════════════════════════════════════════════════════════════

THOUGHT:
[分析当前情况，判断应该走哪个决策分支]

ACTION:
[工具名称，必须大写]

ARGS:
[JSON 参数]

EXPECT:
[预期结果]
"""
```

### 3.4 Prompt 构建器 V2

```python
class PromptBuilderV2:
    """Prompt 构建器 V2
    
    核心改进：
    1. 决策树结构
    2. Few-shot 示例
    3. 明确的优先级
    """
    
    def __init__(self, max_steps: int = MAX_STEPS):
        self.max_steps = max_steps
        
        if IS_WINDOWS:
            self.shell_commands = "python, pip, ls, cat, grep, dir, findstr"
            self.find_cmd = "dir /s /b *.xxx"
        else:
            self.shell_commands = "python, pip, ls, cat, grep, find, pwd, echo"
            self.find_cmd = "find . -name '*.xxx'"
    
    def build_system_prompt(self) -> str:
        """构建系统 Prompt"""
        tools_desc = self._build_tools_description()
        
        return SYSTEM_PROMPT_V2.format(
            tools_description=tools_desc,
            max_steps=self.max_steps,
            shell_commands=self.shell_commands,
            find_cmd=self.find_cmd,
        )
    
    def build_step_prompt(self, goal: str, memory: MemoryManager, 
                          current_step: int, error_count: int = 0) -> str:
        """构建步骤 Prompt
        
        Args:
            goal: 任务目标
            memory: 记忆管理器
            current_step: 当前步数
            error_count: 连续错误次数
        """
        lines = [
            f"任务: {goal}",
            f"当前步数: {current_step}/{self.max_steps}",
        ]
        
        # 添加错误计数提示
        if error_count > 0:
            lines.append(f"⚠️ 连续错误次数: {error_count}/2")
            if error_count >= 2:
                lines.append("【提示】连续失败 2 次，请考虑使用 ASK_USER 询问用户")
        
        lines.append("")
        
        # 使用 get_prompt_context
        if memory:
            context = memory.get_prompt_context(goal)
            if context:
                lines.append(context)
                lines.append("")
        
        lines.append("请根据决策树判断下一步 ACTION。")
        
        return "\n".join(lines)
```

---

## 四、测试用例 V2

### 4.1 Router 测试用例 V2

```python
ROUTER_TEST_CASES_V2 = [
    # (用户输入, 期望任务类型, 期望匹配层)
    
    # Layer 1: 关键词匹配
    ("查找csv文件", "simple", "keyword"),
    ("找一下csv", "simple", "keyword"),
    ("帮我找csv", "simple", "keyword"),
    ("看看有什么csv", "simple", "keyword"),
    ("csv文件在哪", "simple", "keyword"),
    ("目录里有什么", "simple", "keyword"),
    ("你好", "chat", "keyword"),
    ("记下来这个方法", "memory", "keyword"),
    ("生成skill测试", "skill_generation", "keyword"),
    
    # Layer 2: 语义匹配（需要 embedding）
    ("我想看看有没有表格文件", "simple", "semantic"),
    ("帮我瞧瞧目录结构", "simple", "semantic"),
    
    # Layer 3: LLM 分类
    ("分析一下销售数据的趋势", "data_explore", "llm"),
    ("写一个脚本处理这些文件", "script", "llm"),
]

def test_router_v2():
    router = HybridRouterV2(llm_client)
    
    for user_input, expected_type, expected_layer in ROUTER_TEST_CASES_V2:
        result = router.route(user_input)
        
        assert result.task_type == expected_type, \
            f"Failed: {user_input} -> {result.task_type} (expected {expected_type})"
        
        print(f"✅ {user_input} -> {result.task_type} ({result.reasoning})")
```

### 4.2 Prompt 测试用例 V2

```python
PROMPT_TEST_CASES_V2 = [
    # (用户输入, 期望的 ACTION 序列)
    
    # 任务不明确 → ASK_USER
    ("找找表格", ["ASK_USER"]),
    
    # 任务明确 → BATCH_EXEC → DONE
    ("查找 data 目录下的 csv 文件", ["BATCH_EXEC", "DONE"]),
    
    # 数据分析 → FILE_READ → PYTHON_EXEC → DONE
    ("分析 sales.csv 的数据分布", ["FILE_READ", "PYTHON_EXEC", "DONE"]),
    
    # 错误处理
    ("查找不存在的文件.xyz", ["BATCH_EXEC", "WORKSPACE_TREE"]),  # 失败后查看目录
]

def test_prompt_v2():
    agent = AgentLoop()
    
    for user_input, expected_actions in PROMPT_TEST_CASES_V2:
        result = agent.run(user_input)
        
        # 验证执行的动作序列
        actual_actions = [step['action'] for step in agent.memory.steps]
        
        for i, expected in enumerate(expected_actions):
            assert actual_actions[i] == expected, \
                f"Failed: {user_input} -> {actual_actions} (expected {expected_actions})"
        
        print(f"✅ {user_input} -> {actual_actions}")
```

---

## 五、实施计划 V2

### 5.1 文件变更清单

| 文件 | 操作 | 说明 |
|------|------|------|
| `router/keyword_matcher_v2.py` | 新建 | 关键词匹配器 V2 |
| `router/semantic_matcher_v2.py` | 新建 | 语义匹配器 V2 |
| `router/llm_classifier_v2.py` | 新建 | LLM 分类器 V2 |
| `router/hybrid_router_v2.py` | 新建 | 混合路由器 V2 |
| `prompt/prompt_builder_v2.py` | 新建 | Prompt 构建器 V2 |
| `prompt/system_prompt_v2.py` | 新建 | System Prompt V2 |
| `tests/unit/test_router_v2.py` | 新建 | Router 测试 V2 |
| `tests/unit/test_prompt_v2.py` | 新建 | Prompt 测试 V2 |

### 5.2 实施步骤

| 步骤 | 任务 | 预计时间 |
|------|------|---------|
| 1 | 实现 KeywordMatcherV2 | 30 分钟 |
| 2 | 实现 SemanticMatcherV2（可选 embedding） | 1 小时 |
| 3 | 实现 LLMClassifierV2 | 30 分钟 |
| 4 | 整合 HybridRouterV2 | 30 分钟 |
| 5 | 实现 PromptBuilderV2 | 1 小时 |
| 6 | 编写测试用例 | 1 小时 |
| 7 | 集成测试 | 30 分钟 |

**总计：约 5 小时**

---

## 六、风险与缓解 V2

| 风险 | 影响 | 缓解措施 |
|------|------|---------|
| Embedding 模型依赖 | 增加部署复杂度 | 设为可选，无模型时跳过 Layer 2 |
| LLM 分类成本 | API 调用增加 | Layer 1/2 覆盖大部分场景 |
| Prompt 过长 | Token 消耗增加 | 精简 Few-shot 示例数量 |

---

**文档结束**

> 此方案 V2 可直接用于编码实施。

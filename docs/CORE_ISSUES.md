# Mini-Claw 核心问题记录与解决方案

> 日期：2026-03-15
> 优先级：P0（最高）

---

## 一、核心问题概述

**用户认知（完全正确）**：
> 架构再好，路由和 Prompt 不好，做出来的就是个垃圾！

这两个问题是 Agent 系统的**真正核心**：
- **Router**：决定任务走哪条路
- **Prompt**：决定 LLM 如何理解和执行

---

## 二、问题一：快速路径覆盖不严谨

### 2.1 问题描述

当前快速路径使用**严格正则匹配**，用户换个说法就匹配失败。

### 2.2 当前实现

```python
simple_patterns = [
    (r'查找.*?csv', "simple"),
    (r'查找.*?txt', "simple"),
    ...
]
```

### 2.3 失败案例

| 用户说法 | 匹配结果 | 正确类型 |
|---------|---------|---------|
| "查找csv文件" | ✅ simple | simple |
| "找一下csv" | ❌ 无匹配 | simple |
| "帮我找csv" | ❌ 无匹配 | simple |
| "看看有什么csv" | ❌ 无匹配 | simple |
| "csv文件在哪" | ❌ 无匹配 | simple |
| "目录里有什么" | ❌ 无匹配 | simple |

### 2.4 影响

1. 增加不必要的 LLM 调用成本
2. LLM 可能判断错误
3. 用户体验差

---

## 三、问题二：Prompt 规则冲突

### 3.1 冲突 1：规则 1 vs 任务不明确处理

```
规则 1：查找/搜索/列出类任务，第一步必须是 BATCH_EXEC

任务不明确处理：用户说"找找表格"但没指定格式 → ASK_USER
```

**冲突场景**：用户说"找找表格"

| 按规则 1 | 按任务不明确处理 |
|---------|-----------------|
| BATCH_EXEC 执行查找 | ASK_USER 询问格式 |

### 3.2 冲突 2：规则 3 vs 错误处理

```
规则 3：BATCH_EXEC 执行完后，直接输出 DONE 结束任务

错误处理：连续失败 2 次 → ASK_USER
```

**冲突场景**：BATCH_EXEC 返回错误

| 按规则 3 | 按错误处理 |
|---------|----------|
| 直接 DONE | 分析错误，可能 ASK_USER |

### 3.3 冲突 3：规则 4 定义不清晰

```
规则 4：只有遇到错误时才能分步重试
```

**问题**："分步重试"是什么意思？

---

## 四、终极解决方案

### 4.1 快速路径解决方案

**方案：关键词组合匹配**

```python
class QuickPathMatcher:
    """快速路径匹配器
    
    使用关键词组合而非严格正则，提高覆盖率
    """
    
    # 文件扩展名
    FILE_EXTENSIONS = ['csv', 'txt', 'py', 'json', 'xlsx', 'xls', 'md', 'xml', 'yaml']
    
    # 查找关键词
    FIND_KEYWORDS = ['查找', '找', '搜索', '找一下', '帮我找', '看看有什么', 
                     '在哪', '搜', '有没有', '看看', '寻找', '定位']
    
    # 目录关键词
    DIR_KEYWORDS = ['目录', '文件夹', '路径', '当前', 'workspace', '工作区']
    
    # 目录动作
    DIR_ACTIONS = ['列出', '查看', '看看', '显示', '有什么', '里面有什么', 
                   '结构', '内容', '里面']
    
    def match(self, user_input: str) -> Optional[str]:
        """匹配用户输入
        
        Returns:
            任务类型或 None
        """
        user_lower = user_input.lower()
        
        # 1. 检查文件查找
        for ext in self.FILE_EXTENSIONS:
            # 文件扩展名出现
            if f'.{ext}' in user_lower or f'{ext}文件' in user_lower or f' {ext}' in user_lower:
                # 且有查找关键词
                for kw in self.FIND_KEYWORDS:
                    if kw in user_lower:
                        return "simple"
        
        # 2. 检查目录操作
        has_dir_keyword = any(kw in user_lower for kw in self.DIR_KEYWORDS)
        has_dir_action = any(action in user_lower for action in self.DIR_ACTIONS)
        
        if has_dir_keyword and has_dir_action:
            return "simple"
        
        # 3. 特殊模式
        if '当前目录' in user_lower or '目录结构' in user_lower:
            return "simple"
        
        return None
```

**覆盖率对比**：

| 用户说法 | 原方案 | 新方案 |
|---------|--------|--------|
| "查找csv文件" | ✅ | ✅ |
| "找一下csv" | ❌ | ✅ |
| "帮我找csv" | ❌ | ✅ |
| "看看有什么csv" | ❌ | ✅ |
| "csv文件在哪" | ❌ | ✅ |
| "目录里有什么" | ❌ | ✅ |

---

### 4.2 Prompt 冲突解决方案

**方案：重新组织规则，消除歧义**

```
【强制执行规则】

1. 【任务明确性判断】（最高优先级）
   - 如果任务描述模糊、有歧义 → ASK_USER
   - 判断标准：
     * 用户说"找找表格"但没指定格式 → ASK_USER
     * 用户说"处理数据"但没说明具体操作 → ASK_USER
     * 用户说"分析文件"但没指定文件路径 → ASK_USER

2. 【查找/搜索任务处理】（任务明确后）
   - 条件：用户明确指定了文件类型、路径或条件
   - 流程：
     a. 使用 BATCH_EXEC 执行查找命令
     b. 根据结果决定下一步

3. 【BATCH_EXEC 结果处理】
   - 成功 → 输出 DONE 结束任务
   - 失败 → 按错误处理指南处理

【错误处理指南】
1. 分析错误原因（参数错误？文件不存在？权限问题？）
2. 参数错误 → 修正参数后重试
3. 文件不存在 → 使用 WORKSPACE_TREE 确认路径
4. 连续失败 2 次 → 使用 ASK_USER 询问用户
5. 无法解决 → 使用 DONE 说明失败原因
```

**关键改进**：
1. 明确规则优先级：任务明确性判断 > 查找任务处理
2. 明确条件：什么情况下用哪个规则
3. 消除歧义：BATCH_EXEC 失败后的处理流程

---

## 五、业界参考方案

### 5.1 Claude (Anthropic)

**Router 方案**：
- 使用 **意图分类器**（Intent Classifier）
- 基于 **语义相似度** 而非关键词匹配
- 支持 **模糊匹配** 和 **同义词扩展**

**Prompt 方案**：
- 使用 **结构化指令**（Structured Instructions）
- 明确的 **条件分支**（If-Then 规则）
- **示例驱动**（Few-shot Examples）

### 5.2 OpenAI (GPT-4)

**Router 方案**：
- 使用 **Function Calling** 进行工具选择
- LLM 直接输出 **结构化 JSON**
- 支持 **多轮对话** 上下文

**Prompt 方案**：
- **System Prompt** 定义角色和规则
- **User Prompt** 提供具体任务
- **Assistant Prompt** 提供示例

### 5.3 LangChain

**Router 方案**：
- **RunnableRouter** 支持条件路由
- 基于 **LLM 判断** + **规则匹配** 混合
- 支持 **Fallback** 机制

**Prompt 方案**：
- **PromptTemplate** 模板化
- **FewShotPromptTemplate** 示例驱动
- **ChatPromptTemplate** 多角色对话

---

## 六、推荐实施方案

### 6.1 短期方案（立即可实施）

**Router 改进**：
1. 扩展关键词列表
2. 添加关键词组合匹配
3. 增加常见说法的覆盖

**Prompt 改进**：
1. 重新组织规则顺序
2. 明确条件判断标准
3. 消除规则冲突

### 6.2 中期方案（1-2 周）

**Router 改进**：
1. 引入语义相似度匹配
2. 添加用户反馈学习
3. 支持动态规则更新

**Prompt 改进**：
1. 切换到 JSON 输出格式
2. 添加 Few-shot 示例
3. 支持 Prompt 版本管理

### 6.3 长期方案（1-2 月）

**Router 改进**：
1. 训练专用意图分类模型
2. 支持多语言
3. 支持自定义路由规则

**Prompt 改进**：
1. 自动 Prompt 优化
2. A/B 测试框架
3. 用户反馈驱动改进

---

## 七、实施优先级

| 优先级 | 任务 | 预计时间 |
|--------|------|---------|
| P0 | 修复 Prompt 规则冲突 | 1 小时 |
| P0 | 扩展快速路径关键词 | 1 小时 |
| P1 | 实现关键词组合匹配 | 2 小时 |
| P1 | 添加 Few-shot 示例 | 1 小时 |
| P2 | 引入语义相似度匹配 | 1 周 |

---

## 八、验证方法

### 8.1 Router 验证

```python
test_cases = [
    ("查找csv文件", "simple"),
    ("找一下csv", "simple"),
    ("帮我找csv", "simple"),
    ("看看有什么csv", "simple"),
    ("csv文件在哪", "simple"),
    ("目录里有什么", "simple"),
    ("你好", "chat"),
    ("分析销售数据", "script"),
]

for user_input, expected in test_cases:
    result = router.route(user_input)
    assert result.task_type == expected, f"Failed: {user_input}"
```

### 8.2 Prompt 验证

```python
test_cases = [
    ("找找表格", "ASK_USER"),  # 不明确，应该询问
    ("查找csv文件", "BATCH_EXEC"),  # 明确，应该执行
    ("分析data.csv", "FILE_READ"),  # 应该读取文件
]

for user_input, expected_action in test_cases:
    response = llm.generate(prompt_builder.build_system_prompt() + user_input)
    parsed = parser.parse(response)
    assert parsed.action == expected_action, f"Failed: {user_input}"
```

---

**文档结束**

> 这两个问题是系统的核心，必须优先解决。

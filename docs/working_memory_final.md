# Mini-Claw 工作记忆系统 - 最终方案

## 核心设计原则

**用户主导记忆**：只有用户说"记下来"时才保存，Agent不自动记录试错过程。

---

## 1. 三层记忆架构

```
┌─────────────────────────────────────────┐
│  Layer 3: Skill（长期能力）               │
│  - 已固化的可复用代码                     │
│  - 永久保存，不占用对话token              │
│  - 通过Router直接调用                     │
└─────────────────────────────────────────┘
                    ↑
         用户说"生成skill"
                    ↑
┌─────────────────────────────────────────┐
│  Layer 2: 工作记忆（Working Memory）      │
│  - 用户主动说"记下来"的内容               │
│  - 只保存成功的算法和结果                 │
│  - 约10-20条记录，每条500字               │
│  - 总计约5000-10000字                     │
└─────────────────────────────────────────┘
                    ↑
         用户说"记下来" / "记住这个"
                    ↑
┌─────────────────────────────────────────┐
│  Layer 1: 短期记忆（Short-term）          │
│  - 最近3-5轮对话                          │
│  - 包含试错过程                           │
│  - 约2000-3000字                          │
│  - 不保存到文件，只存在于当前对话         │
└─────────────────────────────────────────┘
```

---

## 2. 关键机制

### 2.1 用户指令识别

```python
MEMORY_COMMANDS = [
    # 保存到工作记忆
    r"记下来",
    r"记住.*",
    r"保存.*",
    r"这个.*重要.*",
    r"把.*记下来",
    
    # 查看工作记忆
    r"查看.*记忆",
    r"之前.*记.*什么",
    r"列出.*保存",
    
    # 生成Skill
    r"生成.*skill",
    r"做成.*skill",
    r"保存为.*技能",
    r"固化.*",
]
```

### 2.2 保存流程

```
用户: "把刚才的资金流向分析算法记下来"
    ↓
Agent识别指令 → 提取当前上下文
    ↓
生成结构化记录:
{
    "timestamp": 1710312345,
    "user_command": "把刚才的资金流向分析算法记下来",
    "summary": "资金流向分析算法",
    "algorithm": "按交易对方分组，统计金额，取Top N",
    "code": "df.groupby('对方账户')['金额'].sum().sort_values()",
    "result": "Top 3: XXX(1751元), YYY(950元), ZZZ(713元)",
    "category": "algorithm"
}
    ↓
追加到 working_memory.json
    ↓
返回确认: "✅ 已记录：资金流向分析算法"
```

### 2.3 Token控制策略

**Prompt构建逻辑：**

```python
def build_prompt(user_input: str, working_memory: List[Dict], recent_turns: List[Dict]) -> str:
    """构建Prompt，确保token不超标"""
    
    parts = []
    
    # 1. 系统指令（固定）
    parts.append(SYSTEM_PROMPT)  # ~500字
    
    # 2. 工作记忆（用户主动记录的内容）
    if working_memory:
        parts.append("【已记录的分析方法】")
        for record in working_memory:
            # 只保留核心信息
            parts.append(f"- {record['summary']}: {record['algorithm']}")
    
    # 3. 最近对话（保持上下文）
    parts.append("【最近对话】")
    for turn in recent_turns[-3:]:  # 只保留最近3轮
        parts.append(f"用户: {turn['user']}")
        parts.append(f"Agent: {turn['agent']}")
    
    # 4. 本轮输入
    parts.append(f"用户: {user_input}")
    
    prompt = "\n".join(parts)
    
    # 估算token（粗略：1 token ≈ 0.75字）
    estimated_tokens = len(prompt) // 0.75
    
    # 如果超了，压缩工作记忆
    if estimated_tokens > 6000:
        prompt = compress_working_memory(prompt)
    
    return prompt
```

**Token预算分配（8K限制）：**

| 部分 | 字数 | Token |
|-----|------|-------|
| 系统指令 | 500 | ~667 |
| 工作记忆（10-20条） | 3000 | ~4000 |
| 最近3轮对话 | 1500 | ~2000 |
| 本轮输入 | 500 | ~667 |
| **总计** | **5500** | **~7333** | ✓ |

---

## 3. 数据结构

### 3.1 工作记忆记录

```python
@dataclass
class MemoryRecord:
    """单条记忆记录"""
    id: str                    # 唯一ID
    timestamp: float           # 时间戳
    round_num: int            # 第几轮对话
    
    # 用户指令信息
    user_command: str         # 用户原话
    
    # AI总结
    summary: str              # 一句话总结
    category: str             # "algorithm", "finding", "pattern", "rule"
    
    # 详细内容
    algorithm: str            # 算法描述
    code: str                 # 代码片段（如果有）
    result: str               # 结果摘要
    
    # 关联信息
    related_data_type: str    # 关联的数据类型
    tags: List[str]           # 标签，便于分类

@dataclass
class WorkingMemory:
    """工作记忆容器"""
    task_id: str
    created_at: float
    updated_at: float
    
    # 数据基本信息（第一次分析时记录）
    data_type: str            # "alipay", "wechat", "bank", "unknown"
    data_schema: Dict         # 字段信息
    
    # 记忆记录列表
    records: List[MemoryRecord]
    
    # 渐进式Skill代码（如果有）
    incremental_skill: str = None
    skill_version: int = 0
```

### 3.2 文件存储结构

```
workspace/
├── working_memory/
│   ├── active/
│   │   └── {task_id}.json          # 当前任务的工作记忆
│   │
│   └── archived/
│       └── {task_id}/
│           ├── working_memory.json  # 完整记录
│           ├── final_skill.py       # 最终Skill代码
│           └── conversation.log     # 完整对话（可选）
```

### 3.3 JSON示例

```json
{
    "task_id": "task_20240313_001",
    "created_at": 1710312000,
    "updated_at": 1710318000,
    "data_type": "alipay",
    "data_schema": {
        "fields": ["交易时间", "交易对方", "金额", "类型"],
        "row_count": 100
    },
    "records": [
        {
            "id": "rec_001",
            "timestamp": 1710312345,
            "round_num": 15,
            "user_command": "把刚才的资金流向分析算法记下来",
            "summary": "资金流向分析算法",
            "category": "algorithm",
            "algorithm": "按交易对方分组，统计金额，取Top N",
            "code": "df.groupby('交易对方')['金额'].sum().sort_values(ascending=False).head(10)",
            "result": "Top 3: XXX(1751元), YYY(950元), ZZZ(713元)",
            "related_data_type": "alipay",
            "tags": ["资金流向", "统计分析"]
        },
        {
            "id": "rec_002",
            "timestamp": 1710315678,
            "round_num": 28,
            "user_command": "异常检测这个也记下来",
            "summary": "异常交易检测规则",
            "category": "rule",
            "algorithm": "检测夜间交易(23:00-5:00)、整数金额、频繁交易",
            "code": "night = df[(df['hour'] >= 23) | (df['hour'] <= 5)]",
            "result": "发现3笔夜间交易，共5000元",
            "related_data_type": "alipay",
            "tags": ["异常检测", "规则"]
        }
    ],
    "incremental_skill": "...",
    "skill_version": 2
}
```

---

## 4. Skill生成机制

### 4.1 渐进式构建

不是最后一次性生成，而是**边记录边构建**：

```
用户第1次说"记下来" → 生成Skill v0.1（基础框架）
用户第2次说"记下来" → 更新Skill v0.2（添加功能）
用户第3次说"记下来" → 更新Skill v0.3（继续完善）
...
用户说"生成skill" → 输出最终版本
```

### 4.2 代码实现

```python
class SkillBuilder:
    """渐进式Skill构建器"""
    
    def __init__(self, working_memory: WorkingMemory):
        self.wm = working_memory
        self.current_code = None
        self.version = 0
    
    def update(self, new_record: MemoryRecord):
        """每次用户说'记下来'时调用"""
        
        # 构建Prompt
        prompt = f"""
当前Skill代码（v{self.version}）：
```python
{self.current_code or "# 初始版本"}
```

新的记录：
- 总结: {new_record.summary}
- 算法: {new_record.algorithm}
- 代码: {new_record.code}

请基于当前代码，整合新的分析方法，生成更新后的Skill代码。
要求：
1. 保持原有功能
2. 添加新的分析方法
3. 优化代码结构
4. 添加中文注释

输出完整的Python代码：
"""
        
        # 调用LLM生成
        new_code = llm.generate(prompt, max_tokens=3000)
        
        # 更新版本
        self.version += 1
        self.current_code = new_code
        
        # 保存到工作记忆
        self.wm.incremental_skill = new_code
        self.wm.skill_version = self.version
        
        return new_code
    
    def finalize(self) -> str:
        """用户说'生成skill'时调用"""
        
        prompt = f"""
请对以下Skill代码进行最终优化：

```python
{self.current_code}
```

所有记录：
{format_records(self.wm.records)}

要求：
1. 代码整洁，去除调试代码
2. 添加完整的文档字符串
3. 添加使用示例
4. 确保所有功能完整

输出最终版本：
"""
        return llm.generate(prompt, max_tokens=3000)
```

---

## 5. 用户交互流程

### 5.1 完整示例

```
[第1-15轮] 探索试错
用户: 分析一下这个支付宝流水
Agent: [试错过程，尝试多种方法...]
Agent: 成功了！资金流向分析完成
用户: 把刚才的资金流向分析算法记下来
Agent: ✅ 已记录
      📝 同时生成Skill v0.1（基础框架）

[第16-30轮] 继续探索
用户: 看看有没有异常交易
Agent: [试错过程...]
Agent: 发现夜间交易、整数金额异常
用户: 异常检测这个也记下来
Agent: ✅ 已记录
      📝 更新Skill v0.2（添加异常检测）

[第31-50轮] 更多探索
用户: 把结果可视化一下
Agent: [试错过程...]
Agent: 生成图表成功
用户: 可视化方案记下来
Agent: ✅ 已记录
      📝 更新Skill v0.3（添加可视化）

...

[第80轮] 收尾
用户: 生成最终skill
Agent: 基于v0.5版本，进行最终优化...
      ✅ Skill "alipay_analyzer" 已完成！
      
      功能：
      - 资金流向分析
      - 异常交易检测
      - 数据可视化
      - 报告生成
      
      已保存到 skills/alipay_analyzer.py
      已注册到SkillManager

[后续使用]
用户: 分析这个新的支付宝流水
Agent: 检测到支付宝流水，使用Skill "alipay_analyzer"...
      [0.5秒完成]
```

---

## 6. 与现有架构集成

### 6.1 修改Agent Loop

```python
class AgentLoop:
    def __init__(self):
        self.working_memory = WorkingMemory.load_or_create()
        self.skill_builder = SkillBuilder(self.working_memory)
        self.recent_turns = []  # 最近3轮
        self.round_count = 0
    
    def run(self, user_input: str) -> str:
        self.round_count += 1
        
        # 1. 检查是否是记忆指令
        if self._is_memory_command(user_input):
            return self._handle_memory_command(user_input)
        
        # 2. 构建Prompt（包含工作记忆）
        prompt = build_prompt(
            user_input=user_input,
            working_memory=self.working_memory.records,
            recent_turns=self.recent_turns
        )
        
        # 3. 调用LLM
        response = llm.generate(prompt)
        
        # 4. 记录本轮
        self.recent_turns.append({
            "user": user_input,
            "agent": response
        })
        if len(self.recent_turns) > 3:
            self.recent_turns.pop(0)
        
        return response
    
    def _is_memory_command(self, input: str) -> bool:
        """识别记忆相关指令"""
        patterns = [
            r"记下来",
            r"记住",
            r"保存",
            r"生成.*skill",
            r"查看.*记忆",
        ]
        return any(re.search(p, input) for p in patterns)
    
    def _handle_memory_command(self, input: str) -> str:
        """处理记忆指令"""
        
        if "记下来" in input or "记住" in input:
            # 提取当前上下文，创建记录
            record = self._create_record(input)
            self.working_memory.records.append(record)
            self.working_memory.save()
            
            # 同时更新Skill
            new_skill = self.skill_builder.update(record)
            
            return f"✅ 已记录：{record.summary}\n📝 Skill已更新至v{self.skill_builder.version}"
        
        elif "生成" in input and "skill" in input:
            # 生成最终Skill
            final_skill = self.skill_builder.finalize()
            skill_name = self._save_skill(final_skill)
            
            return f"✅ Skill '{skill_name}' 已生成！\n```python\n{final_skill}\n```"
        
        elif "查看" in input:
            # 列出所有记录
            records = self.working_memory.records
            lines = ["【已记录的内容】"]
            for i, r in enumerate(records, 1):
                lines.append(f"{i}. {r.summary} ({r.category})")
            return "\n".join(lines)
```

---

## 7. 优势总结

| 特性 | 说明 |
|-----|------|
| **用户主导** | 只有用户说"记下来"才保存，完全可控 |
| **Token安全** | 只保存精华，100轮也不会爆炸 |
| **渐进可见** | 每次记录都更新Skill，用户能看到进化 |
| **简单易用** | 自然语言交互，无需学习命令 |
| **无依赖** | 纯JSON存储，不需要FAISS |

---

## 8. 实施计划

### 阶段1：基础框架（2天）
- [ ] 实现WorkingMemory数据结构
- [ ] 实现JSON文件读写
- [ ] 集成到Agent Loop

### 阶段2：指令识别（1天）
- [ ] 实现记忆指令识别
- [ ] 实现"记下来"功能
- [ ] 实现"查看记忆"功能

### 阶段3：Skill构建（2天）
- [ ] 实现SkillBuilder
- [ ] 实现渐进式更新
- [ ] 实现最终生成

**总计：5天**

---

## 9. 风险与缓解

| 风险 | 缓解方案 |
|-----|---------|
| 用户忘记说"记下来" | Agent可以提示："刚才的分析方法需要记录下来吗？" |
| 记录太多Token还是超 | 超过15条时自动压缩旧记录 |
| 生成的Skill有bug | 生成后自动语法检查，提示用户测试 |
| 用户想修改已记录的内容 | 支持"删除第X条记录"、"修改第X条"指令 |

# Mini-Claw 工作记忆与 Skill 生成方案

## 1. 背景与问题

### 1.1 当前痛点
- Agent 长对话会丢失早期上下文
- LLM token 限制（4K-8K）导致记忆 truncation
- 复杂分析过程无法保存复用
- 每次都要重新分析相同类型的数据

### 1.2 目标
- 实现**人机协同学习**：Agent 与用户共同探索数据，积累分析经验
- **自然语言控制记忆**：用户用自然语言让 Agent "记下来"
- **动态生成 Skill**：基于积累的记忆自动生成可复用的 Skill
- **能力持续扩展**：系统越用越聪明

---

## 2. 核心概念

### 2.1 三层记忆架构

```
┌─────────────────────────────────────────┐
│  长期记忆（Persistent）                  │
│  - 已注册的 Skills                       │
│  - 保存的分析模板                        │
│  - 用户偏好设置                          │
└─────────────────────────────────────────┘
                    ↑
         "生成 Skill" 指令
                    ↑
┌─────────────────────────────────────────┐
│  工作记忆（Working Memory）              │
│  - 用户让记的关键发现                    │
│  - 分析步骤记录                          │
│  - 临时笔记                              │
│  - 当前任务上下文                        │
└─────────────────────────────────────────┘
                    ↑
         "记下来"/"记住" 指令
                    ↑
┌─────────────────────────────────────────┐
│  短期记忆（Short-term）                  │
│  - 最近 N 步对话                         │
│  - 当前思考过程                          │
│  - 临时计算结果                          │
└─────────────────────────────────────────┘
```

### 2.2 关键区别

| 记忆类型 | 生命周期 | 触发方式 | 用途 |
|---------|---------|---------|------|
| 短期记忆 | 当前对话 | 自动 | 维持上下文连贯 |
| 工作记忆 | 本次任务 | 用户指令 | 积累分析经验 |
| 长期记忆 | 永久 | 生成 Skill | 复用能力 |

---

## 3. 用户交互流程

### 3.1 典型场景：资金流水分析

```
[开始对话]
用户: 分析一下这个CSV文件
Agent: 这是支付宝资金流水，包含交易时间、金额、对方账户等字段。
      数据时间范围：2024/8/28 - 2024/8/29
      共 30 笔交易，总收入 XXX 元，总支出 YYY 元

用户: 看看资金流向
Agent: 分析发现：
      - Top 3 收款方：XXX(1751元)、YYY(950元)、ZZZ(713元)
      - 主要交易类型：即时到账、转账
      - 交易时间集中在 8:00-22:00

用户: 把刚才的资金流向分析算法记下来，后面做skill用
Agent: ✅ 已保存到工作记忆：
      - 资金流向分析：统计对手方金额，排序取Top N
      - 交易时间分布：按小时统计交易频率
      - 交易类型分类：统计各类交易占比

用户: 再看看有没有异常交易
Agent: 分析发现异常：
      - 夜间交易（23:00-5:00）共 3 笔，金额较大
      - 整数金额交易（100、200、500）占比 40%
      - 同一对手方短时间内多笔交易

用户: 异常检测这个也记下来
Agent: ✅ 已保存到工作记忆：
      - 夜间交易检测：筛选 23:00-5:00 的交易
      - 整数金额检测：金额为小数部分为0的交易
      - 频繁交易检测：同一对手方 1小时内多笔

用户: 基于刚才记的东西，生成资金分析skill
Agent: 正在生成 Skill...
      [生成代码]
      ✅ Skill "alipay_fund_analysis" 已注册！
      功能：
      - 资金流向分析
      - 异常交易检测
      - 交易时间分布

[后续使用]
用户: 分析这个新的支付宝流水
Agent: 检测到支付宝流水，使用 Skill "alipay_fund_analysis"...
      [0.5秒完成分析]
      结果：...
```

---

## 4. 技术实现

### 4.1 工作记忆数据结构

```python
@dataclass
class WorkingMemory:
    """工作记忆 - 单次任务积累"""
    task_id: str
    created_at: float
    
    # 数据基本信息
    data_type: str  # "alipay", "wechat", "bank", "unknown"
    data_schema: Dict  # 字段信息
    sample_data: List  # 样本数据
    
    # 用户笔记
    notes: List[Dict] = field(default_factory=list)
    # 分析步骤
    analysis_steps: List[Dict] = field(default_factory=list)
    # 关键发现
    key_findings: List[Dict] = field(default_factory=list)
    # 代码片段
    code_snippets: List[Dict] = field(default_factory=list)

@dataclass
class Note:
    """用户笔记"""
    timestamp: float
    content: str  # 用户原话
    summary: str  # AI 总结
    category: str  # "algorithm", "finding", "todo"
    related_steps: List[int]  # 关联的分析步骤
```

### 4.2 自然语言指令识别

```python
# Prompt 中添加指令识别
MEMORY_COMMANDS = """
用户可能发出的记忆相关指令：

【保存到工作记忆】
- "记下来"
- "记住这个"
- "保存这个分析"
- "这个很重要，记下来"
- "把刚才的算法记下来"

【提取工作记忆】
- "基于刚才记的"
- "用刚才的方法"
- "参考之前的分析"
- "按照之前的思路"

【生成 Skill】
- "生成skill"
- "做成skill"
- "保存为技能"
- "把这个分析做成可复用的"

【查看记忆】
- "我之前让你记了什么"
- "查看工作记忆"
- "列出保存的内容"
"""
```

### 4.3 Skill 生成流程

```python
def generate_skill_from_memory(working_memory: WorkingMemory, skill_name: str) -> Skill:
    """基于工作记忆生成 Skill"""
    
    # 1. 构建生成 Prompt
    prompt = f"""
基于以下工作记忆，生成一个 Python Skill 类：

数据类型: {working_memory.data_type}
数据字段: {working_memory.data_schema}

用户笔记:
{format_notes(working_memory.notes)}

分析步骤:
{format_steps(working_memory.analysis_steps)}

关键发现:
{format_findings(working_memory.key_findings)}

代码片段:
{format_code(working_memory.code_snippets)}

要求：
1. 生成完整的 Skill 类，继承 BaseSkill
2. 包含 run() 方法，接收 data_path 参数
3. 整合所有分析逻辑
4. 返回结构化结果
5. 添加中文注释

输出格式：完整的 Python 代码
"""
    
    # 2. 调用 LLM 生成代码
    code = llm.generate(prompt, max_tokens=2000)
    
    # 3. 验证代码语法
    if not validate_code(code):
        raise ValueError("生成的代码有语法错误")
    
    # 4. 保存 Skill 文件
    skill_path = save_skill_file(skill_name, code)
    
    # 5. 注册到 SkillManager
    skill_manager.register_skill(skill_name, skill_path)
    
    return Skill(name=skill_name, path=skill_path)
```

### 4.4 与现有架构集成

```
用户输入
    ↓
Router 判断
    ├─ 已知类型 → 调用已有 Skill（0.1秒）
    └─ 未知/复杂 → Agent 模式
            ↓
        Agent 探索分析
            ↓
        用户："记下来" → 保存到工作记忆
            ↓
        继续探索...
            ↓
        用户："生成 Skill" → 基于记忆生成
            ↓
        注册新 Skill
            ↓
        后续同类任务 → Router → 新 Skill（0.1秒）
```

---

## 5. 优势与局限

### 5.1 优势

1. **自然交互**：用户用自然语言控制，无需学习命令
2. **渐进学习**：从探索到固化，能力持续积累
3. **人机协同**：Agent 做重复分析，用户做决策判断
4. **零代码**：用户无需写代码，自动生成 Skill
5. **可解释**：每个 Skill 都有"学习历史"可追溯

### 5.2 局限与风险

| 风险 | 说明 | 缓解方案 |
|-----|------|---------|
| 记忆丢失 | LLM token 限制导致早期信息丢失 | 定期总结压缩，关键信息强制保存 |
| 生成错误 | 自动生成的 Skill 可能有 bug | 生成后验证，用户确认后再注册 |
| 过度泛化 | 基于少量样本生成的 Skill 不够通用 | 建议多样本验证后再固化 |
| 记忆冲突 | 多次分析同类数据，记忆可能冲突 | 版本管理，允许 Skill 迭代更新 |

### 5.3 适用场景

**适合：**
- 重复性的数据分析任务
- 有明确步骤的分析流程
- 数据格式相对固定

**不适合：**
- 一次性、独特的分析需求
- 需要复杂推理和判断的任务
- 数据格式频繁变化

---

## 6. 实施建议

### 6.1 第一阶段：基础工作记忆（1-2天）
- 实现 WorkingMemory 类
- 添加自然语言指令识别
- 支持"记下来"/"查看记忆"指令

### 6.2 第二阶段：Skill 生成（2-3天）
- 实现基于记忆的 Skill 生成
- 代码验证和安全检查
- Skill 注册和持久化

### 6.3 第三阶段：优化迭代（持续）
- 根据使用反馈优化 Prompt
- 添加更多记忆类型
- 支持 Skill 版本管理

---

## 7. 示例输出

### 7.1 工作记忆内容示例

```json
{
  "task_id": "task_20240313_001",
  "data_type": "alipay",
  "notes": [
    {
      "timestamp": 1710312345,
      "content": "把刚才的资金流向分析算法记下来",
      "summary": "资金流向分析：按对手方统计金额，排序取Top N",
      "category": "algorithm"
    },
    {
      "timestamp": 1710312456,
      "content": "异常检测这个也记下来",
      "summary": "夜间交易检测：筛选23:00-5:00的交易",
      "category": "algorithm"
    }
  ],
  "analysis_steps": [
    {
      "step": 1,
      "action": "读取CSV",
      "result": "30行数据，17个字段"
    },
    {
      "step": 2,
      "action": "资金流向统计",
      "result": "Top 3 对手方已识别"
    }
  ],
  "key_findings": [
    "交易时间集中在8:00-22:00",
    "夜间交易3笔，金额较大",
    "整数金额占比40%"
  ]
}
```

### 7.2 生成的 Skill 示例

```python
# skills/alipay_fund_analysis.py
class AlipayFundAnalysisSkill(BaseSkill):
    """
    支付宝资金分析 Skill
    学习来源：task_20240313_001
    功能：资金流向分析 + 异常检测
    """
    
    def run(self, data_path: str) -> Dict:
        df = pd.read_csv(data_path, encoding='gbk')
        
        # 1. 资金流向分析（用户要求记下来的算法）
        fund_flow = df.groupby('交易对方信息')['金额（元）'].sum().sort_values(ascending=False)
        
        # 2. 异常检测（用户要求记下来的算法）
        df['hour'] = pd.to_datetime(df['交易创建时间']).dt.hour
        night_transactions = df[(df['hour'] >= 23) | (df['hour'] <= 5)]
        
        return {
            'fund_flow_top10': fund_flow.head(10).to_dict(),
            'night_transaction_count': len(night_transactions),
            'night_transaction_amount': night_transactions['金额（元）'].sum()
        }
```

---

## 8. 总结

这个方案的核心是：**让 Agent 具备"学习记忆"能力，从探索到固化，实现人机协同的能力积累**。

不是完全自动化，而是**用户主导、Agent 辅助、逐步积累**。

适合 Mini-Claw 这种需要处理多样化数据、持续扩展能力的智能体系统。

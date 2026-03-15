# Mini-Claw 工作记忆系统 - 完整方案

## 核心愿景

**打造业界首个支持跨任务记忆复用的本地AI Agent**

让用户可以说："用上周分析支付宝的方法，分析这个微信账单"

---

## 1. 功能特性

### 1.1 基础功能
- ✅ 用户说"记下来"保存分析成果
- ✅ 渐进式Skill生成
- ✅ 支持100+轮对话不token爆炸

### 1.2 增强功能
- ✅ 智能提醒（突破进展时主动提示记录）
- ✅ 任务分割（new命令开启新任务）
- ✅ 效果保持（长对话不"变傻"）

### 1.3 差异化功能（核心创新）
- ✅ **可命名的工作记忆**（不是随机ID）
- ✅ **跨任务记忆复用**（加载历史任务）
- ✅ **记忆关联分析**（自动发现相似任务）

---

## 2. 完整数据结构

### 2.1 记忆记录（MemoryRecord）

```python
@dataclass
class MemoryRecord:
    """单条记忆记录 - 包含完整上下文"""
    
    # 基本信息
    id: str
    timestamp: float
    round_num: int
    
    # 用户指令
    user_command: str
    
    # AI总结
    summary: str
    category: str  # "algorithm", "finding", "pattern", "rule"
    
    # 核心内容
    algorithm: str
    code: str
    result: str
    
    # 完整上下文（关键！）
    context: Dict = field(default_factory=dict)
    # {
    #     "data_type": "alipay",
    #     "data_schema": {...},
    #     "attempts": [  # 失败尝试
    #         {"method": "按时间分组", "result": "失败", "reason": "太分散"},
    #         {"method": "按类型分组", "result": "失败", "reason": "不够细"}
    #     ],
    #     "breakthrough": "按对方分组最清晰",
    #     "why_it_works": "对方账户是资金流动的核心维度"
    # }
    
    # 关联信息
    related_data_type: str
    tags: List[str]

@dataclass
class WorkingMemory:
    """工作记忆容器 - 可命名"""
    
    task_id: str
    name: str  # 用户可命名！如"支付宝资金分析"
    description: str  # 任务描述
    
    created_at: float
    updated_at: float
    
    # 数据信息
    data_type: str
    data_schema: Dict
    
    # 记忆记录
    records: List[MemoryRecord]
    
    # 渐进式Skill
    incremental_skill: Optional[str]
    skill_version: int
    
    # 元数据
    metadata: Dict = field(default_factory=dict)
    # {
    #     "total_rounds": 45,
    #     "success_count": 5,
    #     "failure_count": 12,
    #     "keywords": ["支付宝", "资金", "异常检测"]
    # }
```

### 2.2 文件存储结构

```
workspace/
├── working_memory/
│   ├── active/
│   │   └── current.json              # 当前任务（软链接到具体任务）
│   │
│   ├── named/                        # 命名的工作记忆（可复用）
│   │   ├── alipay_fund_analysis/     # 用户命名
│   │   │   ├── memory.json           # 完整记忆
│   │   │   ├── skill_v3.py          # 最终Skill
│   │   │   ├── conversation.log     # 完整对话（可选）
│   │   │   └── metadata.json        # 元数据
│   │   │
│   │   ├── wechat_bill_analysis/     # 另一个命名任务
│   │   ├── bank_flow_analysis/
│   │   └── ...
│   │
│   └── archived/                     # 自动归档（未命名任务）
│       └── task_20240313_001/
│           └── ...
│
├── skills/                           # 生成的Skill
│   ├── alipay_fund_analyzer.py
│   ├── wechat_bill_analyzer.py
│   └── ...
│
└── memory_index.json                 # 记忆索引（用于快速检索）
```

### 2.3 记忆索引

```json
{
    "indexed_at": "2024-03-13T10:00:00",
    "memories": [
        {
            "name": "alipay_fund_analysis",
            "path": "working_memory/named/alipay_fund_analysis",
            "data_type": "alipay",
            "record_count": 5,
            "keywords": ["支付宝", "资金", "流向", "异常"],
            "created_at": "2024-03-10",
            "last_used": "2024-03-12"
        },
        {
            "name": "wechat_bill_analysis",
            "path": "working_memory/named/wechat_bill_analysis",
            "data_type": "wechat",
            "record_count": 3,
            "keywords": ["微信", "账单", "统计"],
            "created_at": "2024-03-11",
            "last_used": "2024-03-11"
        }
    ]
}
```

---

## 3. 用户交互流程

### 3.1 命名任务（关键创新）

```
[第40轮] 任务完成，准备开新任务

用户: new
Agent: 开启新任务，当前工作记忆如何处理？
       1. 保留工作记忆（继续积累）
       2. 命名并保存（可复用）
       3. 自动归档（不命名）
       4. 清空（丢弃）

用户: 2
Agent: 请为这个任务起个名字（如：支付宝资金分析）：

用户: 支付宝资金分析
Agent: ✅ 已保存为"支付宝资金分析"
       📁 位置: workspace/working_memory/named/alipay_fund_analysis/
       📝 包含: 5条记录, Skill v0.3
       
       新任务已开启！
```

### 3.2 跨任务复用（核心场景）

```
[新任务：分析微信账单]

用户: 分析这个微信账单
Agent: 正在分析...

[发现与历史任务相似]
Agent: 💡 发现历史任务"支付宝资金分析"与当前任务相似度85%
       是否加载该任务的工作记忆？
       
用户: 加载
Agent: ✅ 已加载"支付宝资金分析"的工作记忆
       可用方法：
       1. 资金流向分析（按对方分组统计）
       2. 异常交易检测（夜间、整数金额）
       
       [应用到微信账单...]
       数据格式相似，可以直接使用上述方法！

[快速完成分析]
Agent: 使用支付宝分析的方法，微信账单分析完成：
       - 资金流向Top 3: XXX, YYY, ZZZ
       - 异常交易: 2笔夜间交易
       
用户: 记下来：微信的特殊字段处理
Agent: ✅ 已记录，生成通用资金分析Skill v0.1
```

### 3.3 主动检索历史

```
用户: 加载之前的支付宝分析记忆
Agent: 找到以下相关历史任务：
       1. 支付宝资金分析 (5条记录, 相似度95%)
       2. 支付宝账单统计 (3条记录, 相似度70%)
       
       加载哪个？（输入编号或"取消"）

用户: 1
Agent: ✅ 已加载"支付宝资金分析"
```

### 3.4 自动关联建议

```
用户: 分析这个银行流水
Agent: 🔍 分析数据类型...
       
       💡 发现3个相关历史任务：
       1. 支付宝资金分析 (相似度80%)
          方法: 资金流向、异常检测
       2. 微信账单分析 (相似度75%)
          方法: 统计、分类
       
       建议：参考任务1的方法，针对银行流水调整字段名
       
       是否加载？（是/否/查看详情）
```

---

## 4. 核心实现

### 4.1 命名与保存

```python
class WorkingMemoryManager:
    """工作记忆管理器"""
    
    def save_with_name(self, name: str, description: str = "") -> str:
        """
        命名并保存工作记忆
        
        Returns:
            保存路径
        """
        # 标准化名称
        safe_name = self._sanitize_name(name)
        
        # 保存目录
        save_dir = f"workspace/working_memory/named/{safe_name}"
        os.makedirs(save_dir, exist_ok=True)
        
        # 保存记忆
        memory_path = f"{save_dir}/memory.json"
        with open(memory_path, 'w') as f:
            json.dump(self.working_memory.to_dict(), f, indent=2)
        
        # 保存Skill
        if self.working_memory.incremental_skill:
            skill_path = f"{save_dir}/skill_v{self.working_memory.skill_version}.py"
            with open(skill_path, 'w') as f:
                f.write(self.working_memory.incremental_skill)
        
        # 更新索引
        self._update_index(name, safe_name, save_dir)
        
        return save_dir
    
    def _sanitize_name(self, name: str) -> str:
        """标准化名称"""
        # 转小写，替换空格为下划线
        safe = name.lower().replace(" ", "_").replace("-", "_")
        # 移除特殊字符
        safe = re.sub(r'[^\w]', '', safe)
        return safe
```

### 4.2 加载历史记忆

```python
    def load_memory(self, name: str) -> WorkingMemory:
        """加载命名的工作记忆"""
        safe_name = self._sanitize_name(name)
        memory_path = f"workspace/working_memory/named/{safe_name}/memory.json"
        
        if not os.path.exists(memory_path):
            raise FileNotFoundError(f"未找到工作记忆: {name}")
        
        with open(memory_path, 'r') as f:
            data = json.load(f)
        
        # 更新last_used
        self._update_last_used(name)
        
        return WorkingMemory.from_dict(data)
    
    def list_memories(self, data_type: str = None) -> List[Dict]:
        """列出所有命名的工作记忆"""
        with open("workspace/memory_index.json", 'r') as f:
            index = json.load(f)
        
        memories = index['memories']
        
        # 按数据类型过滤
        if data_type:
            memories = [m for m in memories if m['data_type'] == data_type]
        
        # 按最后使用时间排序
        memories.sort(key=lambda x: x['last_used'], reverse=True)
        
        return memories
```

### 4.3 相似度匹配

```python
    def find_similar_memories(self, current_data_type: str, 
                              current_schema: Dict) -> List[Dict]:
        """
        查找相似的历史任务
        
        Returns:
            按相似度排序的记忆列表
        """
        all_memories = self.list_memories()
        
        scored_memories = []
        for memory in all_memories:
            score = self._calculate_similarity(
                current_data_type, current_schema,
                memory['data_type'], memory.get('schema', {})
            )
            if score > 0.5:  # 阈值
                scored_memories.append({**memory, 'similarity': score})
        
        # 按相似度排序
        scored_memories.sort(key=lambda x: x['similarity'], reverse=True)
        
        return scored_memories[:5]  # 返回Top 5
    
    def _calculate_similarity(self, type1: str, schema1: Dict,
                             type2: str, schema2: Dict) -> float:
        """计算两个任务的相似度"""
        score = 0.0
        
        # 数据类型相似
        if type1 == type2:
            score += 0.4
        elif self._is_similar_type(type1, type2):  # 如alipay和wechat
            score += 0.3
        
        # 字段相似
        fields1 = set(schema1.get('fields', []))
        fields2 = set(schema2.get('fields', []))
        if fields1 and fields2:
            intersection = len(fields1 & fields2)
            union = len(fields1 | fields2)
            score += 0.6 * (intersection / union) if union > 0 else 0
        
        return min(score, 1.0)
```

### 4.4 Prompt构建（跨任务复用）

```python
class CrossTaskPromptBuilder:
    """跨任务Prompt构建器"""
    
    def build_with_memory(self, user_input: str, 
                         current_memory: WorkingMemory,
                         loaded_memory: WorkingMemory = None) -> str:
        """
        构建Prompt，支持加载历史记忆
        """
        parts = []
        
        # 1. 系统指令
        parts.append(SYSTEM_PROMPT)
        
        # 2. 加载的历史记忆（如果有）
        if loaded_memory:
            parts.append("=" * 60)
            parts.append(f"【参考历史任务：{loaded_memory.name}】")
            parts.append(f"描述：{loaded_memory.description}")
            parts.append("")
            parts.append("已验证有效的方法：")
            for i, record in enumerate(loaded_memory.records, 1):
                parts.append(f"{i}. {record.summary}")
                parts.append(f"   方法：{record.algorithm}")
                if record.context.get('why_it_works'):
                    parts.append(f"   原理：{record.context['why_it_works']}")
            parts.append("=" * 60)
            parts.append("")
            parts.append("提示：以上方法经过验证，如适用请直接使用或适当调整。")
            parts.append("")
        
        # 3. 当前工作记忆
        if current_memory.records:
            parts.append("【当前任务已记录的方法】")
            for record in current_memory.records:
                parts.append(f"- {record.summary}")
            parts.append("")
        
        # 4. 最近对话
        parts.append("【最近对话】")
        # ... 最近2轮 ...
        
        # 5. 用户输入
        parts.append(f"用户：{user_input}")
        
        return "\n".join(parts)
```

---

## 5. 完整命令集

### 5.1 记忆相关命令

```
记下来 [描述]          - 保存当前分析到工作记忆
记住这个 [描述]        - 同上
查看记忆               - 列出当前任务的所有记录
查看历史任务           - 列出所有命名的工作记忆
加载记忆 <名称>        - 加载指定的历史工作记忆
删除记忆 <名称>        - 删除指定的历史工作记忆
```

### 5.2 Skill相关命令

```
生成skill             - 基于当前工作记忆生成Skill
更新skill             - 更新当前Skill版本
查看skill             - 显示当前Skill代码
测试skill             - 测试当前Skill
```

### 5.3 任务相关命令

```
new                   - 开启新任务
new <名称>            - 开启新任务并命名当前任务
切换任务 <名称>       - 切换到指定的历史任务
归档任务              - 归档当前任务
任务状态              - 显示当前任务状态
```

---

## 6. 完整用户场景

### 场景1：首次分析支付宝

```
用户: 分析这个支付宝流水
[探索40轮，记录5个方法]
用户: new
Agent: 如何处理当前工作记忆？
用户: 2（命名保存）
Agent: 起个名字：
用户: 支付宝资金分析
Agent: ✅ 已保存

用户: 生成skill
Agent: ✅ Skill "alipay_fund_analyzer" 已生成
```

### 场景2：3天后分析微信

```
用户: 分析这个微信账单
Agent: 🔍 发现历史任务"支付宝资金分析"（相似度85%）
       是否加载？
用户: 是
Agent: ✅ 已加载
       [使用支付宝的方法快速分析微信]
       
用户: 记下来：微信的特殊处理
[探索10轮]

用户: new 微信账单分析
Agent: ✅ 已保存

用户: 生成skill
Agent: ✅ 生成通用"fund_analyzer" Skill
       支持：支付宝、微信、银行流水
```

### 场景3：1周后分析银行流水

```
用户: 分析这个银行流水
Agent: 🔍 找到2个相关任务：
       1. 支付宝资金分析 (80%相似)
       2. 微信账单分析 (75%相似)
       
用户: 加载1
Agent: ✅ 已加载支付宝方法
       [分析银行流水...]
       
用户: 这个字段名不一样，我改一下
[调整字段映射]

用户: 记下来：银行流水字段映射规则
用户: new 银行流水分析
用户: 生成skill
Agent: ✅ 生成"bank_fund_analyzer"
```

---

## 7. 实施计划

### 阶段1：基础架构（3天）
- [ ] 实现WorkingMemory数据结构
- [ ] 实现JSON文件读写
- [ ] 实现记忆索引系统
- [ ] 集成到Agent Loop

### 阶段2：核心功能（3天）
- [ ] 实现"记下来"功能
- [ ] 实现命名保存
- [ ] 实现加载历史记忆
- [ ] 实现Skill渐进生成

### 阶段3：智能增强（3天）
- [ ] 实现相似度匹配
- [ ] 实现自动关联建议
- [ ] 实现智能提醒
- [ ] 实现效果保持策略

### 阶段4：任务管理（2天）
- [ ] 实现new命令
- [ ] 实现任务切换
- [ ] 实现归档功能
- [ ] 实现跨任务Skill复用

### 阶段5：测试优化（2天）
- [ ] 编写单元测试
- [ ] 集成测试
- [ ] 性能优化
- [ ] 边界情况处理

**总计：13天**

---

## 8. 差异化价值

| 功能 | 其他AI | Mini-Claw |
|-----|-------|-----------|
| 本地存储 | ❌ | ✅ |
| 可命名记忆 | ❌ | ✅ |
| 跨任务复用 | ❌ | ✅ |
| 相似度匹配 | ❌ | ✅ |
| 渐进Skill生成 | ❌ | ✅ |
| 100+轮支持 | ⚠️ | ✅ |
| 成本可控 | ⚠️ | ✅ |

**核心卖点**：
> "Mini-Claw是唯一能'记住'并'复用'分析经验的本地AI Agent"

---

## 9. 未来扩展

### V2 计划
- [ ] 向量检索（海量记忆时）
- [ ] 记忆合并（相似任务自动合并）
- [ ] 记忆分享（导出/导入工作记忆）
- [ ] 可视化记忆图谱

### V3 计划
- [ ] 自动发现记忆关联
- [ ] 基于记忆的智能推荐
- [ ] 多Agent记忆共享

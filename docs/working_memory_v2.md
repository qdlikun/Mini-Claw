# Mini-Claw 工作记忆系统 V2 - 支持100+轮对话

## 核心问题

**100轮对话 × 每轮500 token = 50,000 token**，远超LLM的4K-8K限制。

**解决方案：分层压缩 + 增量摘要**

---

## 1. 四层记忆架构（防爆炸设计）

```
┌─────────────────────────────────────────┐
│  Layer 4: Skill（长期能力）               │
│  - 已固化的可复用代码                     │
│  - 永久保存，不占用对话token              │
│  - 通过Router直接调用                     │
└─────────────────────────────────────────┘
                    ↑
         用户说"生成skill"
                    ↑
┌─────────────────────────────────────────┐
│  Layer 3: 工作记忆摘要（Working Summary） │
│  - 每10轮自动压缩成摘要                   │
│  - 只保留关键决策和发现                   │
│  - 约200-500 token                        │
└─────────────────────────────────────────┘
                    ↑
         每10轮自动触发 / 用户说"记下来"
                    ↑
┌─────────────────────────────────────────┐
│  Layer 2: 当前会话（Active Session）      │
│  - 最近5-10轮对话                         │
│  - 保持上下文连贯                         │
│  - 约2000-3000 token                      │
└─────────────────────────────────────────┘
                    ↑
         正常对话流动
                    ↑
┌─────────────────────────────────────────┐
│  Layer 1: 当前轮次（Current Turn）        │
│  - 本轮输入输出                           │
│  - 临时计算结果                           │
│  - 约500-1000 token                       │
└─────────────────────────────────────────┘
```

---

## 2. 关键机制：自动分层压缩

### 2.1 压缩流程（每10轮自动执行）

```
第1-10轮: [完整对话] → 压缩 → [摘要A: 500token]
第11-20轮: [完整对话] → 压缩 → [摘要B: 500token] 
第21-30轮: [完整对话] → 压缩 → [摘要C: 500token]

对话到第30轮时，Prompt里包含：
- 摘要A + 摘要B + 摘要C = 1500 token
- 最近5轮完整对话 = 2500 token
- 本轮输入 = 500 token
- 总计 ≈ 4500 token ✓ 在限制内
```

### 2.2 压缩Prompt示例

```python
COMPRESSION_PROMPT = """
请将以下10轮对话压缩成结构化摘要，用于后续分析参考：

【原始对话】
{conversation_10_rounds}

【压缩要求】
1. 保留所有用户明确说"记下来"的内容
2. 保留关键分析决策和算法思路
3. 保留失败的尝试和教训
4. 删除具体的调试过程和重复内容
5. 输出格式：
   - 数据类型识别: xxx
   - 分析方法: xxx  
   - 关键发现: xxx
   - 待解决问题: xxx
   - 用户笔记: xxx

【输出】（控制在300字以内）
"""
```

---

## 3. Skill生成时的特殊处理

### 3.1 问题：生成Skill时需要全部记忆，会token爆炸

### 3.2 解决方案：渐进式Skill构建

不是等到最后一次性生成，而是**边探索边构建**：

```
第10轮: 基于第1-10轮 → 生成 Skill v0.1（基础框架）
第20轮: 基于Skill v0.1 + 第11-20轮 → 更新为 Skill v0.2
第30轮: 基于Skill v0.2 + 第21-30轮 → 更新为 Skill v0.3
...
第100轮: 基于Skill v0.9 + 第91-100轮 → 最终 Skill v1.0
```

### 3.3 代码实现

```python
class IncrementalSkillBuilder:
    """渐进式Skill构建器"""
    
    def __init__(self):
        self.current_skill_code = None
        self.current_skill_version = 0
        self.change_log = []
    
    def update(self, new_insights: List[str], round_num: int):
        """
        每10轮调用一次，增量更新Skill
        
        Args:
            new_insights: 最近10轮的新发现
            round_num: 当前轮数
        """
        prompt = f"""
当前Skill代码（v{self.current_skill_version}）：
```python
{self.current_skill_code or "# 初始版本，暂无代码"}
```

最近10轮的新发现：
{chr(10).join(f"- {i}" for i in new_insights)}

请基于当前Skill代码，整合新发现，生成更新后的Skill代码。
要求：
1. 保持原有功能
2. 添加新发现的功能
3. 优化代码结构
4. 添加中文注释说明变更

输出完整的Python代码：
"""
        
        new_code = llm.generate(prompt, max_tokens=3000)
        
        self.current_skill_version += 1
        self.current_skill_code = new_code
        self.change_log.append({
            "version": self.current_skill_version,
            "round": round_num,
            "changes": new_insights
        })
        
        return self.current_skill_code
    
    def finalize(self) -> str:
        """最终版本"""
        # 最后一次优化和清理
        prompt = f"""
请对以下Skill代码进行最终优化：

```python
{self.current_skill_code}
```

变更历史：
{self.change_log}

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

## 4. 用户交互流程（100轮场景）

### 4.1 典型场景：复杂资金分析

```
[第1-10轮] 探索阶段
用户: 分析这个文件
Agent: 这是支付宝流水，包含...
用户: 记下来：资金流向要按对方账户统计
Agent: ✅ 已记录
...
[第10轮自动触发] → 生成Skill v0.1（基础读取+统计框架）
Agent: 📝 已生成初版Skill，包含基础分析功能

[第11-20轮] 深化阶段  
用户: 检测一下异常交易
Agent: 发现夜间交易、整数金额...
用户: 记下来：异常检测规则
...
[第20轮自动触发] → 更新Skill v0.2（添加异常检测）
Agent: 📝 Skill已更新，新增异常检测模块

[第21-30轮] 优化阶段
用户: 把结果可视化
Agent: 生成图表...
用户: 记下来：可视化方案
...
[第30轮自动触发] → 更新Skill v0.3（添加可视化）

...

[第91-100轮] 收尾阶段
用户: 生成最终skill
Agent: 基于v0.9版本，整合最近10轮优化...
      ✅ Skill v1.0 已完成！
      功能：
      - 资金流向分析
      - 异常交易检测  
      - 数据可视化
      - 报告生成
```

### 4.2 Token使用监控

```python
class TokenMonitor:
    """监控token使用，防止爆炸"""
    
    MAX_TOKEN = 6000  # 留一些余量
    
    def __init__(self):
        self.session_history = []  # 最近5轮
        self.summaries = []        # 历史摘要
        self.estimated_tokens = 0
    
    def add_turn(self, user_input: str, agent_output: str):
        """添加一轮对话"""
        self.session_history.append({
            "user": user_input,
            "agent": agent_output
        })
        
        # 保持只有最近5轮
        if len(self.session_history) > 5:
            removed = self.session_history.pop(0)
            # 触发压缩
            if len(self.session_history) % 5 == 0:
                self._compress()
        
        self._recalculate()
    
    def _compress(self):
        """压缩历史为摘要"""
        # 调用LLM生成摘要
        summary = generate_summary(self.session_history)
        self.summaries.append(summary)
        self.session_history = []  # 清空当前会话
    
    def _recalculate(self):
        """重新计算token数"""
        # 简化的token估算
        total = 0
        for s in self.summaries:
            total += len(s) // 4  # 粗略估算
        for turn in self.session_history:
            total += (len(turn["user"]) + len(turn["agent"])) // 4
        
        self.estimated_tokens = total
        
        if total > self.MAX_TOKEN:
            logger.warning(f"Token使用接近上限: {total}/{self.MAX_TOKEN}")
            # 强制压缩
            self._compress()
    
    def build_context(self) -> str:
        """构建给LLM的上下文"""
        parts = []
        
        # 历史摘要
        if self.summaries:
            parts.append("【历史摘要】")
            for i, s in enumerate(self.summaries, 1):
                parts.append(f"阶段{i}: {s}")
        
        # 当前会话
        if self.session_history:
            parts.append("【最近对话】")
            for turn in self.session_history:
                parts.append(f"用户: {turn['user']}")
                parts.append(f"Agent: {turn['agent']}")
        
        return "\n".join(parts)
```

---

## 5. 文件存储结构

```
workspace/
├── working_memory/
│   ├── active/                    # 当前任务
│   │   ├── session.json           # 当前会话（最近5轮）
│   │   ├── summaries.json         # 历史摘要列表
│   │   ├── incremental_skill.py   # 渐进式Skill代码
│   │   └── metadata.json          # 任务元数据
│   │
│   └── archived/                  # 已归档任务
│       ├── task_20240313_001/     # 按任务归档
│       │   ├── summaries.json
│       │   ├── final_skill.py
│       │   └── conversation.log   # 完整对话记录（可选）
│       └── ...
```

---

## 6. 与现有架构集成

### 6.1 修改Agent Loop

```python
class AgentLoop:
    def __init__(self):
        self.token_monitor = TokenMonitor()
        self.skill_builder = IncrementalSkillBuilder()
        self.round_count = 0
    
    def run(self, user_input: str):
        # 1. 检查是否需要自动压缩
        if self.round_count > 0 and self.round_count % 10 == 0:
            self._auto_compress()
        
        # 2. 构建上下文（自动处理分层）
        context = self.token_monitor.build_context()
        
        # 3. 调用LLM
        prompt = f"""
{SYSTEM_PROMPT}

{context}

用户输入: {user_input}
"""
        response = llm.generate(prompt)
        
        # 4. 记录本轮
        self.token_monitor.add_turn(user_input, response)
        self.round_count += 1
        
        # 5. 检查用户指令
        if self._is_memory_command(user_input):
            self._save_to_working_memory(user_input, response)
        
        if self._is_skill_command(user_input):
            if self.round_count < 10:
                # 轮数太少，提示用户再探索一下
                return "建议再探索几轮，积累更多经验后再生成Skill"
            else:
                skill_code = self.skill_builder.finalize()
                return f"已生成Skill:\n```python\n{skill_code}\n```"
        
        return response
    
    def _auto_compress(self):
        """每10轮自动压缩"""
        # 压缩当前会话到摘要
        self.token_monitor._compress()
        
        # 同时更新渐进式Skill
        new_insights = self._extract_insights()
        self.skill_builder.update(new_insights, self.round_count)
        
        logger.info(f"第{self.round_count}轮：自动压缩完成，Skill更新至v{self.skill_builder.current_skill_version}")
```

---

## 7. 优势总结

| 特性 | 说明 |
|-----|------|
| **支持100+轮** | 分层压缩确保token始终控制在限制内 |
| **防token爆炸** | 自动压缩 + 增量Skill构建 |
| **用户友好** | 自动处理，用户只需专注分析 |
| **渐进学习** | 每10轮就能看到Skill进化 |
| **可回滚** | 保留历史版本，可以回退 |

---

## 8. 实施计划

### 阶段1：基础压缩（2天）
- 实现TokenMonitor
- 实现自动压缩逻辑
- 支持100轮对话不爆炸

### 阶段2：渐进Skill（2天）
- 实现IncrementalSkillBuilder
- 每10轮自动更新Skill
- 用户可随时查看当前Skill版本

### 阶段3：自然语言指令（1天）
- "记下来" → 保存到工作记忆
- "生成skill" → 输出最终版本
- "查看skill" → 显示当前代码

**总计：5天，支持100+轮对话，无token爆炸风险**

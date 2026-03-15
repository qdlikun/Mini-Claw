# Mini-Claw 工作记忆系统 - 增强版方案

## 核心改进点

1. **智能提示**：Agent主动提醒用户记录重要发现
2. **任务分割**：显式支持"开新任务"，保留已生成的Skill
3. **轮数管理**：超过阈值时主动建议总结或开新任务
4. **效果保持**：通过工作记忆确保长对话不"变傻"

---

## 1. 智能提示机制

### 1.1 何时提示

```python
class SmartReminder:
    """智能提醒系统"""
    
    def should_remind(self, context: dict) -> tuple[bool, str]:
        """
        判断是否应该提醒用户记录
        返回: (是否提醒, 提醒内容)
        """
        
        # 情况1：分析有突破性进展
        if self._is_breakthrough(context):
            return True, "刚才的分析方法看起来很有价值，需要记录下来吗？"
        
        # 情况2：解决了之前失败的问题
        if self._is_success_after_failure(context):
            return True, "终于成功了！这个解决方案要记下来吗？"
        
        # 情况3：轮数达到阈值
        if context['round_count'] >= 20 and context['memory_count'] == 0:
            return True, "已经探索了20轮了，有什么需要记录下来的吗？"
        
        # 情况4：生成了可用的代码
        if self._is_working_code(context):
            return True, "这段代码运行成功了，要保存到工作记忆吗？"
        
        return False, ""
    
    def _is_breakthrough(self, context) -> bool:
        """判断是否有突破性进展"""
        # 如果连续多轮失败后突然成功
        recent_failures = sum(1 for t in context['recent_turns'][:-1] 
                             if '失败' in t['agent'] or '错误' in t['agent'])
        current_success = '成功' in context['recent_turns'][-1]['agent']
        return recent_failures >= 2 and current_success
    
    def _is_success_after_failure(self, context) -> bool:
        """判断是否解决了之前的问题"""
        # 类似上面的逻辑
        pass
    
    def _is_working_code(self, context) -> bool:
        """判断是否生成了可用代码"""
        last_response = context['recent_turns'][-1]['agent']
        return '```python' in last_response and '成功' in last_response
```

### 1.2 在Agent Loop中集成

```python
class AgentLoop:
    def run(self, user_input: str) -> str:
        # ... 原有逻辑 ...
        
        # 生成响应
        response = llm.generate(prompt)
        
        # 检查是否需要智能提示
        reminder = self._check_smart_reminder(user_input, response)
        if reminder:
            response += f"\n\n💡 {reminder}"
        
        return response
    
    def _check_smart_reminder(self, user_input: str, response: str) -> Optional[str]:
        """检查是否需要提醒用户"""
        context = {
            'round_count': self.round_count,
            'memory_count': len(self.working_memory.records),
            'recent_turns': self.recent_turns,
        }
        
        should_remind, reminder_text = self.smart_reminder.should_remind(context)
        
        # 避免重复提醒（同一轮不重复）
        if should_remind and self.last_reminder_round != self.round_count:
            self.last_reminder_round = self.round_count
            return reminder_text
        
        return None
```

---

## 2. 任务分割功能

### 2.1 新增命令

```python
# 在chat模式中添加的新命令
NEW_TASK_COMMANDS = [
    r"^new$",                    # 简写
    r"^new task$",              # 完整命令
    r"^开新任务$",               # 中文
    r"^新任务$",
    r"^重新开始$",
    r"^重置$",
]
```

### 2.2 任务分割流程

```
用户: new
    ↓
Agent: 开启新任务，当前工作记忆和Skill如何处理？
       1. 保留工作记忆（继续积累）
       2. 归档工作记忆（保存为历史任务）
       3. 清空工作记忆（全新开始）
       
用户: 2
    ↓
Agent: ✅ 已归档当前任务
       📁 保存到: workspace/working_memory/archived/task_20240313_001/
       📝 包含: 5条记录, Skill v0.3
       
       新任务已开启！
       
用户: 分析这个微信账单
    ↓
Agent: [使用之前生成的alipay_analyzer Skill作为参考]
       检测到微信账单，数据格式与支付宝类似...
```

### 2.3 代码实现

```python
class TaskManager:
    """增强版任务管理器"""
    
    def new_task(self, keep_memory: bool = False, archive: bool = True) -> str:
        """
        开启新任务
        
        Args:
            keep_memory: 是否保留当前工作记忆
            archive: 是否归档当前任务
        
        Returns:
            新任务ID
        """
        # 1. 处理当前工作记忆
        if archive and self.working_memory.has_records():
            self._archive_working_memory()
        
        # 2. 创建新任务
        new_task_id = self._generate_task_id()
        
        # 3. 重置或保留工作记忆
        if not keep_memory:
            self.working_memory = WorkingMemory(task_id=new_task_id)
        else:
            self.working_memory.task_id = new_task_id
            self.working_memory.records = []  # 清空记录，但保留Skill
        
        # 4. 重置对话状态
        self.recent_turns = []
        self.round_count = 0
        
        return new_task_id
    
    def _archive_working_memory(self):
        """归档当前工作记忆"""
        archive_dir = f"workspace/working_memory/archived/{self.working_memory.task_id}"
        os.makedirs(archive_dir, exist_ok=True)
        
        # 保存工作记忆
        with open(f"{archive_dir}/working_memory.json", 'w') as f:
            json.dump(self.working_memory.to_dict(), f, indent=2)
        
        # 保存最终Skill（如果有）
        if self.working_memory.incremental_skill:
            with open(f"{archive_dir}/skill_v{self.working_memory.skill_version}.py", 'w') as f:
                f.write(self.working_memory.incremental_skill)
        
        logger.info(f"工作记忆已归档: {archive_dir}")
```

---

## 3. 轮数管理与效果保持

### 3.1 轮数阈值管理

```python
class ConversationManager:
    """对话管理器"""
    
    # 阈值设置
    REMIND_THRESHOLD = 20      # 提醒记录
    SUMMARY_THRESHOLD = 40     # 建议总结
    NEW_TASK_THRESHOLD = 80    # 建议开新任务
    MAX_ROUNDS = 100          # 强制开新任务
    
    def check_round_threshold(self, round_count: int) -> Optional[str]:
        """检查轮数阈值，返回建议"""
        
        if round_count >= self.MAX_ROUNDS:
            return "⚠️ 已达到最大轮数限制(100轮)，建议开启新任务"
        
        elif round_count >= self.NEW_TASK_THRESHOLD:
            return "💡 已经进行了80轮，建议开启新任务以保持最佳效果"
        
        elif round_count >= self.SUMMARY_THRESHOLD:
            return "📝 已经进行了40轮，建议生成Skill并开启新任务"
        
        elif round_count >= self.REMIND_THRESHOLD:
            return None  # 让SmartReminder处理
        
        return None
```

### 3.2 效果保持策略

```python
class EffectivenessKeeper:
    """保持Agent效果的策略"""
    
    def __init__(self, working_memory: WorkingMemory):
        self.wm = working_memory
    
    def build_focused_prompt(self, user_input: str, recent_turns: list) -> str:
        """
        构建聚焦的Prompt，确保效果不下降
        """
        parts = []
        
        # 1. 系统指令
        parts.append(SYSTEM_PROMPT)
        
        # 2. 强调工作记忆（用户标记的重点）
        if self.wm.records:
            parts.append("=" * 50)
            parts.append("【重要：已验证的分析方法】")
            parts.append("以下方法是用户确认有效的，请优先参考：")
            for i, record in enumerate(self.wm.records, 1):
                parts.append(f"{i}. {record.summary}")
                parts.append(f"   方法: {record.algorithm}")
                if record.code:
                    parts.append(f"   代码: {record.code[:100]}...")
            parts.append("=" * 50)
        
        # 3. 最近对话（精简）
        if recent_turns:
            parts.append("【最近对话】")
            # 只保留最近2轮，避免信息过载
            for turn in recent_turns[-2:]:
                parts.append(f"用户: {turn['user']}")
                # 只保留Agent回复的前200字
                agent_response = turn['agent'][:200]
                if len(turn['agent']) > 200:
                    agent_response += "..."
                parts.append(f"Agent: {agent_response}")
        
        # 4. 当前输入
        parts.append(f"用户: {user_input}")
        
        # 5. 效果保持提示
        parts.append("\n提示：如果上述方法中有适用的，请直接使用，不要重新探索。")
        
        return "\n".join(parts)
```

---

## 4. 与现有架构集成

### 4.1 修改CLI

```python
# cli.py

class ChatMode:
    """增强版Chat模式"""
    
    def __init__(self):
        self.agent = SmartAgent()
        self.conversation_manager = ConversationManager()
    
    def run(self):
        print("🤖 Mini-Claw Chat模式")
        print("命令: new(开新任务), memory(查看记忆), skill(生成技能), exit(退出)")
        print("-" * 50)
        
        while True:
            try:
                user_input = input("\n你: ").strip()
                
                if not user_input:
                    continue
                
                # 处理特殊命令
                if user_input.lower() in ['exit', 'quit', '退出']:
                    break
                
                elif user_input.lower() in ['new', '新任务', '开新任务']:
                    self._handle_new_task()
                    continue
                
                elif user_input.lower() in ['memory', '记忆', '查看记忆']:
                    self._show_memory()
                    continue
                
                elif user_input.lower() in ['skill', '生成skill', '生成技能']:
                    self._generate_skill()
                    continue
                
                # 正常对话
                response = self.agent.run(user_input)
                print(f"\nAgent: {response}")
                
                # 检查轮数阈值
                suggestion = self.conversation_manager.check_round_threshold(
                    self.agent.round_count
                )
                if suggestion:
                    print(f"\n{suggestion}")
                
            except KeyboardInterrupt:
                print("\n\n再见！")
                break
    
    def _handle_new_task(self):
        """处理开新任务"""
        print("\n开启新任务，当前工作记忆如何处理？")
        print("1. 保留工作记忆（继续积累）")
        print("2. 归档工作记忆（保存为历史任务）")
        print("3. 清空工作记忆（全新开始）")
        
        choice = input("选择 (1/2/3): ").strip()
        
        if choice == '1':
            new_id = self.agent.new_task(keep_memory=True)
            print(f"✅ 新任务已开启(ID: {new_id})，保留工作记忆")
        
        elif choice == '2':
            new_id = self.agent.new_task(archive=True)
            print(f"✅ 当前任务已归档，新任务已开启(ID: {new_id})")
        
        elif choice == '3':
            new_id = self.agent.new_task(keep_memory=False)
            print(f"✅ 全新任务已开启(ID: {new_id})")
```

### 4.2 修改Agent Loop

```python
class AgentLoop:
    def __init__(self):
        # ... 原有初始化 ...
        self.smart_reminder = SmartReminder()
        self.effectiveness_keeper = EffectivenessKeeper(self.working_memory)
        self.conversation_manager = ConversationManager()
    
    def run(self, user_input: str) -> str:
        # 检查是否是记忆指令
        if self._is_memory_command(user_input):
            return self._handle_memory_command(user_input)
        
        # 检查轮数限制
        if self.round_count >= self.conversation_manager.MAX_ROUNDS:
            return "⚠️ 已达到最大轮数限制(100轮)，请使用 'new' 命令开启新任务"
        
        # 构建聚焦的Prompt（效果保持）
        prompt = self.effectiveness_keeper.build_focused_prompt(
            user_input=user_input,
            recent_turns=self.recent_turns
        )
        
        # 调用LLM
        response = llm.generate(prompt)
        
        # 记录本轮
        self._record_turn(user_input, response)
        
        # 智能提示
        reminder = self._check_smart_reminder()
        if reminder:
            response += f"\n\n💡 {reminder}"
        
        return response
    
    def new_task(self, keep_memory: bool = False, archive: bool = False) -> str:
        """开启新任务"""
        # 归档（如果需要）
        if archive and self.working_memory.has_records():
            self._archive_working_memory()
        
        # 生成新任务ID
        new_task_id = generate_task_id()
        
        # 处理工作记忆
        if not keep_memory:
            self.working_memory = WorkingMemory(task_id=new_task_id)
        else:
            self.working_memory.task_id = new_task_id
            self.working_memory.records = []
        
        # 重置状态
        self.recent_turns = []
        self.round_count = 0
        self.skill_builder = SkillBuilder(self.working_memory)
        
        return new_task_id
```

---

## 5. 完整用户流程示例

### 场景：复杂资金分析（跨多个任务）

```
[任务1：支付宝分析]

用户: 分析这个支付宝流水
Agent: 正在分析...

[第15轮]
Agent: 资金流向分析完成！
用户: 记下来
Agent: ✅ 已记录：资金流向分析算法
      📝 Skill已更新至v0.1

[第28轮]
Agent: 异常检测完成！
用户: 记下来
Agent: ✅ 已记录：异常交易检测规则
      📝 Skill已更新至v0.2

[第40轮]
Agent: 💡 已经进行了40轮，建议生成Skill并开启新任务
用户: skill
Agent: ✅ Skill "alipay_analyzer" 已生成！
      功能：资金流向分析 + 异常检测
      
用户: new
Agent: 开启新任务，当前工作记忆如何处理？
      1. 保留工作记忆（继续积累）
      2. 归档工作记忆（保存为历史任务）
      3. 清空工作记忆（全新开始）
用户: 2
Agent: ✅ 当前任务已归档
      新任务已开启！

---

[任务2：微信账单分析]

用户: 分析这个微信账单
Agent: [检测到微信账单，参考alipay_analyzer Skill]
      数据格式与支付宝类似，可以使用相似的分析方法...
      [快速完成分析]

用户: 记下来：微信的特殊字段处理
Agent: ✅ 已记录
      📝 生成通用资金分析Skill v0.1

...
```

---

## 6. 实施计划（增强版）

### 阶段1：基础工作记忆（2天）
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

### 阶段4：智能增强（2天）
- [ ] 实现SmartReminder
- [ ] 实现轮数管理
- [ ] 实现效果保持策略

### 阶段5：任务分割（1天）
- [ ] 实现new命令
- [ ] 实现工作记忆归档
- [ ] 实现跨任务Skill复用

**总计：8天**

---

## 7. 优势总结

| 特性 | 说明 |
|-----|------|
| **智能提示** | Agent主动提醒记录重要发现，不怕遗漏 |
| **任务分割** | 支持开新任务，保持最佳效果 |
| **效果保持** | 100轮内不会"变傻"，始终聚焦重点 |
| **成本可控** | Token始终<8K，不会被封禁 |
| **渐进积累** | 跨任务可以复用已生成的Skill |

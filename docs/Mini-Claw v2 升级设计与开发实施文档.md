明白了。下面是一份 **单一完整文档**：既包含 **架构设计**，也包含 **AI coder 的工程任务列表、接口定义、修改点、文件职责、实施步骤**。
目标：**AI coder 拿到这一份文档即可直接开发，不需要再问你。**

---

# Mini-Claw v2 升级设计与开发实施文档

（基于现有项目的可落地改造方案）

版本：v2
目标：在 **不推翻现有项目** 的前提下升级 Mini-Claw，使其适用于 **本地数据分析 Agent**，并解决当前 **Prompt 混乱、ReAct 步骤过多、Router 不稳定** 的问题。

---

# 1 项目当前问题

当前系统存在以下问题：

### 1. Prompt 设计混乱

当前 PromptBuilder 同时承担：

* Agent Prompt
* 工具控制规则
* 数据分析逻辑

导致：

* Prompt 逻辑冲突
* LLM 行为不稳定
* 测试难以控制

---

### 2. ReAct 步骤过多

例如：

用户任务：

```text
统计 sales.csv 每个城市销售额
```

当前执行：

```
workspace_tree
file_read
python_exec
reflect
...
```

可能达到 **20+ steps**

正确方式应该是：

```
python_exec
```

一步完成。

---

### 3. Router 不稳定

当前 Router 只区分：

```
simple task
complex task
```

但实际任务类型应该是：

```
数据分析任务
系统操作任务
已学习任务
```

---

# 2 升级目标

升级目标：

1. 引入 **任务路由系统**
2. 拆分 **Prompt 系统**
3. 引入 **Script 执行模式**
4. 保留 **ReAct Agent**
5. 为 **Skill 系统**预留结构

---

# 3 升级后的系统架构

系统执行流程：

```
User Task
   │
   ▼
TaskRouter
   │
   ├── Skill Mode
   │
   ├── Script Mode
   │
   └── Agent Mode
```

执行优先级：

```
Skill > Script > Agent
```

原因：

| 模式     | 说明    |
| ------ | ----- |
| Skill  | 已学习能力 |
| Script | 数据分析  |
| Agent  | 通用任务  |

---

# 4 项目结构升级

基于现有项目结构进行调整。

新增模块：

```
mini_claw
│
├ agent
│   └ agent_engine.py
│
├ router
│   └ task_router.py
│
├ script
│   └ script_engine.py
│
├ skill
│   ├ skill_engine.py
│   └ skill_manager.py
│
├ prompt
│   ├ prompt_builder.py
│   ├ agent_prompt.py
│   ├ script_prompt.py
│   └ skill_prompt.py
│
├ memory
│   └ memory_manager.py
│
├ tools
│   └ (保持不变)
```

---

# 5 Router 模块设计

文件：

```
router/task_router.py
```

职责：

1. 判断任务类型
2. 决定执行模式

---

## Router 执行流程

```
task
 │
 ▼
match_skill
 │
 ├ yes → skill
 │
 ▼
is_data_task
 │
 ├ yes → script
 │
 ▼
agent
```

---

## Router 接口定义

```
route(task: str) -> (mode, payload)
```

返回：

| mode   | payload |
| ------ | ------- |
| skill  | skill对象 |
| script | None    |
| agent  | None    |

---

## Router 实现

```python
class TaskRouter:

    def __init__(self, skill_manager):
        self.skill_manager = skill_manager

    def route(self, task):

        skill = self.match_skill(task)

        if skill:
            return "skill", skill

        if self.is_data_task(task):
            return "script", None

        return "agent", None
```

---

## skill匹配

使用现有向量搜索。

```python
def match_skill(self, task):

    result = self.skill_manager.search(task)

    if result and result.score > 0.85:
        return result.skill

    return None
```

---

## 数据任务识别

```python
DATA_KEYWORDS = [
    "分析",
    "统计",
    "趋势",
    "图表",
    "平均",
    "汇总"
]

DATA_FILES = [
    ".csv",
    ".xlsx",
    ".xls",
    ".json"
]

def is_data_task(self, task):

    task_lower = task.lower()

    if any(k in task for k in DATA_KEYWORDS):
        return True

    if any(f in task_lower for f in DATA_FILES):
        return True

    return False
```

---

# 6 Script Engine 设计

文件：

```
script/script_engine.py
```

用途：

专门执行 **数据分析任务**

执行模式：

```
task
 ↓
LLM
 ↓
python code
 ↓
python_exec
```

---

## ScriptEngine 接口

```
run(task: str) -> result
```

---

## ScriptEngine 实现

```python
class ScriptEngine:

    def __init__(self, llm, prompt_builder):

        self.llm = llm
        self.prompt_builder = prompt_builder

    def run(self, task):

        prompt = self.prompt_builder.build_script_prompt(task)

        response = self.llm(prompt)

        action = parse_action(response)

        if action.name == "python_exec":

            result = python_exec(action.args["code"])

            return result
```

---

# 7 Agent Engine

文件：

```
agent/agent_engine.py
```

该模块 **保持现有实现**。

继续使用：

```
ReAct loop
```

执行流程：

```
goal
 ↓
LLM
 ↓
ACTION
 ↓
TOOL
 ↓
OBSERVE
```

---

# 8 Prompt 系统重构

当前 PromptBuilder 需要拆分。

---

## 新 Prompt 结构

```
prompt
│
├ prompt_builder.py
├ agent_prompt.py
├ script_prompt.py
└ skill_prompt.py
```

---

# 9 Script Prompt

文件：

```
prompt/script_prompt.py
```

用途：

让 LLM **优先生成 Python 脚本**

---

Prompt 内容：

```
你是数据分析 AI。

任务：

{task}

规则：

1 优先生成完整 Python 脚本
2 使用 pandas numpy matplotlib
3 从 workspace 读取数据
4 输出分析结果

输出格式：

THOUGHT:

ACTION:
python_exec

ARGS:
{
 "code": "python代码"
}
```

---

# 10 Agent Prompt

文件：

```
prompt/agent_prompt.py
```

内容简化。

Prompt：

```
你是一个 AI Agent。

目标：

{goal}

可用工具：

{tools}

你可以多步调用工具完成任务。
```

---

# 11 PromptBuilder 重构

文件：

```
prompt/prompt_builder.py
```

职责：

构建不同模式的 Prompt。

---

接口：

```
build_script_prompt(task)
build_agent_prompt(task, memory)
```

---

实现：

```python
class PromptBuilder:

    def build_script_prompt(self, task):

        return SCRIPT_PROMPT_TEMPLATE.format(
            task=task
        )

    def build_agent_prompt(self, task, memory):

        return AGENT_PROMPT_TEMPLATE.format(
            goal=task,
            history=memory.format_recent_steps()
        )
```

---

# 12 Skill Engine

文件：

```
skill/skill_engine.py
```

用途：

执行已存在技能。

---

Skill 文件：

```
skills/
   csv_summary.json
```

---

示例 Skill：

```
{
 "name": "csv_city_sales",
 "description": "统计城市销售额",
 "script": "python code"
}
```

---

SkillEngine：

```python
class SkillEngine:

    def run(self, skill):

        code = skill.script

        return python_exec(code)
```

---

# 13 系统执行入口

主执行流程：

```python
task = user_input()

mode, payload = router.route(task)

if mode == "skill":

    result = skill_engine.run(payload)

elif mode == "script":

    result = script_engine.run(task)

else:

    result = agent_engine.run(task)
```

---

# 14 AI coder 开发任务列表

AI coder 需要完成以下任务：

### Task 1

新增：

```
router/task_router.py
```

实现：

* route()
* match_skill()
* is_data_task()

---

### Task 2

新增：

```
script/script_engine.py
```

实现：

* run(task)

---

### Task 3

拆分 Prompt 系统：

新增：

```
prompt/script_prompt.py
prompt/agent_prompt.py
```

---

### Task 4

重构：

```
prompt/prompt_builder.py
```

新增方法：

```
build_script_prompt
build_agent_prompt
```

---

### Task 5

新增：

```
skill/skill_engine.py
skill/skill_manager.py
```

---

### Task 6

修改主入口：

加入 Router。

---

# 15 实施顺序（必须按顺序）

### Phase 1

实现：

```
TaskRouter
ScriptEngine
Script Prompt
```

目标：

解决数据分析效率问题。

---

### Phase 2

拆分：

```
PromptBuilder
Agent Prompt
```

---

### Phase 3

新增：

```
Skill Engine
Skill Manager
```

---

# 16 升级效果

升级后系统：

| 任务类型 | 执行模式   |
| ---- | ------ |
| 数据分析 | Script |
| 系统操作 | Agent  |
| 重复任务 | Skill  |

效果：

1. 数据任务速度提升 **10x**
2. Prompt 冲突消失
3. Agent 稳定性提升
4. 支持 Skill 学习

---

这份文档已经包含：

* **架构设计**
* **文件结构**
* **核心代码接口**
* **模块职责**
* **AI coder 任务列表**
* **实施顺序**

AI coder 可以 **直接按此实施开发**。

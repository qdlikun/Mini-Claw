# Mini-Claw Agent 架构说明

## 问题现状

目前项目中有**5个Agent实现**，导致架构混乱：

1. `agent_loop.py` - 基础ReAct循环
2. `enhanced_agent_loop.py` - 增强版（工作记忆）
3. `enhanced_agent_loop_v2.py` - V2版本（当前在用）
4. `smart_agent.py` - 智能选择模式
5. `code_agent.py` - 代码生成模式

**问题**：
- 功能重复，维护困难
- 用户不清楚该用哪个
- 反复修改导致bug

## 正确的简化架构

应该只有**两个入口**：

### 1. 标准模式（原有功能）
```
cli.py → task/chat → Router → Simple/Code/Skill/Agent
```

**文件**：
- `cli.py` - 命令行入口
- `router/router.py` - 任务路由
- `agent/agent_loop.py` - ReAct循环（复杂任务）

**适用场景**：
- 单次任务执行
- 不需要记忆功能
- 标准ReAct流程

### 2. 增强模式（工作记忆）
```
cli_enhanced.py → chat --enhanced → EnhancedAgentLoop
                                     ↓
                              Router判断类型
                                     ↓
                    Simple → 直接回答
                    Script → 生成并执行代码
```

**文件**：
- `cli_enhanced.py` - 增强版入口
- `agent/enhanced_agent_loop_v2.py` - 工作记忆+路由（唯一实现）

**适用场景**：
- 长对话（100+轮）
- 需要"记下来"功能
- 跨任务记忆复用

## 应该删除的冗余文件

1. `enhanced_agent_loop.py` - 被v2替代
2. `smart_agent.py` - 功能被Router替代
3. `code_agent.py` - 功能被ScriptExecutor替代

## 当前工作流程

### 标准模式（`python -m mini_claw.cli task/chat`）

```
用户输入
    ↓
TaskRouter判断类型
    ↓
├─ Simple → SimpleExecutor（工具调用）
├─ Script → ScriptExecutor（生成代码）
├─ Skill → SkillExecutor（执行Skill）
└─ Agent → AgentLoop（ReAct循环）
```

### 增强模式（`python -m mini_claw.cli_enhanced chat --enhanced`）

```
用户输入
    ↓
检查特殊命令（记下来/生成skill等）
    ↓
TaskRouter判断类型
    ↓
├─ Simple → _handle_simple_query（直接回答）
└─ Script/Agent → _handle_script_task（生成代码+执行）
    ↓
记录到工作记忆
```

## 建议的简化方案

**只保留3个文件**：

1. `agent/agent_loop.py` - 标准ReAct（复杂任务）
2. `agent/enhanced_agent_loop_v2.py` - 增强版（工作记忆+路由）
3. `router/router.py` - 任务路由

**删除**：
- `enhanced_agent_loop.py`
- `smart_agent.py`
- `code_agent.py`

**CLI入口**：
- `cli.py` - 标准模式
- `cli_enhanced.py` - 增强模式

这样架构清晰，用户只需选择：
- 要记忆功能 → `--enhanced`
- 不要记忆功能 → 标准模式

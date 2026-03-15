# Mini-Claw 整改工作计划

> 版本：v1.0  
> 日期：2026-03-15  
> 合并来源：代码质量评估报告 + 架构问题报告

---

## 一、问题汇总

### 🔴 P0 - 严重问题（必须立即修复）

| # | 问题 | 来源 | 影响 |
|---|------|------|------|
| 1 | 重复的执行器（ReactExecutor 未删除） | 架构报告 | 代码混乱，维护困难 |
| 2 | Router 层次混乱（TaskRouter 未使用） | 架构报告 | 代码混乱 |
| 3 | 任务类型定义不一致 | 架构报告 | 功能异常 |
| 4 | Router 快速路径不完整 | 架构报告 | 用户体验差 |
| 5 | 新模块未集成（ToolRegistry, TraceLogger） | 质量报告 | 功能缺失 |

### 🟡 P1 - 中等问题（应该尽快修复）

| # | 问题 | 来源 | 影响 |
|---|------|------|------|
| 6 | 测试文件散乱（20个在根目录） | 架构报告 | 项目结构混乱 |
| 7 | shell=True 安全风险 | 质量报告 | 安全隐患 |
| 8 | handler 返回值不一致 | 质量报告 | 调用方处理困难 |
| 9 | 硬编码 Windows 命令 | 质量报告 | 跨平台兼容性 |

### 🟢 P2 - 轻微问题（可以后续优化）

| # | 问题 | 来源 | 影响 |
|---|------|------|------|
| 10 | 导入位置不规范 | 质量报告 | 代码规范 |
| 11 | 硬编码字符串 | 质量报告 | 可维护性 |
| 12 | 缺少资源限制 | 质量报告 | 安全性 |
| 13 | 测试覆盖不完整 | 质量报告 | 质量保证 |

---

## 二、整改计划

### 阶段一：架构清理（预计 1 小时）

#### 任务 1.1：删除废弃的 ReactExecutor

**问题**：`executor/react_executor.py` 已被 `AgentLoop` 替代，但未删除。

**操作**：
1. 删除文件 `mini_claw/executor/react_executor.py`
2. 修改 `mini_claw/executor/__init__.py`，移除 ReactExecutor 导出
3. 检查是否有其他文件引用，确认无依赖后删除

**验证**：
```bash
grep -r "ReactExecutor" mini_claw/ --include="*.py"
# 应该没有结果
```

---

#### 任务 1.2：删除废弃的 TaskRouter

**问题**：`router/router.py` 中的 `TaskRouter` 未被使用。

**操作**：
1. 检查 `router/router.py` 中是否有其他被使用的类
2. 如果只有 `TaskRouter`，删除整个文件
3. 修改 `mini_claw/router/__init__.py`，移除 TaskRouter 导出

**验证**：
```bash
grep -r "TaskRouter" mini_claw/ --include="*.py"
# 应该没有结果
```

---

#### 任务 1.3：统一任务类型定义

**问题**：`memory` 和 `skill_generation` 任务类型在 `router_prompt.py` 中未定义，但 `HybridRouter` 会返回这些类型。

**方案选择**：
- **方案 A**：在 `router_prompt.py` 中添加 `memory` 和 `skill_generation` 类型定义
- **方案 B**：将 `memory` 和 `skill_generation` 的快速路径移到 `cli_v3.py` 中处理

**推荐方案 A**：

修改 `mini_claw/prompt/router_prompt.py`，在任务类型定义中添加：

```python
【任务类型定义】

1. **chat** - 纯对话
   ...

7. **memory** - 记忆操作
   - 用户要求保存方法、记录信息
   - 示例："记下来这个方法"、"保存这个方法"

8. **skill_generation** - 技能生成
   - 用户要求生成新的技能
   - 示例："生成skill xxx"

9. **unclear** - 无法判断
   ...
```

---

#### 任务 1.4：完善 Router 快速路径

**问题**：`HybridRouter` 快速路径不完整，"查找csv文件"等简单任务走 LLM 判断可能失败。

**修改文件**：`mini_claw/router/llm_router.py`

**修改内容**：在 `HybridRouter.route()` 方法中添加快速路径：

```python
def route(self, user_input: str) -> RouterDecision:
    user_lower = user_input.lower().strip()
    
    # 快速路径：纯问候语
    greetings = ["你好", "您好", "hello", "hi", "在吗", "嗨"]
    if any(user_lower == g or user_lower.startswith(g + " ") or user_lower.startswith(g + "，") 
           for g in greetings):
        return RouterDecision(task_type="chat", confidence=0.95, reasoning="纯问候语")
    
    # 快速路径：记下来
    if "记下来" in user_lower or ("保存" in user_lower and "方法" in user_lower):
        return RouterDecision(task_type="memory", confidence=0.95, reasoning="用户要求保存方法")
    
    # 快速路径：生成skill
    if user_lower.startswith("生成skill"):
        return RouterDecision(task_type="skill_generation", confidence=0.95, reasoning="用户要求生成技能")
    
    # 【新增】快速路径：简单文件操作
    simple_patterns = [
        (r'查找.*?csv', "simple"),
        (r'查找.*?txt', "simple"),
        (r'查找.*?py', "simple"),
        (r'查找.*?json', "simple"),
        (r'搜索.*?文件', "simple"),
        (r'列出.*?目录', "simple"),
        (r'查看.*?目录', "simple"),
        (r'查看.*?文件', "simple"),
    ]
    
    import re
    for pattern, task_type in simple_patterns:
        if re.search(pattern, user_lower):
            return RouterDecision(task_type=task_type, confidence=0.90, reasoning=f"匹配快速路径: {pattern}")
    
    # 其他情况使用 LLM 判断
    return self.llm_router.route(user_input)
```

---

### 阶段二：模块集成（预计 30 分钟）

#### 任务 2.1：集成 ToolRegistry

**问题**：`ToolRegistry` 模块已实现，但 `agent_loop.py` 仍使用硬编码字典。

**修改文件**：`mini_claw/agent/agent_loop.py`

**修改内容**：

1. 添加导入：
```python
from mini_claw.tools.tool_registry import ToolRegistry, ToolDefinition, ToolSchema
```

2. 在 `__init__` 中初始化：
```python
self.tool_registry = ToolRegistry()
self._register_tools()
```

3. 添加 `_register_tools()` 方法（参考升级文档 5.1 节）

4. 修改 `_execute_action()` 方法使用 ToolRegistry

---

#### 任务 2.2：集成 TraceLogger

**问题**：`TraceLogger` 模块已实现，但未集成到 `agent_loop.py`。

**修改文件**：`mini_claw/agent/agent_loop.py`

**修改内容**：

1. 添加导入：
```python
from mini_claw.utils.trace_logger import TraceLogger
```

2. 在 `__init__` 中初始化：
```python
self.trace_logger = TraceLogger(output_dir=str(LOGS_DIR / "traces"))
```

3. 在 `run()` 方法中添加追踪调用（参考升级文档 6.1 节）

---

#### 任务 2.3：使用 get_prompt_context

**问题**：`MemoryManager.get_prompt_context()` 已实现，但 `prompt_builder.py` 仍使用旧方法。

**修改文件**：`mini_claw/agent/prompt_builder.py`

**修改内容**：将 `format_recent_steps()` 调用替换为 `get_prompt_context()`

---

### 阶段三：代码规范（预计 30 分钟）

#### 任务 3.1：整理测试文件

**问题**：项目根目录有 20 个测试文件，应移动到 `tests/` 目录。

**操作**：
1. 在 `tests/` 下创建 `integration/` 目录
2. 移动根目录的 `test_*.py` 文件到 `tests/integration/`
3. 更新导入路径

**文件列表**：
```
移动前：d:\Dev\MiniClaw\MiniClaw\test_*.py (20个)
移动后：d:\Dev\MiniClaw\MiniClaw\tests\integration\test_*.py
```

---

#### 任务 3.2：修复 shell=True 风险

**问题**：`shell_executor.py` 使用 `shell=True` 存在安全风险。

**修改文件**：`mini_claw/tools/shell_executor.py`

**修改内容**：
```python
# 修改前
result = subprocess.run(command, shell=True, ...)

# 修改后
cmd_parts = self._parse_command(command)
result = subprocess.run(cmd_parts, shell=False, ...)

def _parse_command(self, command: str) -> List[str]:
    """解析命令字符串为列表"""
    import shlex
    return shlex.split(command)
```

---

#### 任务 3.3：统一 handler 返回值

**问题**：部分 handler 返回错误字符串，部分抛出异常。

**方案**：统一使用 `ToolResult` 返回

**修改文件**：`mini_claw/agent/agent_loop.py`

**修改内容**：所有 handler 方法使用 `to_observation()` 处理返回值

---

#### 任务 3.4：修复跨平台兼容性

**问题**：`pattern_matcher.py` 硬编码 Windows 命令。

**修改文件**：`mini_claw/agent/pattern_matcher.py`

**修改内容**：
```python
import platform

IS_WINDOWS = platform.system() == "Windows"

if IS_WINDOWS:
    FIND_CSV_CMD = "dir /s /b *.csv"
    FIND_TXT_CMD = "dir /s /b *.txt"
else:
    FIND_CSV_CMD = "find . -name '*.csv'"
    FIND_TXT_CMD = "find . -name '*.txt'"
```

---

#### 任务 3.5：修复代码规范问题

**问题**：
- `agent_loop.py:116` 在函数内导入
- 硬编码字符串

**修改文件**：`mini_claw/agent/agent_loop.py`

**修改内容**：
1. 将 `import time` 移到文件顶部
2. 提取硬编码字符串为常量

---

### 阶段四：验证测试（预计 30 分钟）

#### 任务 4.1：运行单元测试

```bash
pytest tests/unit/ -v
```

#### 任务 4.2：运行集成测试

```bash
pytest tests/integration/ -v
```

#### 任务 4.3：手动测试关键路径

```bash
python -m mini_claw.cli_v3 chat
# 测试输入：
# 1. "你好" -> 应该走 chat 类型
# 2. "查找csv文件" -> 应该走 simple 类型
# 3. "记下来这个方法" -> 应该走 memory 类型
```

---

## 三、时间估算

| 阶段 | 预计时间 | 优先级 |
|------|---------|--------|
| 阶段一：架构清理 | 1 小时 | P0 |
| 阶段二：模块集成 | 30 分钟 | P0 |
| 阶段三：代码规范 | 30 分钟 | P1 |
| 阶段四：验证测试 | 30 分钟 | P0 |
| **总计** | **2.5 小时** | |

---

## 四、风险评估

| 风险 | 可能性 | 影响 | 缓解措施 |
|------|--------|------|---------|
| 删除 ReactExecutor 破坏依赖 | 低 | 高 | 先 grep 检查引用 |
| 删除 TaskRouter 破坏依赖 | 低 | 高 | 先 grep 检查引用 |
| 快速路径误判 | 中 | 中 | 设置较低置信度 |
| 测试文件移动后导入失败 | 中 | 中 | 更新导入路径 |

---

## 五、预期效果

| 指标 | 整改前 | 整改后 |
|------|--------|--------|
| 废弃代码 | 2 个模块 | 0 |
| 任务类型一致性 | 不一致 | 一致 |
| Router 快速路径 | 3 种 | 10+ 种 |
| 新模块集成 | 未集成 | 已集成 |
| 测试文件位置 | 混乱 | 规范 |
| 代码安全性 | 有风险 | 改善 |

---

## 六、执行顺序

```
1. 任务 1.1 - 删除 ReactExecutor
2. 任务 1.2 - 删除 TaskRouter
3. 任务 1.3 - 统一任务类型定义
4. 任务 1.4 - 完善 Router 快速路径
5. 任务 2.1 - 集成 ToolRegistry
6. 任务 2.2 - 集成 TraceLogger
7. 任务 2.3 - 使用 get_prompt_context
8. 任务 3.1 - 整理测试文件
9. 任务 3.2 - 修复 shell=True
10. 任务 3.3 - 统一 handler 返回值
11. 任务 3.4 - 修复跨平台兼容性
12. 任务 3.5 - 修复代码规范问题
13. 任务 4.1-4.3 - 验证测试
```

---

**文档结束**

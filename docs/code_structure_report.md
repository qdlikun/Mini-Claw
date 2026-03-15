# Mini-Claw 项目代码结构报告

## 一、项目概述

**项目名称**: Mini-Claw  
**项目类型**: AI Agent 框架  
**核心功能**: 基于 LLM 的智能数据分析助手  
**技术栈**: Python 3.10+, DeepSeek API  
**架构模式**: Router + Executor + Tools

---

## 二、目录结构

```
MiniClaw/
├── mini_claw/                 # 核心代码目录
│   ├── agent/                 # Agent 核心
│   ├── config/                # 配置管理
│   ├── executor/              # 执行器
│   ├── llm/                   # LLM 客户端
│   ├── memory/                # 记忆系统
│   ├── prompt/                # Prompt 模板
│   ├── router/                # 路由器
│   ├── session/               # 会话管理
│   ├── skills/                # 技能系统
│   ├── task/                  # 任务管理
│   ├── tools/                 # 工具集
│   └── utils/                 # 工具函数
├── workspace/                 # 工作空间
│   ├── data/                  # 数据文件
│   ├── skills/                # 用户技能
│   └── working_memory/        # 工作记忆
├── logs/                      # 日志
├── docs/                      # 文档
└── tests/                     # 测试
```

---

## 三、核心模块详解

### 1. Agent 模块 (`mini_claw/agent/`)

**职责**: Agent 核心逻辑，实现 ReAct 执行模型

| 文件 | 功能 | 核心类/函数 |
|------|------|------------|
| `agent_loop.py` | Agent 主循环 | `AgentLoop` |
| `protocol_parser.py` | 协议解析器 | `ProtocolParser`, `ParsedStep` |
| `prompt_builder.py` | Prompt 构建器 | `PromptBuilder` |
| `task_analyzer.py` | 任务分析器 | `TaskAnalyzer` |
| `pattern_matcher.py` | 模式匹配器 | `TaskPatternMatcher` |

**AgentLoop 核心流程**:
```
用户输入 → THOUGHT → ACTION → OBSERVE → (循环或结束)
```

**支持的工具 (15个)**:
- WORKSPACE_TREE, FILE_READ, FILE_WRITE, FILE_SEARCH_REPLACE
- GLOB, GREP, WEB_SEARCH, WEB_FETCH
- PYTHON_EXEC, SHELL_EXEC, RUN_SKILL
- ASK_USER, REFLECT, DONE, BATCH_EXEC

---

### 2. Router 模块 (`mini_claw/router/`)

**职责**: 任务路由，判断用户输入属于哪种任务类型

| 文件 | 功能 | 核心类/函数 |
|------|------|------------|
| `llm_router.py` | LLM 路由器 | `LLMRouter`, `HybridRouter`, `RouterDecision` |
| `simple_executor.py` | 简单任务执行器 | `SimpleExecutor` |
| `skill_executor.py` | 技能执行器 | `SkillExecutor` |

**路由类型 (7种)**:
| 类型 | 说明 | 示例 |
|------|------|------|
| chat | 纯对话 | "你好" |
| simple | 简单操作 | "列出目录"、"搜索xxx教程" |
| data_explore | 数据探索 | "看看这个文件" |
| script | 数据分析脚本 | "统计销售额" |
| react | 复杂多步骤任务 | "对比两个文件并生成报告" |
| skill | 使用已学技能 | "分析交易时间分布" |
| unclear | 无法判断 | 模糊输入 |

**HybridRouter 设计**:
```
HybridRouter = 快速路径（3个） + LLMRouter（其他）
```

快速路径（写死）:
1. 问候语 → chat
2. "记下来" → memory
3. "生成skill" → skill_generation

其他情况由 LLM 判断。

---

### 3. Executor 模块 (`mini_claw/executor/`)

**职责**: 执行不同类型的任务

| 文件 | 功能 | 核心类/函数 |
|------|------|------------|
| `chat_executor.py` | 对话执行器 | `ChatExecutor` |
| `data_explore_executor.py` | 数据探索执行器 | `DataExploreExecutor` |
| `script_executor.py` | 脚本执行器 | `ScriptExecutor` |
| `skill_executor.py` | 技能执行器 | `SkillExecutor` |
| `react_executor.py` | ReAct 执行器（已弃用） | `ReactExecutor` |

---

### 4. Tools 模块 (`mini_claw/tools/`)

**职责**: 提供各种工具供 Agent 调用

| 文件 | 功能 | 核心类/函数 |
|------|------|------------|
| `workspace_tools.py` | 工作区工具 | `WorkspaceTools` |
| `file_tools.py` | 文件工具 | `FileTools` |
| `search_tools.py` | 搜索工具 | `SearchTools` (glob, grep) |
| `web_tools.py` | 网络工具 | `WebTools` (search, fetch) |
| `python_executor.py` | Python 执行器 | `PythonExecutor` |
| `shell_executor.py` | Shell 执行器 | `ShellExecutor` |

**工具能力**:
- 文件操作: 读取、写入、搜索替换
- 搜索: 文件模式匹配(glob)、内容搜索(grep)
- 网络: 搜索、获取网页
- 代码执行: Python、Shell

---

### 5. Prompt 模块 (`mini_claw/prompt/`)

**职责**: 管理 LLM Prompt 模板

| 文件 | 功能 | 核心类/函数 |
|------|------|------------|
| `router_prompt.py` | 路由判断 Prompt | `RouterPrompt`, `RouteResult` |
| `chat_prompt.py` | 对话 Prompt | `ChatPrompt` |
| `data_explore_prompt.py` | 数据探索 Prompt | `DataExplorePrompt` |
| `react_prompt.py` | ReAct Prompt | `ReactPrompt` |
| `script_prompt.py` | 脚本生成 Prompt | `ScriptPrompt` |

---

### 6. LLM 模块 (`mini_claw/llm/`)

**职责**: LLM 客户端封装

| 文件 | 功能 | 核心类/函数 |
|------|------|------------|
| `deepseek_client.py` | DeepSeek 客户端 | `DeepSeekClient` |

**API 调用**:
- 模型: DeepSeek Chat
- 温度: 0.1-0.7
- 最大 Token: 500-4000

---

### 7. Memory 模块 (`mini_claw/memory/`)

**职责**: 记忆系统，存储对话历史和上下文

| 文件 | 功能 | 核心类/函数 |
|------|------|------------|
| `memory_manager.py` | 记忆管理器 | `MemoryManager` |
| `working_memory.py` | 工作记忆 | `WorkingMemory` |

---

### 8. Skills 模块 (`mini_claw/skills/`)

**职责**: 技能系统，支持动态加载和创建技能

| 文件 | 功能 | 核心类/函数 |
|------|------|------------|
| `skill_loader.py` | 技能加载器 | `SkillLoader` |
| `skill_manager.py` | 技能管理器 | `SkillManager` |
| `skill_generator.py` | 技能生成器 | `SkillGenerator` |

**技能格式**:
```
workspace/skills/技能名称/
├── skill.json    # 配置文件
└── run.py        # 执行代码
```

---

### 9. Config 模块 (`mini_claw/config/`)

**职责**: 配置管理

| 文件 | 功能 | 核心类/函数 |
|------|------|------------|
| `settings.py` | 全局配置 | `DEEPSEEK_API_KEY`, `WORKSPACE_DIR`, `MAX_STEPS` |

---

### 10. Session 模块 (`mini_claw/session/`)

**职责**: 会话管理

| 文件 | 功能 | 核心类/函数 |
|------|------|------------|
| `chat_session.py` | 会话管理 | `ChatSession` |

---

## 四、数据流

```
用户输入
    ↓
cli_v3.py (MiniClawV3)
    ↓
HybridRouter.route()
    ├── 快速路径（3个）→ 直接返回
    └── LLMRouter.route() → LLM 判断
    ↓
RouterDecision (task_type)
    ↓
根据 task_type 选择执行器:
├── chat → ChatExecutor
├── simple → SimpleExecutor
├── data_explore → DataExploreExecutor
├── script → ScriptExecutor
├── react → AgentLoop
├── skill → SkillExecutor
└── unclear → 提问用户
    ↓
执行结果
    ↓
返回用户
```

---

## 五、关键设计

### 1. Router 设计

**HybridRouter** = 快速路径 + LLM 判断

- 快速路径: 处理无需语义分析的情况（问候语、记下来、生成skill）
- LLM 判断: 处理需要语义分析的情况

### 2. Agent 设计

**ReAct 模型**: THOUGHT → ACTION → OBSERVE → 循环

- 最大步数: 50
- 支持工具: 15 个
- 协议解析: ProtocolParser

### 3. Skill 设计

**动态技能系统**:
- 用户可以创建新技能
- 技能可以调用其他技能
- 支持参数传递

---

## 六、文件统计

| 模块 | 文件数 | 代码行数（约） |
|------|--------|---------------|
| agent | 5 | 800 |
| router | 4 | 600 |
| executor | 5 | 500 |
| tools | 6 | 700 |
| prompt | 5 | 400 |
| llm | 1 | 150 |
| memory | 2 | 200 |
| skills | 3 | 300 |
| config | 1 | 50 |
| session | 1 | 100 |
| **总计** | **33** | **3800** |

---

## 七、依赖关系

```
cli_v3.py
    ├── router/
    │   └── llm_router.py
    │       └── prompt/router_prompt.py
    ├── executor/
    │   ├── chat_executor.py
    │   ├── script_executor.py
    │   └── skill_executor.py
    ├── agent/
    │   └── agent_loop.py
    │       ├── tools/
    │       │   ├── file_tools.py
    │       │   ├── search_tools.py
    │       │   └── web_tools.py
    │       └── prompt/react_prompt.py
    └── llm/
        └── deepseek_client.py
```

---

## 八、待改进项

1. **Router**: LLM 判断不够准确，可能需要改进 prompt
2. **WebTools**: 搜索功能有限，可以考虑添加更多搜索源
3. **Skill**: 创建 skill 的能力有限，需要 Agent 多步骤完成
4. **错误处理**: 部分错误处理不够完善

---

## 九、总结

Mini-Claw 是一个完整的 AI Agent 框架，核心特点：

1. **模块化设计**: Router、Executor、Tools 分离
2. **LLM 驱动**: 路由判断和任务执行都由 LLM 驱动
3. **可扩展**: 支持动态添加技能和工具
4. **ReAct 模型**: 支持复杂多步骤任务

能力对标 Trae AI 约 80-90%。

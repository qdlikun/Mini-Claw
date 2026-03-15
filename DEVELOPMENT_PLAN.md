# Mini-Claw 开发计划

## 项目概述

- **项目名称**: Mini-Claw
- **项目类型**: CLI AI Agent
- **开发语言**: Python 3.10+
- **LLM**: DeepSeek API
- **预计代码规模**: ~2000 行
- **预计开发周期**: 4 周

## 开发阶段

### 第一阶段：基础设施（Week 1）

#### 1.1 DeepSeek Client 模块

**开发时间**: 1 天
**优先级**: P0

**功能需求**:

- 封装 DeepSeek API 调用
- 支持流式响应
- 支持错误重试机制
- 支持超时控制

**接口定义**:

```python
class DeepSeekClient:
    def __init__(self, api_key: str, model: str = "deepseek-chat")
    def generate(self, prompt: str, **kwargs) -> str
    def generate_stream(self, prompt: str, **kwargs) -> Iterator[str]
```

**测试要求**:

- [ ] API 调用测试（使用 mock）
- [ ] 错误重试测试
- [ ] 超时处理测试

**完成标准**:

- [ ] 代码实现完成
- [ ] 单元测试覆盖率 > 90%
- [ ] 工作日志更新

---

#### 1.2 Protocol Parser 模块

**开发时间**: 1 天
**优先级**: P0

**功能需求**:

- 解析 Agent 输出的协议格式
- 验证协议格式正确性
- 提取 Action 和参数

**接口定义**:

```python
class ProtocolParser:
    def parse(self, response: str) -> ParsedStep
    def validate(self, response: str) -> bool

@dataclass
class ParsedStep:
    thought: str
    action: str
    args: dict
    expect: str
```

**测试要求**:

- [ ] 正常协议解析测试
- [ ] 异常协议处理测试
- [ ] 边界情况测试

---

#### 1.3 CLI 模块

**开发时间**: 1 天
**优先级**: P0

**功能需求**:

- 支持 Task 模式: `claw task "描述"`
- 支持 Chat 模式: `claw chat`
- 支持查看版本: `claw --version`
- 支持查看帮助: `claw --help`

**接口定义**:

```python
class CLI:
    def run_task(self, goal: str)
    def run_chat(self)
    def show_version(self)
    def show_help(self)
```

**测试要求**:

- [ ] 命令解析测试
- [ ] 参数处理测试

---

### 第二阶段：基础工具（Week 1-2）

#### 2.1 Workspace Tools 模块

**开发时间**: 1 天
**优先级**: P0

**功能需求**:

- 查看目录结构 `workspace_tree`
- 验证路径是否在 workspace 内
- 路径安全检查

**接口定义**:

```python
class WorkspaceTools:
    def tree(self, path: str = "") -> list
    def validate_path(self, path: str) -> bool
    def is_safe_path(self, path: str) -> bool
```

**测试要求**:

- [ ] 目录遍历测试
- [ ] 路径验证测试
- [ ] 安全检查测试

---

#### 2.2 File Tools 模块

**开发时间**: 1 天
**优先级**: P0

**功能需求**:

- 读取文件 `file_read`
- 写入文件 `file_write`
- 文件大小检查
- 编码处理

**接口定义**:

```python
class FileTools:
    def read(self, path: str) -> str
    def write(self, path: str, content: str)
    def exists(self, path: str) -> bool
    def get_size(self, path: str) -> int
```

**测试要求**:

- [ ] 文件读写测试
- [ ] 大文件处理测试
- [ ] 编码处理测试

---

#### 2.3 Python Executor 模块

**开发时间**: 1 天
**优先级**: P0

**功能需求**:

- 执行 Python 代码
- 超时控制（30秒）
- 捕获 stdout/stderr
- 返回执行结果

**接口定义**:

```python
class PythonExecutor:
    def execute(self, code: str, timeout: int = 30) -> ExecutionResult

@dataclass
class ExecutionResult:
    stdout: str
    stderr: str
    returncode: int
    success: bool
```

**测试要求**:

- [ ] 正常执行测试
- [ ] 超时处理测试
- [ ] 错误捕获测试

---

#### 2.4 Shell Executor 模块

**开发时间**: 0.5 天
**优先级**: P1

**功能需求**:

- 执行白名单内的 Shell 命令
- 命令安全检查
- 超时控制

**接口定义**:

```python
class ShellExecutor:
    ALLOWED_COMMANDS = ['python', 'pip', 'ls', 'cat', 'grep']

    def execute(self, command: str, timeout: int = 30) -> ExecutionResult
    def is_allowed(self, command: str) -> bool
```

**测试要求**:

- [ ] 白名单验证测试
- [ ] 命令执行测试
- [ ] 禁止命令拦截测试

---

### 第三阶段：Agent 核心（Week 2-3）

#### 3.1 Agent Loop 模块

**开发时间**: 2 天
**优先级**: P0

**功能需求**:

- 实现 ReAct 循环
- 执行步数限制（50步）
- 错误处理和恢复
- 任务完成检测

**接口定义**:

```python
class AgentLoop:
    MAX_STEPS = 50

    def __init__(self, llm_client, tool_executor, memory_manager)
    def run(self, goal: str) -> TaskResult
    def step(self) -> StepResult
    def is_done(self) -> bool
```

**测试要求**:

- [ ] 完整任务执行测试
- [ ] 步数限制测试
- [ ] 错误恢复测试

---

#### 3.2 Prompt Builder 模块

**开发时间**: 1 天
**优先级**: P0

**功能需求**:

- 构建系统 Prompt
- 整合 Memory
- 整合可用 Tools
- 格式化历史记录

**接口定义**:

```python
class PromptBuilder:
    def build_system_prompt(self) -> str
    def build_task_prompt(self, goal: str) -> str
    def build_step_prompt(self, memory: Memory) -> str
    def add_tool_descriptions(self, tools: list) -> str
```

**测试要求**:

- [ ] Prompt 构建测试
- [ ] 格式正确性测试

---

#### 3.3 Memory Manager 模块

**开发时间**: 1 天
**优先级**: P0

**功能需求**:

- 短期记忆（最近10步）
- 任务摘要生成
- 知识记忆存储
- 记忆压缩

**接口定义**:

```python
class MemoryManager:
    SHORT_TERM_LIMIT = 10

    def add_step(self, step: Step, result: Result)
    def get_recent_steps(self, n: int = 10) -> list
    def generate_summary(self) -> str
    def store_knowledge(self, key: str, value: str)
    def get_knowledge(self, key: str) -> str
```

**测试要求**:

- [ ] 记忆存储测试
- [ ] 记忆检索测试
- [ ] 摘要生成测试

---

### 第四阶段：高级功能（Week 3-4）

#### 4.1 Skill Loader 模块

**开发时间**: 1 天
**优先级**: P1

**功能需求**:

- 扫描 skills/ 目录
- 解析 skill.md
- 注册 Skill
- 执行 Skill

**接口定义**:

```python
class SkillLoader:
    def scan_skills(self) -> list
    def load_skill(self, skill_path: str) -> Skill
    def register_skill(self, skill: Skill)
    def get_skill(self, name: str) -> Skill
    def run_skill(self, name: str, **kwargs) -> Result
```

**测试要求**:

- [ ] Skill 扫描测试
- [ ] Skill 加载测试
- [ ] Skill 执行测试

---

#### 4.2 Task Manager 模块

**开发时间**: 1 天
**优先级**: P1

**功能需求**:

- 任务创建和存储
- 任务状态管理
- 任务历史记录
- 任务恢复

**接口定义**:

```python
class TaskManager:
    def create_task(self, goal: str) -> Task
    def save_task(self, task: Task)
    def load_task(self, task_id: str) -> Task
    def update_status(self, task_id: str, status: str)
    def get_task_history(self) -> list
```

**测试要求**:

- [ ] 任务 CRUD 测试
- [ ] 状态流转测试
- [ ] 持久化测试

---

#### 4.3 日志系统

**开发时间**: 0.5 天
**优先级**: P1

**功能需求**:

- 记录 Agent 运行日志
- 记录 Prompt 和 Response
- 记录 Action 和 Result
- 日志轮转

**接口定义**:

```python
class Logger:
    def log_prompt(self, prompt: str)
    def log_response(self, response: str)
    def log_action(self, action: str, args: dict)
    def log_result(self, result: Result)
    def log_error(self, error: Exception)
```

**测试要求**:

- [ ] 日志写入测试
- [ ] 日志轮转测试

---

## 测试策略

### 单元测试

- 每个模块独立的单元测试
- 使用 pytest 框架
- 覆盖率要求 > 80%

### 集成测试

- 模块间协作测试
- 端到端场景测试
- 使用真实文件系统（临时目录）

### 端到端测试

- 完整任务执行测试
- 使用 mock LLM
- 验证输出结果

---

## 工作日志模板

每个模块完成后，在 `logs/work_log.md` 中记录：

```markdown
## YYYY-MM-DD HH:MM - [模块名称]

### 完成功能

- [功能点1]
- [功能点2]

### 文件清单

- [文件路径1]
- [文件路径2]

### 测试情况

- 单元测试: [X] 通过 [ ] 失败
- 集成测试: [X] 通过 [ ] 失败
- 覆盖率: [X]%

### 代码统计

- 新增代码: [X] 行
- 测试代码: [X] 行

### 遇到的问题

- [问题描述]: [解决方案]

### 状态

- [x] 已完成
- [ ] 测试中
- [ ] 有问题

---
```

---

## 里程碑

| 里程碑 | 日期        | 交付物     | 完成标准                                         |
| ------ | ----------- | ---------- | ------------------------------------------------ |
| M1     | Week 1 结束 | 基础设施   | DeepSeek Client + Protocol Parser + CLI 完成测试 |
| M2     | Week 2 结束 | 基础工具   | 所有 Tools 模块完成测试                          |
| M3     | Week 3 结束 | Agent 核心 | Agent Loop + Memory + Prompt Builder 完成测试    |
| M4     | Week 4 结束 | 完整系统   | 所有功能完成，集成测试通过                       |

---

## 风险和对策

| 风险                | 影响 | 对策                    |
| ------------------- | ---- | ----------------------- |
| DeepSeek API 不稳定 | 高   | 实现重试机制和错误处理  |
| 复杂任务执行失败    | 中   | 增加 reflect 和错误恢复 |
| 性能问题            | 中   | 添加缓存和优化          |
| Skill 兼容性问题    | 低   | 先实现原生 Skill 系统   |

---

## 开发顺序检查清单

- [ ] 1. DeepSeek Client
- [ ] 2. Protocol Parser
- [ ] 3. CLI
- [ ] 4. Workspace Tools
- [ ] 5. File Tools
- [ ] 6. Python Executor
- [ ] 7. Agent Loop
- [ ] 8. Prompt Builder
- [ ] 9. Memory Manager
- [ ] 10. Skill Loader
- [ ] 11. Task Manager
- [ ] 12. 日志系统
- [ ] 13. 集成测试

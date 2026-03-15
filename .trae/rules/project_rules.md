# Mini-Claw 项目开发规则

## 项目概述

Mini-Claw 是一个单机 CLI AI Agent 系统，使用 DeepSeek API，采用 ReAct 执行模型。

## 核心设计原则

### 1. 单 Agent 原则

- 一个 workspace 只运行一个 Agent
- 避免文件冲突和状态竞争

### 2. Human in the Loop

- 信息不确定时必须询问用户
- 高风险操作前必须获得确认
- 超过最大执行步数必须暂停

### 3. Workspace 沙盒

- AI 只能访问 `workspace/` 目录
- 禁止访问系统其他目录
- 所有文件操作必须在 workspace 内进行

### 4. 零幻觉原则

- 所有结论必须来自 OBSERVE
- 禁止假设文件存在或内容
- 必须通过工具验证所有信息

### 5. 一次一个 Action

- 每轮只执行一个 ACTION
- 等待 OBSERVE 后再决定下一步
- 禁止批量执行多个操作

## 代码规范

### 目录结构

```
mini_claw/
├── main.py                 # 程序入口
├── cli.py                  # 命令行接口
├── agent/                  # Agent 核心
│   ├── agent_loop.py       # 主循环
│   ├── prompt_builder.py   # Prompt 构建
│   └── protocol_parser.py  # 协议解析
├── memory/                 # 记忆系统
│   ├── memory_manager.py   # 内存管理
│   └── summary_manager.py  # 摘要管理
├── task/                   # 任务系统
│   ├── task_manager.py     # 任务管理
│   └── task_store.py       # 任务存储
├── skills/                 # Skill 系统
│   ├── skill_loader.py     # Skill 加载器
│   └── skill_registry.py   # Skill 注册表
├── tools/                  # 工具模块
│   ├── file_tools.py       # 文件操作
│   ├── workspace_tools.py  # 工作区操作
│   ├── python_executor.py  # Python 执行器
│   ├── shell_executor.py   # Shell 执行器
│   └── agent_tools.py      # Agent 工具
├── llm/                    # LLM 客户端
│   └── deepseek_client.py  # DeepSeek API 客户端
├── config/                 # 配置
│   └── settings.py         # 全局设置
├── workspace/              # 工作目录
│   ├── data/               # 数据文件
│   ├── output/             # 输出文件
│   └── temp_code/          # 临时代码
├── tasks/                  # 任务存储
├── logs/                   # 日志文件
└── tests/                  # 测试目录
    ├── unit/               # 单元测试
    └── integration/        # 集成测试
```

### 命名规范

- 文件：小写下划线，如 `file_tools.py`
- 类：大驼峰，如 `DeepSeekClient`
- 函数/变量：小写下划线，如 `build_prompt`
- 常量：全大写下划线，如 `MAX_STEPS = 50`

### 代码风格

- 使用 Python 3.10+
- 类型注解必须完整
- 函数文档字符串必须包含 Args 和 Returns
- 每行不超过 100 字符

## 开发流程

### 阶段划分（严格按顺序）

#### 第一阶段：基础设施

1. DeepSeek Client
2. Protocol Parser
3. CLI

#### 第二阶段：基础工具

4. Workspace Tools
5. File Tools
6. Python Executor

#### 第三阶段：Agent 核心

7. Agent Loop
8. Prompt Builder
9. Memory Manager

#### 第四阶段：高级功能

10. Skill Loader
11. Task Manager
12. 日志系统

### 每个模块的开发要求

#### 1. 开发前

- 阅读设计文档相关章节
- 明确接口定义
- 编写测试用例（TDD）

#### 2. 开发中

- 遵循代码规范
- 保持模块独立
- 及时提交工作日志

#### 3. 开发后

- 编写单元测试（覆盖率 > 80%）
- 编写集成测试
- 更新工作日志
- 标记完成状态

## 测试规范

### 测试要求

- 每个函数必须有单元测试
- 每个模块必须有集成测试
- 关键路径必须有端到端测试

### 测试命令

```bash
# 运行所有测试
pytest tests/ -v

# 运行单元测试
pytest tests/unit/ -v

# 运行集成测试
pytest tests/integration/ -v

# 生成覆盖率报告
pytest --cov=mini_claw --cov-report=html
```

### 测试数据

- 使用 `tests/fixtures/` 存放测试数据
- 测试数据必须小而完整
- 禁止在测试中使用真实 API（使用 mock）

## 工作日志规范

### 日志位置

`logs/work_log.md`

### 日志格式

```markdown
## YYYY-MM-DD HH:MM

### 完成模块：[模块名称]

- 功能：[功能描述]
- 文件：[文件路径]
- 测试：[测试情况]
- 状态：[已完成/测试中/有问题]

### 代码统计

- 新增代码：[行数]
- 测试代码：[行数]
- 覆盖率：[百分比]

### 遇到的问题

- [问题描述和解决方案]

### 下一步计划

- [下一步任务]
```

## 通信协议

### Agent 输出格式

```
THOUGHT:
[分析]

ACTION:
[工具名称]

ARGS:
[JSON 参数]

EXPECT:
[预期结果]
```

### 系统返回格式

```
OBSERVE:
[执行结果]
```

## 支持的 Actions

- `workspace_tree` - 查看目录
- `file_read` - 读取文件
- `file_write` - 写入文件
- `python_exec` - 执行 Python
- `shell_exec` - 执行 Shell（白名单）
- `run_skill` - 运行 Skill
- `ask_user` - 询问用户
- `reflect` - 总结反思
- `DONE` - 任务完成

## 安全策略

### 允许的 Shell 命令

- `python`
- `pip`
- `ls`
- `cat`
- `grep`

### 禁止的 Shell 命令

- `rm`
- `shutdown`
- `dd`
- `mkfs`
- `sudo`
- `chmod`

### Python 执行限制

- 超时：30 秒
- 只能在 workspace 目录操作
- 禁止网络访问（可选）

## 限制参数

- 最大执行步数：50
- 短期记忆步数：10
- Python 执行超时：30 秒
- 文件大小限制：10MB

## 提交规范

### 提交信息格式

```
[模块] 简短描述

详细描述（可选）

- 功能点1
- 功能点2
```

### 示例

```
[llm] 实现 DeepSeek Client

- 支持流式响应
- 支持错误重试
- 添加单元测试
```

## 文档要求

### 必须文档化

- 模块功能说明
- 接口定义
- 使用示例
- 测试方法

### 文档位置

- 模块级：`docs/modules/[模块名].md`
- 接口级：代码中的 docstring
- 使用级：`docs/usage.md`

## 检查清单

### 模块完成检查

- [ ] 代码实现完成
- [ ] 单元测试通过
- [ ] 集成测试通过
- [ ] 文档编写完成
- [ ] 工作日志更新
- [ ] 代码审查通过

### 阶段完成检查

- [ ] 所有模块完成
- [ ] 阶段测试通过
- [ ] 文档汇总完成
- [ ] 性能基准测试

## 联系方式

- 项目负责人：[待填写]
- 技术负责人：[待填写]
- 问题反馈：GitHub Issues

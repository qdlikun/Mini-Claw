# Mini-Claw 架构升级 Spec

## Why

当前 Mini-Claw 系统存在以下核心问题：
1. `VALID_ACTIONS` 列表不完整，导致 `BATCH_EXEC` 无法被正确识别
2. 无循环检测机制，Agent 可能无限重复执行
3. 工具调用无统一协议，参数验证缺失
4. 长任务执行时 context 无限膨胀，导致 token 爆炸
5. 工具结果无结构化，Agent 无法判断执行是否成功

## What Changes

### 阶段一（P0）：基础稳定性修复
- 修复 `VALID_ACTIONS` 列表，添加 `BATCH_EXEC`
- 新增 `LoopDetector` 循环检测器
- 新增 `ToolResult` 结构化结果类型（渐进式迁移）

### 阶段二（P1）：核心能力增强
- 新增 `ToolRegistry` 统一工具注册协议
- 增强 `MemoryManager` 压缩功能
- 增强 `ProtocolParser` 容错能力

### 阶段三（P2）：工程能力提升
- 新增 `TraceLogger` 执行追踪
- 清理冗余代码文件
- 完善单元测试

## Impact

- Affected code:
  - `mini_claw/agent/protocol_parser.py` - 修复 VALID_ACTIONS
  - `mini_claw/agent/agent_loop.py` - 集成 LoopDetector、ToolRegistry、TraceLogger
  - `mini_claw/memory/memory_manager.py` - 增强压缩功能
  - `mini_claw/tools/file_tools.py` - 渐进式迁移到 ToolResult

- New files:
  - `mini_claw/agent/loop_detector.py`
  - `mini_claw/tools/base.py`
  - `mini_claw/tools/tool_registry.py`
  - `mini_claw/utils/trace_logger.py`

- Deleted files:
  - `mini_claw/cli.py`
  - `mini_claw/cli_enhanced.py`
  - `mini_claw/agent/enhanced_agent_loop_v2.py`
  - `mini_claw/router/script_executor.py`
  - `mini_claw/router/skill_executor.py`
  - `mini_claw/skills/skill_manager.py`

## ADDED Requirements

### Requirement: Loop Detection
系统应检测 Agent 是否陷入循环执行，当相同 action+args 重复超过阈值时触发干预。

#### Scenario: 检测到循环
- **WHEN** Agent 连续执行相同 action 和 args 超过 4 次
- **THEN** 系统输出循环检测警告，并引导 Agent 重新规划

#### Scenario: 正常执行
- **WHEN** Agent 执行不同 action 或不同 args
- **THEN** 系统正常执行，不触发干预

### Requirement: Structured Tool Result
工具执行结果应返回结构化对象，包含成功状态、输出内容、错误信息。

#### Scenario: 工具执行成功
- **WHEN** 工具执行成功
- **THEN** 返回 `ToolResult.success(output="...")` 格式

#### Scenario: 工具执行失败
- **WHEN** 工具执行失败
- **THEN** 返回 `ToolResult.failure(error="...", error_type=...)` 格式

### Requirement: Tool Registry
系统应提供统一的工具注册中心，支持参数验证、工具描述生成。

#### Scenario: 注册工具
- **WHEN** 调用 `registry.register(ToolDefinition(...))`
- **THEN** 工具被注册，可通过名称查找和执行

#### Scenario: 参数验证
- **WHEN** 执行工具时缺少必需参数
- **THEN** 返回验证错误信息

### Requirement: Memory Compression
当执行步骤超过限制时，系统应将旧步骤压缩为摘要，保留关键信息。

#### Scenario: 步骤压缩
- **WHEN** 执行步骤超过 `short_term_limit`
- **THEN** 旧步骤被压缩为摘要，包含关键动作和发现

### Requirement: Execution Tracing
系统应记录完整的执行轨迹，便于调试和复盘。

#### Scenario: 追踪记录
- **WHEN** Agent 执行任务
- **THEN** 每一步的思考、动作、结果被记录到追踪日志

## MODIFIED Requirements

### Requirement: VALID_ACTIONS List
`ProtocolParser.VALID_ACTIONS` 列表应包含所有可用工具名称。

**修改内容**：添加 `BATCH_EXEC` 到列表中。

### Requirement: Protocol Parser
协议解析器应支持多种输入格式。

**修改内容**：
- 优先使用正则解析（THOUGHT/ACTION/ARGS/EXPECT 格式）
- 正则解析失败时，尝试 JSON 解析作为后备方案

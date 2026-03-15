# Tasks

## 阶段一：基础稳定性修复（P0）

- [x] Task 1: 修复 VALID_ACTIONS 列表
  - [x] Task 1.1: 在 `mini_claw/agent/protocol_parser.py` 的 `VALID_ACTIONS` 列表中添加 `BATCH_EXEC`
  - [x] Task 1.2: 验证修复：运行解析测试确认 `BATCH_EXEC` 可被正确识别

- [x] Task 2: 新增 LoopDetector 循环检测器
  - [x] Task 2.1: 创建 `mini_claw/agent/loop_detector.py`，实现 `LoopDetector` 类
  - [x] Task 2.2: 在 `agent_loop.py` 中集成 `LoopDetector`
  - [x] Task 2.3: 编写单元测试 `tests/unit/test_loop_detector.py`

- [x] Task 3: 新增 ToolResult 结构化结果
  - [x] Task 3.1: 创建 `mini_claw/tools/base.py`，实现 `ToolResult` 类和 `to_observation()` 兼容层
  - [x] Task 3.2: 在 `agent_loop.py` 的 handler 中使用 `to_observation()` 兼容层
  - [x] Task 3.3: 编写单元测试 `tests/unit/test_tool_result.py`

## 阶段二：核心能力增强（P1）

- [x] Task 4: 新增 ToolRegistry 统一工具注册
  - [x] Task 4.1: 创建 `mini_claw/tools/tool_registry.py`，实现 `ToolRegistry`、`ToolDefinition`、`ToolSchema` 类
  - [x] Task 4.2: 在 `agent_loop.py` 中初始化 `ToolRegistry` 并注册所有工具
  - [x] Task 4.3: 修改 `_execute_action` 方法，优先使用 `ToolRegistry`
  - [x] Task 4.4: 编写单元测试 `tests/unit/test_tool_registry.py`

- [x] Task 5: 增强 MemoryManager 压缩功能
  - [x] Task 5.1: 在 `memory_manager.py` 中添加 `MemorySummary` 数据类
  - [x] Task 5.2: 实现 `_compress_old_steps()` 方法
  - [x] Task 5.3: 实现 `get_prompt_context()` 方法
  - [x] Task 5.4: 在 `agent_loop.py` 中使用 `get_prompt_context()` 构建 prompt
  - [x] Task 5.5: 编写压缩功能单元测试

- [x] Task 6: 增强 ProtocolParser 容错
  - [x] Task 6.1: 在 `protocol_parser.py` 中实现 `_try_parse_json()` 方法
  - [x] Task 6.2: 修改 `parse()` 方法，JSON 解析作为后备方案
  - [x] Task 6.3: 编写 JSON 解析测试用例

- [x] Task 7: 新增 TraceLogger 执行追踪
  - [x] Task 7.1: 创建 `mini_claw/utils/trace_logger.py`，实现 `TraceLogger` 类
  - [x] Task 7.2: 在 `agent_loop.py` 中集成 `TraceLogger`
  - [x] Task 7.3: 编写单元测试 `tests/unit/test_trace_logger.py`

- [x] Task 8: 清理冗余代码
  - [x] Task 8.1: 使用 grep 检查待删除文件的依赖关系
  - [x] Task 8.2: 确认无依赖后删除冗余文件
  - [x] Task 8.3: 运行测试确认删除不影响功能

- [x] Task 9: 完善单元测试
  - [x] Task 9.1: 确保所有新增模块测试覆盖率 > 80%
  - [x] Task 9.2: 运行完整测试套件 `pytest tests/ -v`

# Task Dependencies

- Task 2 依赖 Task 1（先修复基础问题）
- Task 4 依赖 Task 3（ToolRegistry 使用 ToolResult）
- Task 5 独立
- Task 6 独立
- Task 7 独立
- Task 8 依赖 Task 1-7（所有功能完成后再清理）
- Task 9 依赖 Task 1-8

# Parallelizable Work

以下任务可并行执行：
- Task 2, Task 3 可并行
- Task 5, Task 6, Task 7 可并行（在 Task 4 完成后）

# Checklist

## 阶段一：基础稳定性修复

- [x] VALID_ACTIONS 列表包含 `BATCH_EXEC`
- [x] `mini_claw/agent/loop_detector.py` 文件存在且 `LoopDetector` 类可正常导入
- [x] `LoopDetector.check()` 方法能正确检测循环
- [x] `agent_loop.py` 中集成了 `LoopDetector`
- [x] `mini_claw/tools/base.py` 文件存在且 `ToolResult` 类可正常导入
- [x] `ToolResult.success()` 和 `ToolResult.failure()` 方法正常工作
- [x] `to_observation()` 兼容层正确处理 `ToolResult` 和 `str` 两种类型

## 阶段二：核心能力增强

- [x] `mini_claw/tools/tool_registry.py` 文件存在且 `ToolRegistry` 类可正常导入
- [x] `ToolRegistry` 使用大写工具名注册和查找
- [x] `ToolRegistry.validate_args()` 能正确验证参数
- [ ] `agent_loop.py` 中 `_register_tools()` 方法注册了所有工具
- [ ] `_execute_action()` 方法优先使用 `ToolRegistry`
- [x] `MemoryManager` 包含 `MemorySummary` 数据类
- [x] `MemoryManager._compress_old_steps()` 方法正常工作
- [x] `MemoryManager.get_prompt_context()` 方法返回包含摘要的上下文
- [x] `ProtocolParser._try_parse_json()` 方法能解析 JSON 格式响应
- [x] `ProtocolParser.parse()` 方法在正则解析失败时尝试 JSON 解析

## 阶段三：工程能力提升

- [x] `mini_claw/utils/trace_logger.py` 文件存在且 `TraceLogger` 类可正常导入
- [x] `TraceLogger` 能记录执行步骤并保存到文件
- [ ] `agent_loop.py` 中集成了 `TraceLogger`
- [x] 冗余文件已删除（cli.py, cli_enhanced.py 等）
- [x] 所有单元测试通过：`pytest tests/unit/ -v`
- [x] 测试覆盖率 > 80%

## 最终验证

- [ ] 运行 `python -m mini_claw.cli_v3 chat` 能正常启动
- [ ] 执行测试任务，验证循环检测功能
- [ ] 检查 `logs/traces/` 目录生成追踪日志

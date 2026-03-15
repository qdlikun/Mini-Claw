# Mini-Claw 开发提示词

## 项目概述
Mini-Claw 是一个单机 CLI AI Agent，支持多种执行模式：
- **Smart 模式**（默认）：自动判断任务类型，选择最佳执行方式
- **ReAct 模式**：传统的 ReAct 循环（THOUGHT → ACTION → OBSERVE）
- **Code 模式**：直接生成 Python 代码执行

## 当前状态

### 已完成功能
1. ✅ **三种执行模式**：Smart、ReAct、Code
2. ✅ **跨平台支持**：Windows/Linux/macOS 自动适配 Shell 命令
3. ✅ **工具集**：
   - `workspace_tree` - 查看目录结构
   - `file_read`/`file_write` - 文件读写
   - `python_exec` - 执行 Python 代码
   - `shell_exec` - 执行 Shell 命令（白名单控制）
   - `ask_user` - 询问用户
   - `reflect` - 反思总结
   - `done` - 完成任务
   - `batch_exec` - 批量执行
4. ✅ **内置 Skill**：`data_analysis_skill` - 数据分析
5. ✅ **记忆功能**：CodeAgent 支持上下文记忆

### 已知问题
1. ⚠️ **DeepSeek API 偶尔超时** - 60秒超时设置，偶尔响应慢
2. ⚠️ **Smart 模式任务分类** - 关键词匹配可能不够准确
3. ⚠️ **Prompt 长度** - ReAct 的 Prompt 较长，可能影响响应速度

## 核心文件结构

```
mini_claw/
├── agent/
│   ├── agent_loop.py       # ReAct 主循环
│   ├── code_agent.py       # 代码生成模式
│   ├── smart_agent.py      # 智能模式（自动选择）
│   ├── prompt_builder.py   # Prompt 构建器
│   └── protocol_parser.py  # 协议解析器
├── llm/
│   └── deepseek_client.py  # DeepSeek API 客户端
├── tools/
│   ├── python_executor.py  # Python 执行器
│   ├── shell_executor.py   # Shell 执行器
│   ├── file_tools.py       # 文件工具
│   └── workspace_tools.py  # 工作区工具
├── skills/
│   └── data_analysis_skill.py  # 数据分析 Skill
└── config/
    └── settings.py         # 全局配置
```

## 测试命令

```bash
# 运行所有测试
python -m pytest tests/unit/ -q

# 运行特定测试
python -m pytest tests/unit/test_agent_loop.py -v
python -m pytest tests/unit/test_code_agent.py -v

# 启动交互模式
python main.py chat

# 启动详细模式
python main.py chat --verbose

# 直接执行任务
python main.py task "你的任务"
```

## 继续开发建议

### 高优先级
1. **优化 API 超时处理**
   - 添加更友好的超时提示
   - 考虑支持多个 LLM Provider（OpenAI、Claude 等）

2. **改进 Smart 模式**
   - 优化任务分类算法
   - 添加更多任务类型判断

3. **添加更多 Skill**
   - 文件压缩/解压
   - 图片处理
   - 网络请求

### 中优先级
4. **优化 Prompt**
   - 缩短 ReAct Prompt，提高响应速度
   - 添加更多示例

5. **错误处理**
   - 添加更详细的错误日志
   - 自动重试机制

6. **性能优化**
   - 缓存常用结果
   - 并行执行独立任务

### 低优先级
7. **UI 改进**
   - 添加进度条
   - 彩色输出

8. **配置管理**
   - 支持配置文件
   - 环境变量管理

## 关键配置

```python
# settings.py 中的关键配置
DEEPSEEK_API_KEY = "sk-..."  # API Key
DEEPSEEK_TIMEOUT = 60         # API 超时（秒）
MAX_STEPS = 50                # 最大执行步数
PYTHON_EXEC_TIMEOUT = 30      # Python 执行超时
SHELL_EXEC_TIMEOUT = 30       # Shell 执行超时
```

## 使用示例

```bash
# Smart 模式（默认）
👤 You: 查找工作区内的csv文件
⚡ 使用工具模式（快速）
✅ 任务完成: 找到文件 data/file.csv

# Code 模式
👤 You: code
🔄 切换到代码生成模式
👤 You: 分析 data/file.csv，按金额汇总
📝 使用代码生成模式（强大）
✅ 任务完成: [分析结果]

# ReAct 模式
👤 You: react
🔄 切换到 ReAct 模式
👤 You: 查看文件内容
🤖 思考中...
🎯 动作: FILE_READ
✅ 任务完成: 文件内容...
```

## 注意事项

1. **API Key**：当前使用 DeepSeek，如需切换需修改 `settings.py`
2. **工作目录**：所有文件操作都在 `workspace/` 目录下
3. **安全**：Shell 命令有白名单限制，禁止危险命令
4. **编码**：中文文件使用 `gbk` 编码

## 下一步行动

选择以下方向继续开发：

- [ ] 添加 OpenAI/Claude 支持
- [ ] 优化 Smart 模式任务分类
- [ ] 添加更多内置 Skill
- [ ] 改进错误处理和日志
- [ ] 性能优化和缓存
- [ ] UI/UX 改进

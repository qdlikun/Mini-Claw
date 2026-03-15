# Mini-Claw 智能分析助手

## 🎯 系统定位

**Mini-Claw（迷你爪）** - 业界首个支持**跨任务记忆复用**的本地AI Agent系统

> 让AI真正"记住"你的分析经验，实现"用上周的方法，分析今天的数据"

---

## 🌟 核心特性

### 1. 四维执行架构（Router系统）

Mini-Claw采用智能Router架构，根据任务类型自动选择最佳执行方式：

```
用户请求
    ↓
┌─────────────┐
│  TaskRouter │  智能路由
└─────────────┘
    ↓
    ├─→ SIMPLE（简单任务）→ 直接执行工具
    ├─→ SCRIPT（脚本任务）→ 生成Python代码
    ├─→ SKILL（技能任务）→ 调用预定义Skill
    └─→ AGENT（复杂任务）→ ReAct深度推理
```

**执行器矩阵：**

| 执行器 | 适用场景 | 特点 |
|-------|---------|------|
| **SimpleExecutor** | 文件查看、目录列出、简单搜索 | 0 LLM调用，极速响应 |
| **ScriptExecutor** | 数据处理、格式转换、统计分析 | 生成Python代码，自动执行 |
| **SkillExecutor** | 预定义任务（如支付宝分析） | 直接调用，无需推理 |
| **AgentLoop** | 复杂探索性任务 | ReAct深度推理，多步规划 |

### 2. 工作记忆系统（核心创新）

**业界首创**的本地工作记忆系统，解决AI"健忘"问题：

#### 核心能力

- ✅ **用户主导记忆** - 只有你说"记下来"才保存精华
- ✅ **可命名任务** - "支付宝资金分析"、"用户认证模块"
- ✅ **跨任务复用** - "用上周的支付宝方法分析微信账单"
- ✅ **相似度匹配** - 自动发现相关历史任务（85%相似度）
- ✅ **渐进Skill生成** - 每次记录都进化Skill版本
- ✅ **100+轮支持** - Token控制在8K内，不会"变傻"

#### 使用示例

```
【场景：3天前分析支付宝，今天分析微信】

3天前：
用户: 分析这个支付宝流水
Agent: [40轮探索，找到有效方法]
用户: 记下来：资金流向分析算法
Agent: ✅ 已记录
用户: new → 命名保存为"支付宝资金分析"

今天：
用户: 分析这个微信账单
Agent: 🔍 发现"支付宝资金分析"相似度85%
       是否加载历史记忆？
用户: 是
Agent: ✅ 已加载，使用支付宝方法快速完成分析！
```

### 3. 18种工具支持（SimpleExecutor）

覆盖日常数据分析的全部需求：

**文件操作**
- `read` / `write` - 文件读写
- `tree` / `list` - 目录查看
- `find` / `grep` - 文件搜索

**数据处理**
- `read_csv` / `read_excel` / `read_json` - 数据读取
- `dataframe_info` / `dataframe_sample` - 数据探查
- `plot` - 数据可视化

**代码执行**
- `python` - 执行Python代码
- `shell` - 执行Shell命令（白名单限制）

**系统交互**
- `ask` - 询问用户
- `reflect` - 总结反思
- `done` - 任务完成

### 4. 智能代码生成（ScriptExecutor）

针对数据处理任务，自动生成并执行Python代码：

```
用户: 统计data.csv中每个类别的平均值
    ↓
ScriptExecutor:
1. 生成代码
   ```python
   import pandas as pd
   df = pd.read_csv('data.csv')
   result = df.groupby('category')['value'].mean()
   print(result)
   ```
2. 自动执行
3. 返回结果
```

### 5. ReAct深度推理（AgentLoop）

复杂任务采用ReAct（推理+行动）模式：

```
THOUGHT: 我需要先了解数据格式，然后分析异常...
ACTION: read_csv
ARGS: {"file": "data.csv"}
EXPECT: 获取数据结构和样本

OBSERVE: [数据内容]

THOUGHT: 数据有5列，我发现金额列有异常值...
ACTION: python
ARGS: {"code": "df['amount'].describe()"}
EXPECT: 统计金额分布

...（循环直到完成）

THOUGHT: 分析完成，可以总结了
ACTION: done
ARGS: {"result": "发现3笔异常交易..."}
```

### 6. 安全与可控

**本地优先架构**
- ✅ 所有数据本地存储
- ✅ 无需云端API（除LLM调用外）
- ✅ 工作记忆完全私有

**安全限制**
- ✅ Shell命令白名单（只允许ls/cat/grep等）
- ✅ 文件访问限制（只能在workspace目录）
- ✅ Python执行超时（30秒）

**成本控制**
- ✅ Token使用优化（< 8K）
- ✅ 模板匹配减少LLM调用
- ✅ 本地缓存避免重复请求

---

## 🏗️ 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│                         CLI Layer                           │
│  ┌─────────┐ ┌─────────┐ ┌─────────────────────────────┐   │
│  │  task   │ │  chat   │ │  chat --enhanced (工作记忆)  │   │
│  └─────────┘ └─────────┘ └─────────────────────────────┘   │
└─────────────────────┬───────────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────────────┐
│                      Router Layer                           │
│                    TaskRouter                               │
│  (SIMPLE / SCRIPT / SKILL / AGENT 智能分流)                 │
└─────────────────────┬───────────────────────────────────────┘
                      │
        ┌─────────────┼─────────────┬─────────────────┐
        ▼             ▼             ▼                 ▼
┌──────────────┐ ┌──────────┐ ┌─────────────┐ ┌─────────────┐
│SimpleExecutor│ │ScriptExec│ │  SkillExec  │ │  AgentLoop  │
│  (18种工具)   │ │(代码生成)│ │ (预定义技能) │ │ (ReAct推理) │
└──────────────┘ └──────────┘ └─────────────┘ └──────┬──────┘
                                                     │
┌────────────────────────────────────────────────────┼────────┐
│                   Memory System                    │        │
│  ┌─────────────┐  ┌──────────────┐  ┌───────────┐ │        │
│  │Short-term   │  │Working Memory│  │Long-term  │ │        │
│  │(最近3轮)    │  │(用户标记重点)│  │(Skill)    │ │        │
│  └─────────────┘  └──────────────┘  └───────────┘ │        │
└────────────────────────────────────────────────────┘        │
                      │                                       │
        ┌─────────────┼─────────────┐                        │
        ▼             ▼             ▼                        │
┌──────────────┐ ┌──────────┐ ┌─────────────┐               │
│ File/Workspace│ │ Python   │ │    Shell    │               │
│    Tools      │ │ Executor │ │   Executor  │               │
└──────────────┘ └──────────┘ └─────────────┘               │
                                                            │
┌───────────────────────────────────────────────────────────┘
│                    Storage Layer
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│  │ 工作记忆存储  │  │   Skill存储   │  │   任务存储    │
│  │(named/active)│  │(skills/目录) │  │(tasks/目录)  │
│  └──────────────┘  └──────────────┘  └──────────────┘
└─────────────────────────────────────────────────────────────┘
```

---

## 💼 典型应用场景

### 场景1：财务数据分析（100+轮对话）

```
用户: 分析这个支付宝流水（1000条记录）

[第1-40轮] 探索阶段
Agent: 尝试各种分析方法...
用户: 记下来：资金流向分析算法 ✓

[第41-80轮] 深化阶段  
Agent: 发现异常交易模式...
用户: 记下来：异常检测规则 ✓

[第81-100轮] 收尾阶段
Agent: 生成可视化图表...
用户: 记下来：可视化方案 ✓

用户: new → 命名保存"支付宝资金分析"
用户: 生成skill
Agent: ✅ Skill "alipay_analyzer" 已生成！

后续使用：
用户: 分析这个微信账单
Agent: 🔍 发现相似任务，使用支付宝方法快速完成！
```

### 场景2：代码调试（Agent晕了继续）

```
[第50轮] 调试还是失败，Agent已经晕了

用户: new
Agent: 如何处理？
用户: 2（命名保存）
Agent: 起个名字：
用户: 用户认证调试v1
Agent: ✅ 已保存

[Agent重置，token清零，"刷新"了]

用户: 切换任务 用户认证调试v1
Agent: ✅ 已加载
    当前状态：
    - 已尝试：JWT方案、Session方案
    - 当前问题：Token刷新逻辑报错
    - 上次记录：使用双Token策略
    
    继续调试还是重新开始？

用户: 继续
Agent: 好的，基于之前的尝试，调整双Token策略...
```

### 场景3：批量数据处理

```
用户: 处理这个目录下的所有CSV文件

Agent: 检测到SCRIPT任务，生成代码...

生成代码：
```python
import pandas as pd
import os

results = []
for file in os.listdir('data/'):
    if file.endswith('.csv'):
        df = pd.read_csv(f'data/{file}')
        stats = df.describe()
        results.append({'file': file, 'stats': stats})

# 保存汇总
pd.DataFrame(results).to_csv('summary.csv')
```

执行完成！处理了10个文件，汇总已保存到summary.csv
```

---

## 📊 性能指标

| 指标 | 数值 | 说明 |
|-----|------|------|
| **启动时间** | < 1秒 | 本地启动，无需联网 |
| **简单任务响应** | < 100ms | 模板匹配，0 LLM调用 |
| **代码生成** | 2-5秒 | 生成+执行Python代码 |
| **复杂任务** | 10-60秒 | ReAct多步推理 |
| **记忆加载** | < 10ms | JSON文件读取 |
| **Token使用** | < 8K | 100+轮对话不超限 |
| **支持轮数** | 100+轮 | 工作记忆保持聚焦 |

---

## 🎯 差异化优势

### vs 通用AI助手（ChatGPT/Claude）

| 特性 | Mini-Claw | 通用AI |
|-----|-----------|--------|
| 本地存储 | ✅ 完整支持 | ❌ 云端限制 |
| 可命名记忆 | ✅ 支持 | ❌ 不支持 |
| 跨任务复用 | ✅ 支持 | ❌ 不支持 |
| 渐进Skill生成 | ✅ 支持 | ❌ 不支持 |
| 100+轮支持 | ✅ 不"变傻" | ⚠️ 易失忆 |
| 成本 | ✅ 本地运行 | ❌ API计费 |

### vs 传统数据分析工具

| 特性 | Mini-Claw | Excel/脚本 |
|-----|-----------|-----------|
| 智能推理 | ✅ AI驱动 | ❌ 手动操作 |
| 自然语言 | ✅ 对话交互 | ❌ 学习成本 |
| 经验复用 | ✅ 工作记忆 | ❌ 每次重来 |
| 自动化 | ✅ 自动生成代码 | ⚠️ 需编写代码 |

---

## 🚀 快速开始

### 安装

```bash
git clone https://github.com/yourusername/mini-claw.git
cd mini-claw
pip install -r requirements.txt
```

### 配置

```bash
# 设置DeepSeek API Key
export DEEPSEEK_API_KEY="your-api-key"

# 或使用 .env 文件
echo "DEEPSEEK_API_KEY=your-api-key" > .env
```

### 使用

```bash
# 方式1：单次任务
python -m mini_claw task "分析 data.csv 文件"

# 方式2：标准交互模式
python -m mini_claw chat

# 方式3：增强交互模式（推荐！支持工作记忆）
python -m mini_claw.cli_enhanced chat --enhanced
```

### 工作记忆使用示例

```bash
$ python -m mini_claw.cli_enhanced chat --enhanced

🤖 Mini-Claw 增强交互模式
============================================================
✨ 工作记忆系统已启用

👤 You: 分析这个支付宝流水
🤖 Agent: [分析结果...]

👤 You: 记下来：资金流向分析算法
🤖 Agent: ✅ 已记录，Skill更新至v1

👤 You: new
🤖 Agent: 如何处理？1.保留 2.命名保存 3.归档 4.清空
👤 You: 2
🤖 Agent: 起个名字：
👤 You: 支付宝资金分析
🤖 Agent: ✅ 已保存！

👤 You: 分析这个微信账单
🤖 Agent: 🔍 发现"支付宝资金分析"相似度85%，是否加载？
👤 You: 是
🤖 Agent: ✅ 已加载，使用支付宝方法快速完成！
```

---

## 📁 项目结构

```
mini_claw/
├── main.py                    # 程序入口
├── cli.py / cli_enhanced.py   # 命令行接口
├── agent/                     # Agent核心
│   ├── agent_loop.py          # ReAct循环
│   ├── enhanced_agent_loop.py # 增强版（工作记忆）
│   ├── smart_agent.py         # 智能Agent
│   ├── code_agent.py          # 代码生成Agent
│   └── ...
├── router/                    # Router系统
│   ├── router.py              # 任务路由
│   ├── simple_executor.py     # 18种工具执行器
│   ├── script_executor.py     # 代码生成执行器
│   └── skill_executor.py      # Skill执行器
├── memory/                    # 记忆系统
│   ├── memory_manager.py      # 短期记忆
│   └── working_memory.py      # 工作记忆（核心创新）
├── skills/                    # Skill系统
│   ├── skill_manager.py       # Skill管理
│   └── skill_registry.py      # Skill注册表
├── tools/                     # 工具模块
│   ├── file_tools.py          # 文件操作
│   ├── workspace_tools.py     # 工作区操作
│   ├── python_executor.py     # Python执行
│   └── shell_executor.py      # Shell执行
├── llm/                       # LLM客户端
│   └── deepseek_client.py     # DeepSeek API
├── config/                    # 配置
│   └── settings.py            # 全局设置
├── workspace/                 # 工作目录
│   ├── working_memory/        # 工作记忆存储
│   ├── skills/                # 生成Skill存储
│   └── ...
├── tasks/                     # 任务存储
├── logs/                      # 日志文件
└── tests/                     # 测试目录
    └── unit/
        └── test_working_memory.py  # 工作记忆测试
```

---

## 🔮 未来规划

### V2.0 计划
- [ ] 向量检索（海量记忆时）
- [ ] 记忆合并（相似任务自动合并）
- [ ] 记忆分享（导出/导入工作记忆）
- [ ] 可视化记忆图谱

### V3.0 计划
- [ ] 自动发现记忆关联
- [ ] 基于记忆的智能推荐
- [ ] 多Agent记忆共享
- [ ] 支持更多LLM模型

---

## 🤝 贡献指南

欢迎提交Issue和PR！

```bash
# 开发模式安装
pip install -e ".[dev]"

# 运行测试
pytest tests/ -v

# 代码格式化
black mini_claw/
isort mini_claw/
```

---

## 📄 许可证

MIT License

---

## 🙏 致谢

- DeepSeek - 提供强大的LLM API
- ReAct论文 - 启发Agent架构设计
- 开源社区 - 各种优秀的Python库

---

**Mini-Claw（迷你爪）**

> 小而强大，记住一切，复用经验，让AI真正成为你的智能助手！

**核心卖点：**
> "唯一能'记住'并'复用'分析经验的本地AI Agent"

---

*开发完成时间：2024年3月*  
*版本：v0.2.0*  
*状态：✅ 已发布*

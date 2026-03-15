# Mini-Claw V3 升级计划拆解

## 总览

| Phase | 内容 | 状态 | 预计时间 |
|-------|------|------|----------|
| Phase 1 | Prompt 拆分 + LLM Router + 统一执行器 | ✅ 已完成 | 2h |
| Phase 2 | CLI 入口改造 + 集成测试 | ⏳ 待开始 | 1h |
| Phase 3 | Skill 系统完善 | ⏳ 待开始 | 1h |
| Phase 4 | 整体测试验证 | ⏳ 待开始 | 1h |

---

## Phase 1: Prompt 拆分 + LLM Router + 统一执行器

### 目标
搭建核心框架，实现任务分流的基础设施。

### 任务清单

| 任务 | 文件 | 状态 |
|------|------|------|
| 创建 prompt/ 目录结构 | `mini_claw/prompt/__init__.py` | ✅ |
| 实现 RouterPrompt | `mini_claw/prompt/router_prompt.py` | ✅ |
| 实现 ScriptPrompt | `mini_claw/prompt/script_prompt.py` | ✅ |
| 实现 ChatPrompt | `mini_claw/prompt/chat_prompt.py` | ✅ |
| 实现 DataExplorePrompt | `mini_claw/prompt/data_explore_prompt.py` | ✅ |
| 实现 ReactPrompt | `mini_claw/prompt/react_prompt.py` | ✅ |
| 实现 LLMRouter | `mini_claw/router/llm_router.py` | ✅ |
| 实现 ChatExecutor | `mini_claw/executor/chat_executor.py` | ✅ |
| 实现 ScriptExecutor | `mini_claw/executor/script_executor.py` | ✅ |
| 实现 DataExploreExecutor | `mini_claw/executor/data_explore_executor.py` | ✅ |
| 实现 ReactExecutor | `mini_claw/executor/react_executor.py` | ✅ |
| 实现 SkillExecutor | `mini_claw/executor/skill_executor.py` | ✅ |

### 验收标准
- [x] 所有文件创建完成
- [ ] 模块导入无错误
- [ ] 单元测试通过

---

## Phase 2: CLI 入口改造

### 目标
修改 CLI 入口，集成新的 Router + Executor 系统。

### 任务清单

| 任务 | 文件 | 状态 |
|------|------|------|
| 创建新的 CLI 入口 | `mini_claw/cli_v3.py` | ⏳ |
| 集成 LLMRouter | - | ⏳ |
| 集成各 Executor | - | ⏳ |
| 实现交互循环 | - | ⏳ |
| 处理用户提问场景 | - | ⏳ |

### 验收标准
- [ ] `claw task "你好"` 走 chat 通道
- [ ] `claw task "统计xxx.csv"` 走 script 通道
- [ ] `claw task "看看这个文件"` 走 data_explore 通道
- [ ] 模糊输入能正确提问

---

## Phase 3: Skill 系统完善

### 目标
完善 Skill 的生成、存储、复用流程。

### 任务清单

| 任务 | 文件 | 状态 |
|------|------|------|
| 完善 SkillManager | `mini_claw/skills/skill_manager.py` | ⏳ |
| 实现 Skill 生成器 | `mini_claw/skills/skill_generator.py` | ⏳ |
| 实现从记忆生成 Skill | - | ⏳ |
| 实现 Skill 相似度匹配 | - | ⏳ |

### 验收标准
- [ ] 用户说"记下来"能保存方法
- [ ] 用户说"生成 skill"能创建 Skill
- [ ] 后续能复用 Skill

---

## Phase 4: 整体测试验证

### 目标
用真实场景验证系统稳定性。

### 测试场景

| 场景 | 输入 | 期望结果 |
|------|------|---------|
| 纯对话 | "你好" | chat 通道，直接回答 |
| 数据探索 | "看看这个支付宝文件" | data_explore 通道，给分析建议 |
| 数据统计 | "统计资金流出 top10" | script 通道，写代码执行 |
| 复杂报告 | "生成分析报告" | react 通道，多步骤执行 |
| 模糊输入 | "帮我搞一下" | 提问澄清 |
| Skill 复用 | "使用支付宝分析 skill" | skill 通道，直接执行 |

### 验收标准
- [ ] 所有测试场景通过
- [ ] 无 LLM 输出格式错误
- [ ] 无无限循环
- [ ] 错误能正确处理

---

## 风险与应对

| 风险 | 影响 | 应对措施 |
|------|------|---------|
| LLM 判断不准 | 任务分流错误 | 调整 RouterPrompt，增加示例 |
| 代码执行失败 | 数据分析失败 | 自动修复机制，最多 2 次 |
| Prompt 冲突 | 输出不稳定 | 严格隔离，独立测试 |

---

**更新时间：2026-03-14**

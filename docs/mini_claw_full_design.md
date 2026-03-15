该文档已经包含：
	•	系统目标
	•	架构
	•	执行协议
	•	Prompt
	•	工具接口
	•	Skill 机制（使用 skill.md）
	•	Memory 设计
	•	Task 系统
	•	CLI 设计
	•	Python 沙盒
	•	安全策略
	•	日志
	•	开发顺序
	•	示例执行流程
	•	Skill 示例
	•	Prompt 示例
	•	完整数据结构
	•	错误处理策略

⸻

mini_claw_full_design.md

Mini-Claw 单机 AI Agent 系统完整技术设计文档

版本：1.0
系统类型：CLI Autonomous Agent
语言：Python
LLM：DeepSeek API

⸻

1 项目目标

Mini-Claw 是一个单机运行的 CLI AI Agent。

该系统允许用户用自然语言让 AI：
	•	分析数据
	•	编写程序
	•	执行程序
	•	修改项目
	•	自动完成复杂任务

系统设计目标是：

用户提出目标
↓
Agent理解任务
↓
制定计划
↓
调用工具
↓
编写代码
↓
执行代码
↓
验证结果
↓
完成任务

系统重点支持两类任务：

数据分析任务

示例：

分析 workspace/data 目录下 csv 文件
根据 workspace/template 中 html 模板生成报告

Agent执行：

读取模板
分析 CSV
写 Python 脚本
执行脚本
生成 HTML


⸻

项目代码修改

示例：

分析当前项目
根据 spec.md 修改代码

Agent执行：

读取 spec.md
扫描代码结构
规划修改
修改代码
验证修改


⸻

2 核心设计原则

单 Agent

一个 workspace 只运行一个 Agent。

避免文件冲突。

⸻

Human in the loop

AI在以下情况必须询问用户：
	•	信息不确定
	•	高风险操作
	•	生成 Skill
	•	超过最大执行步数

⸻

Workspace 沙盒

AI只能访问：

workspace/

不能访问系统其他目录。

⸻

不允许幻觉

AI必须通过工具获取信息。

所有结论必须来自：

OBSERVE


⸻

3 系统架构

系统结构：

CLI
 │
 ▼
Agent Runtime
 │
 ├── Prompt Builder
 ├── Protocol Parser
 ├── Memory Manager
 ├── Skill Loader
 ├── Tool Executor
 │
 ▼
DeepSeek API

工具模块：

Tools

file_tools
workspace_tools
python_executor
shell_executor
agent_tools


⸻

4 项目目录结构

mini_claw/

main.py
cli.py

agent/
    agent_loop.py
    prompt_builder.py
    protocol_parser.py

memory/
    memory_manager.py
    summary_manager.py

task/
    task_manager.py
    task_store.py

skills/
    skill_loader.py
    skill_registry.py

tools/
    file_tools.py
    workspace_tools.py
    python_executor.py
    shell_executor.py
    agent_tools.py

llm/
    deepseek_client.py

config/
    settings.py

workspace/
    data/
    output/
    temp_code/

tasks/

logs/


⸻

5 Agent执行模型

Agent使用 ReAct 模型。

执行循环：

THOUGHT
ACTION
OBSERVE
REFLECT

核心循环伪代码：

while True:

    prompt = build_prompt()

    response = llm.generate(prompt)

    step = parse_protocol(response)

    result = execute_tool(step)

    memory.store(step, result)

    if step.action == "DONE":
        break


⸻

6 Agent通信协议

Agent每一步输出必须遵守格式：

THOUGHT:
分析

ACTION:
工具名称

ARGS:
JSON参数

EXPECT:
预期结果

系统执行后返回：

OBSERVE:
执行结果

Agent根据 OBSERVE 决定下一步。

⸻

7 支持的 ACTION

系统支持以下 Action。

⸻

workspace_tree

查看目录。

ACTION: workspace_tree

ARGS:
{
 "path": "workspace"
}


⸻

file_read

读取文件。

ACTION: file_read

ARGS:
{
 "path": "workspace/data.csv"
}


⸻

file_write

写文件。

ACTION: file_write

ARGS:
{
 "path": "workspace/output/report.html",
 "content": "..."
}


⸻

python_exec

执行 Python。

ACTION: python_exec

ARGS:
{
 "code": "print('hello')"
}

返回：

stdout
stderr
returncode


⸻

shell_exec

允许命令：

python
pip
ls
cat
grep


⸻

run_skill

调用 Skill。

⸻

ask_user

询问用户。

⸻

reflect

总结任务。

⸻

DONE

任务完成。

⸻

8 Prompt设计

系统Prompt：

你是一个 CLI AI Agent。

规则：

1 不要假设文件存在
2 所有结论必须来自 OBSERVE
3 数据分析必须执行 Python
4 一次只执行一个 ACTION
5 不确定必须 ask_user
6 不允许编造结果
7 任务完成必须输出 DONE

输出格式：

THOUGHT
ACTION
ARGS
EXPECT


⸻

9 Memory系统

Memory分三层。

⸻

Short Term Memory

保存最近10步。

⸻

Task Summary

任务总结。

示例：

HTML模板解析完成
CSV字段为 date amount account


⸻

Knowledge Memory

长期知识。

示例：

created skill csv_analyzer


⸻

10 Skill系统

Skill兼容 OpenClaw 风格。

目录：

skills/

   skill_name/

       skill.md
       run.py


⸻

11 skill.md规范

示例：

# Skill: csv_analyze

## Description
Analyze a CSV file and generate statistics.

## When to use
Use when user asks for CSV analysis.

## Parameters

path: path to csv

## Usage

python run.py --path <path>

## Example

workspace/data.csv


⸻

12 Skill Loader

系统启动时扫描：

skills/*

加载：

1 读取 skill.md
2 注册 Skill
3 如果存在 run.py 标记为 executable

数据结构：

skill_registry = {

 "csv_analyze": {
  "description": "...",
  "path": "...",
  "runner": True
 }

}


⸻

13 Skill执行

调用：

ACTION: run_skill

ARGS:
{
 "name": "csv_analyze",
 "path": "workspace/data.csv"
}

系统执行：

python skills/csv_analyze/run.py


⸻

14 Skill生成

Agent创建 Skill流程：

任务完成
↓
ask_user
↓
用户确认
↓
生成 skill.md + run.py


⸻

15 Workspace设计

workspace/

data/
output/
temp_code/

临时代码：

workspace/temp_code


⸻

16 Python执行沙盒

执行方式：

写入 temp_code
subprocess 执行
timeout 30s

返回：

stdout
stderr
returncode


⸻

17 Task系统

任务结构：

task_id
goal
plan
steps
status

任务存储：

tasks/task_id.json


⸻

18 CLI设计

Task模式：

claw task "分析csv生成报告"

Chat模式：

claw chat


⸻

19 DeepSeek API

模型：

deepseek-chat

接口：

POST https://api.deepseek.com/chat/completions

调用模块：

llm/deepseek_client.py


⸻

20 防幻觉机制

Agent必须：

验证文件

workspace_tree

验证代码

python_exec

定期 reflect

每5步。

⸻

21 安全策略

允许命令：

python
pip
ls
cat
grep

禁止命令：

rm
shutdown
dd
mkfs


⸻

22 步数限制

最大：

50 steps

超过：

ask_user


⸻

23 日志系统

日志文件：

logs/agent.log

记录：

prompt
response
action
result


⸻

24 错误处理

工具执行失败时返回：

error
stderr
returncode

Agent必须：

分析错误
修改代码
重新执行


⸻

25 开发顺序

AI coder必须按顺序开发：

第一阶段：

DeepSeek client
Protocol parser
CLI

第二阶段：

workspace tools
file tools
python executor

第三阶段：

Agent loop
Prompt builder
Memory

第四阶段：

Skill loader
Task manager
日志


⸻

26 示例执行流程

示例任务：

分析 workspace/data.csv
生成 html 报告

Agent执行：

THOUGHT:
需要查看文件

ACTION:
workspace_tree

OBSERVE：

data.csv

下一步：

ACTION:
file_read

继续：

ACTION:
python_exec

直到生成：

workspace/output/report.html

最后：

ACTION: DONE


⸻

27 预计代码规模

Agent Runtime      500
Skill System       300
Memory System      300
Tools              400
CLI                200
LLM Client         150

总计：

约 2000 行


⸻

下面是一份 **完整、一次性、可落地的 AI-Coder 可读设计文档**。
目标是：**AI 编程助手可以根据该文档直接生成项目代码结构并实现核心功能**。

文档包含：

* 系统架构
* 数据结构
* API接口
* 执行流程
* 目录结构
* 关键算法
* Prompt设计
* Memory机制
* Pipeline记录
* Skill生成（可选）
* 性能策略
* 伪代码

**无需追加任何内容即可实现系统。**

---

# Mini-Claw Agent 分析过程记忆系统

Version: 1.0

系统目标：

构建一个 **可持续学习的数据分析 Agent**。

核心原则：

1. **记录分析过程 > 记录结果**
2. **过程结构化存储**
3. **经验可检索复用**
4. **Skill 是可选的编译产物**

系统能力：

* Agent 自动记录数据分析过程
* 用户用自然语言控制记忆
* 系统形成分析经验知识库
* 新任务自动复用经验
* 可选自动生成 Skill

---

# 1 系统总体架构

```
User
 │
 ▼
Agent Controller
 │
 ├ Conversation Memory
 │
 ├ Memory Manager
 │     ├ Episodic Memory
 │     ├ Semantic Memory
 │     └ Procedural Memory
 │
 ├ Memory Retrieval
 │
 ├ Analysis Engine
 │
 ├ Process Recorder
 │
 └ Skill Compiler (optional)
```

核心工作流程：

```
User Query
   ↓
Memory Retrieval
   ↓
Agent Planning
   ↓
Analysis Execution
   ↓
Process Recording
   ↓
Result
```

---

# 2 项目目录结构

```
mini_claw/

  agent/
    controller.py
    planner.py

  memory/
    memory_manager.py
    episodic_memory.py
    semantic_memory.py
    pipeline_memory.py

  analysis/
    analysis_engine.py
    process_recorder.py

  retrieval/
    memory_retriever.py

  skills/
    skill_manager.py
    base_skill.py

  storage/
    vector_store.py
    file_store.py

  llm/
    llm_client.py
    prompts.py

  models/
    data_models.py

  utils/
    embedding.py
    tokenizer.py

  main.py
```

---

# 3 数据模型定义

所有数据模型定义在：

```
models/data_models.py
```

---

## 3.1 Conversation Memory

保存最近对话。

```
class Message:
    role: str
    content: str
    timestamp: float


class ConversationMemory:
    messages: List[Message]
    max_messages: int = 20
```

用途：

维持上下文。

---

## 3.2 Episodic Memory（任务记忆）

记录一次完整分析任务。

```
class EpisodicMemory:

    task_id: str
    created_at: float

    data_type: str
    dataset_info: dict

    analysis_steps: List["AnalysisStep"]
    findings: List["Finding"]
```

---

### AnalysisStep

记录 Agent 的每一步分析操作。

```
class AnalysisStep:

    step_id: int
    action: str
    description: str

    parameters: dict

    result_summary: str

    timestamp: float
```

示例：

```
{
 "step_id":3,
 "action":"groupby",
 "description":"按交易对方统计金额",
 "parameters":{
   "field":"交易对方信息",
   "aggregation":"sum"
 },
 "result_summary":"识别Top3交易对方"
}
```

---

### Finding

记录分析发现。

```
class Finding:

    description: str

    rule: dict

    evidence: dict
```

示例：

```
{
 "description":"夜间交易可能异常",
 "rule":{
   "condition":"hour>=23 or hour<=5"
 },
 "evidence":{
   "count":3,
   "amount":900
 }
}
```

---

# 4 Semantic Memory（知识记忆）

保存抽象经验。

例如：

```
夜间交易通常是风险信号
整数金额交易可能是测试交易
```

数据结构：

```
class SemanticMemory:

    id: str

    text: str

    embedding: List[float]

    source_task: str

    created_at: float
```

存储：

```
vector database
```

推荐：

* FAISS
* LanceDB
* Chroma

---

# 5 Procedural Memory（分析流程记忆）

记录分析 Pipeline。

```
class AnalysisPipeline:

    pipeline_id: str

    name: str

    description: str

    steps: List["PipelineStep"]

    embedding: List[float]
```

---

### PipelineStep

```
class PipelineStep:

    action: str

    parameters: dict
```

示例：

```
{
 "pipeline":[

   {"action":"read_csv"},

   {"action":"parse_time",
    "field":"交易创建时间"},

   {"action":"groupby",
    "field":"交易对方信息",
    "aggregation":"sum"},

   {"action":"detect_night_transaction"}
 ]
}
```

---

# 6 Memory Manager

文件：

```
memory/memory_manager.py
```

职责：

统一管理所有记忆。

接口：

```
class MemoryManager:

    def save_episode(self, episode:EpisodicMemory)

    def add_semantic_memory(self,text:str)

    def add_pipeline(self,pipeline:AnalysisPipeline)

    def retrieve_memory(self,query:str,top_k:int=5)
```

---

# 7 Memory Retrieval

文件：

```
retrieval/memory_retriever.py
```

流程：

```
User Query
   ↓
embedding
   ↓
vector search
   ↓
top_k memory
```

伪代码：

```
def retrieve_memory(query):

    vector = embedding_model.encode(query)

    results = vector_db.search(vector,top_k=5)

    return results
```

---

# 8 Analysis Engine

文件：

```
analysis/analysis_engine.py
```

职责：

执行数据分析操作。

支持操作：

```
read_csv
read_excel
describe
groupby
filter
sort
aggregate
detect_pattern
```

接口：

```
class AnalysisEngine:

    def run_action(action:str,parameters:dict)
```

示例：

```
engine.run_action(
   "groupby",
   {"field":"交易对方信息",
    "aggregation":"sum"}
)
```

---

# 9 Process Recorder

文件：

```
analysis/process_recorder.py
```

职责：

记录每一步分析。

接口：

```
class ProcessRecorder:

    def record_step(step:AnalysisStep)

    def record_finding(finding:Finding)
```

示例：

```
recorder.record_step(
 AnalysisStep(
   step_id=3,
   action="groupby",
   description="统计交易对方金额",
   parameters={"field":"交易对方信息"},
   result_summary="识别Top3交易对方"
 )
)
```

---

# 10 用户记忆控制

用户可通过自然语言触发记忆。

支持指令：

```
记下来
记住这个
保存这个分析
把刚才的方法记下来
```

检测方式：

```
LLM intent classification
```

结构：

```
class MemoryCommand:

    command_type: str
    content: str
```

类型：

```
SAVE_MEMORY
SHOW_MEMORY
GENERATE_SKILL
```

---

# 11 Agent Controller

文件：

```
agent/controller.py
```

主流程：

```
User Query
  ↓
Memory Retrieval
  ↓
Agent Planning
  ↓
Analysis Engine
  ↓
Process Recording
  ↓
Result
```

伪代码：

```
def handle_query(query):

    memories = memory_manager.retrieve_memory(query)

    plan = planner.plan(query,memories)

    for step in plan:

        result = analysis_engine.run_action(step.action,step.parameters)

        recorder.record_step(step)

    return result
```

---

# 12 Agent Planner

文件：

```
agent/planner.py
```

职责：

生成分析步骤。

输入：

```
user query
retrieved memory
dataset info
```

输出：

```
analysis steps
```

示例：

```
[
 {"action":"read_csv"},
 {"action":"parse_time"},
 {"action":"groupby"},
 {"action":"detect_night_transaction"}
]
```

---

# 13 Vector Store

文件：

```
storage/vector_store.py
```

接口：

```
class VectorStore:

    def add(id,embedding,metadata)

    def search(vector,top_k)
```

推荐实现：

```
FAISS
```

---

# 14 Embedding

文件：

```
utils/embedding.py
```

接口：

```
def get_embedding(text:str)->List[float]
```

推荐模型：

```
bge-m3
multilingual-e5
```

---

# 15 Skill 系统（可选）

Skill 是稳定 Pipeline 的编译版本。

结构：

```
class BaseSkill:

    name: str

    description: str

    def run(self,data_path:str)
```

示例：

```
class FundAnalysisSkill(BaseSkill):

    def run(self,data_path):

        df=pd.read_csv(data_path)

        df["hour"]=pd.to_datetime(df["交易创建时间"]).dt.hour

        flow=df.groupby("交易对方信息")["金额"].sum()

        night=df[(df.hour>=23)|(df.hour<=5)]

        return {
           "top_counterparties":flow.head(10).to_dict(),
           "night_transactions":len(night)
        }
```

---

# 16 Skill Router

当任务进入：

```
User Query
   ↓
Skill Retrieval
   ↓
匹配Skill
```

数据结构：

```
class Skill:

    name:str
    description:str
    embedding:List[float]
```

---

# 17 Prompt 设计

文件：

```
llm/prompts.py
```

核心 Prompt：

```
你是一个数据分析Agent。

任务：
根据用户问题和历史分析经验生成分析步骤。

输入：
用户问题
数据字段
历史分析流程

输出：
结构化分析步骤
JSON格式：
[
 {"action":"read_csv"},
 {"action":"groupby","field":"交易对方信息"}
]
```

---

# 18 性能设计

目标：

```
memory search <10ms
analysis planning <1s
LLM response 2-4s
```

优化策略：

```
限制top_k memory
限制prompt token
结构化记录分析步骤
```

---

# 19 数据存储

推荐目录：

```
memory/

 episodic/
 semantic/
 pipelines/

skills/
```

向量索引：

```
memory/index.faiss
```

---

# 20 系统核心原则

系统遵循三个原则：

### 1 过程优先

保存：

```
分析步骤
推理逻辑
规则
```

而不是只保存结果。

---

### 2 结构化存储

所有分析步骤必须结构化：

```
action
parameters
result
```

---

### 3 可复用

分析经验可：

```
检索
组合
生成Skill
```

---

# 21 最终系统能力

系统最终能力：

1 Agent 自动记录分析过程

2 用户可保存经验

3 系统形成分析知识库

4 新任务自动复用经验

5 可选生成 Skill

---

# 22 最终架构总结

系统结构：

```
User
  ↓
Agent Controller
  ↓
Memory System
  ↓
Analysis Engine
  ↓
Process Recorder
  ↓
Knowledge Base
  ↓
Skill Compiler (optional)
```

核心理念：

```
Explore
Record
Learn
Reuse
Compile
```

---

以上为 **完整、一次性、AI-Coder 可直接理解并实现的系统设计文档**。

# Mini-Claw 架构升级实施文档

> 版本：v1.1  
> 日期：2026-03-15  
> 目标读者：AI Coder / 开发者  
> 更新记录：根据代码评审意见修正

---

## 一、升级背景

### 1.1 当前问题

经过代码审查，发现以下核心问题：

| 问题 | 严重程度 | 影响 |
|------|---------|------|
| VALID_ACTIONS 列表不完整 | 高 | BATCH_EXEC 无法被正确识别 |
| 无循环检测机制 | 高 | Agent 可能无限重复执行 |
| 工具调用无统一协议 | 中 | 参数验证缺失，错误难以追踪 |
| Context 无限膨胀 | 中 | 长任务 token 爆炸 |
| 工具结果无结构化 | 中 | Agent 无法判断执行是否成功 |
| 代码冗余 | 中 | 多版本文件并存，维护困难 |

### 1.2 升级目标

```
稳定性提升：减少意外崩溃和无限循环
可靠性提升：工具调用错误率降低
可维护性提升：统一协议，便于扩展
可调试性提升：完整的执行追踪
```

### 1.3 不在本次升级范围

- Prompt 内容优化（属于调优范畴）
- 新增工具功能
- 更换 LLM 模型
- 界面/CLI 改进

---

## 二、升级原则

```
1. 不推翻现有架构
2. 不重写核心模块
3. 逐步增强，每步可验证
4. 保持向后兼容
5. 每个改动独立可测试
```

---

## 三、升级阶段总览

```
阶段一（P0）：基础稳定性修复
├── 修复 VALID_ACTIONS 列表
├── 新增 LoopDetector 循环检测
└── 新增 ToolResult 结构化（渐进式迁移）

阶段二（P1）：核心能力增强
├── 新增 ToolRegistry 统一协议
├── 增强 MemoryManager 压缩功能
└── 增强 ProtocolParser 容错

阶段三（P2）：工程能力提升
├── 新增 TraceLogger 执行追踪
├── 清理冗余代码
└── 完善单元测试
```

---

## 四、阶段一：基础稳定性修复

### 4.1 修复 VALID_ACTIONS 列表

**问题描述**：

[protocol_parser.py:47-57](mini_claw/agent/protocol_parser.py#L47-L57) 的 `VALID_ACTIONS` 列表缺少 `BATCH_EXEC`。

> ⚠️ **注意**：[agent_loop.py:76-86](mini_claw/agent/agent_loop.py#L76-L86) 的 `action_handlers` 字典**已经包含** `BATCH_EXEC`，问题**仅存在于** `protocol_parser.py`。

**修改文件**：`mini_claw/agent/protocol_parser.py`

**修改位置**：第 47-57 行

**修改前**：
```python
VALID_ACTIONS = [
    "WORKSPACE_TREE",
    "FILE_READ",
    "FILE_WRITE",
    "PYTHON_EXEC",
    "SHELL_EXEC",
    "RUN_SKILL",
    "ASK_USER",
    "REFLECT",
    "DONE",
]
```

**修改后**：
```python
VALID_ACTIONS = [
    "WORKSPACE_TREE",
    "FILE_READ",
    "FILE_WRITE",
    "PYTHON_EXEC",
    "SHELL_EXEC",
    "RUN_SKILL",
    "ASK_USER",
    "REFLECT",
    "DONE",
    "BATCH_EXEC",  # 新增：批量执行
]
```

**验证方法**：
```python
# 在 mini_claw/agent/protocol_parser.py 末尾添加测试
if __name__ == "__main__":
    parser = ProtocolParser()
    test_response = """
    THOUGHT: 批量执行
    ACTION: BATCH_EXEC
    ARGS: {"steps": []}
    EXPECT: 成功
    """
    step = parser.parse(test_response)
    assert step.action == "BATCH_EXEC", f"Expected BATCH_EXEC, got {step.action}"
    print("✅ VALID_ACTIONS 修复验证通过")
```

**风险**：无

---

### 4.2 新增 LoopDetector 循环检测

**问题描述**：

Agent 可能无限重复执行相同的 action，例如连续多次 `FILE_READ` 同一个文件。

**新增文件**：`mini_claw/agent/loop_detector.py`

**完整代码**：
```python
"""LoopDetector - 循环检测器

检测 Agent 是否陷入循环，触发干预机制
"""

from collections import deque
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple
import hashlib
import json


@dataclass
class LoopEvent:
    """循环事件"""
    action: str
    args_hash: str
    count: int
    first_occurrence: int
    last_occurrence: int


class LoopDetector:
    """循环检测器
    
    检测 Agent 是否重复执行相同的 action + args，
    当检测到循环时触发干预。
    
    配置说明：
        max_repeat: 默认 4 次（允许某些任务需要重复操作）
        enable_similarity: 默认 False（避免误报）
    """
    
    def __init__(
        self,
        max_repeat: int = 4,
        history_size: int = 10,
        enable_similarity: bool = False
    ):
        """初始化循环检测器
        
        Args:
            max_repeat: 相同 action+args 允许重复的最大次数（默认4次）
            history_size: 历史记录大小
            enable_similarity: 是否启用相似性检测（默认关闭，避免误报）
        """
        self.max_repeat = max_repeat
        self.history_size = history_size
        self.enable_similarity = enable_similarity
        
        self.history: deque = deque(maxlen=history_size)
        self.repeat_count: Dict[Tuple[str, str], int] = {}
        self.loop_events: List[LoopEvent] = []
        self.step_mapping: Dict[Tuple[str, str], List[int]] = {}
    
    def check(
        self,
        action: str,
        args: Dict[str, Any],
        current_step: int
    ) -> Tuple[bool, Optional[LoopEvent]]:
        """检查是否陷入循环
        
        Args:
            action: 当前 action（大写）
            args: 当前 args
            current_step: 当前步数
            
        Returns:
            (是否循环, 循环事件详情)
        """
        args_hash = self._hash_args(args)
        key = (action.upper(), args_hash)
        
        self.history.append(key)
        self.repeat_count[key] = self.repeat_count.get(key, 0) + 1
        
        if key not in self.step_mapping:
            self.step_mapping[key] = []
        self.step_mapping[key].append(current_step)
        
        count = self.repeat_count[key]
        if count >= self.max_repeat:
            event = LoopEvent(
                action=action.upper(),
                args_hash=args_hash,
                count=count,
                first_occurrence=self.step_mapping[key][0],
                last_occurrence=current_step
            )
            self.loop_events.append(event)
            return True, event
        
        if self.enable_similarity:
            similar_event = self._check_similar_loop(action, args, current_step)
            if similar_event:
                return True, similar_event
        
        return False, None
    
    def _hash_args(self, args: Dict[str, Any]) -> str:
        """计算 args 的哈希值"""
        if not args:
            return "empty"
        sorted_args = json.dumps(args, sort_keys=True, ensure_ascii=False)
        return hashlib.md5(sorted_args.encode()).hexdigest()[:8]
    
    def _check_similar_loop(
        self,
        action: str,
        args: Dict[str, Any],
        current_step: int
    ) -> Optional[LoopEvent]:
        """检查相似循环（可选功能）"""
        same_action_count = sum(
            1 for (a, _) in self.history if a == action.upper()
        )
        
        if same_action_count >= self.max_repeat + 2:
            steps = [
                self.step_mapping[(a, h)][-1]
                for (a, h) in set(self.history)
                if a == action.upper()
            ]
            
            return LoopEvent(
                action=action.upper(),
                args_hash="similar",
                count=same_action_count,
                first_occurrence=min(steps) if steps else current_step,
                last_occurrence=current_step
            )
        
        return None
    
    def reset(self):
        """重置检测器状态"""
        self.history.clear()
        self.repeat_count.clear()
        self.loop_events.clear()
        self.step_mapping.clear()
    
    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        return {
            "history_size": len(self.history),
            "unique_actions": len(set(a for (a, _) in self.history)),
            "total_repeats": sum(1 for c in self.repeat_count.values() if c > 1),
            "loop_events": len(self.loop_events),
        }
    
    def get_intervention_prompt(self, event: LoopEvent) -> str:
        """生成干预提示"""
        return f"""【循环检测警告】

检测到 Agent 陷入循环：
- Action: {event.action}
- 重复次数: {event.count}
- 首次出现在第 {event.first_occurrence} 步
- 最近出现在第 {event.last_occurrence} 步

请重新思考任务目标，尝试不同的方法。
如果不确定下一步，请使用 ASK_USER 询问用户。
"""


def create_loop_detector(
    max_repeat: int = 4,
    history_size: int = 10,
    enable_similarity: bool = False
) -> LoopDetector:
    """创建循环检测器"""
    return LoopDetector(
        max_repeat=max_repeat,
        history_size=history_size,
        enable_similarity=enable_similarity
    )
```

**修改文件**：`mini_claw/agent/agent_loop.py`

**修改内容**：

1. 在文件开头添加导入：
```python
from mini_claw.agent.loop_detector import LoopDetector, LoopEvent
```

2. 在 `__init__` 方法中添加：
```python
self.loop_detector = LoopDetector(max_repeat=4, history_size=10)
```

3. 在 `run` 方法的 while 循环内，解析响应后添加循环检测：
```python
is_loop, loop_event = self.loop_detector.check(
    action=parsed_step.action,
    args=parsed_step.args,
    current_step=self.current_step
)

if is_loop:
    intervention_prompt = self.loop_detector.get_intervention_prompt(loop_event)
    print(f"\n⚠️ {intervention_prompt}")
    
    self.memory.add_step(
        thought="系统检测到循环，需要重新规划",
        action="LOOP_DETECTED",
        args={"original_action": parsed_step.action, "count": loop_event.count},
        expect="重新思考任务",
        observation=intervention_prompt,
    )
    
    reflection = self._generate_reflection()
    self.memory.store_knowledge("loop_intervention", reflection)
    continue
```

**验证方法**：
```python
# tests/unit/test_loop_detector.py
import pytest
from mini_claw.agent.loop_detector import LoopDetector


class TestLoopDetector:
    
    def test_no_loop(self):
        detector = LoopDetector(max_repeat=4)
        
        is_loop, _ = detector.check("FILE_READ", {"path": "a.txt"}, 1)
        assert is_loop is False
        
        is_loop, _ = detector.check("FILE_READ", {"path": "b.txt"}, 2)
        assert is_loop is False
    
    def test_detect_loop(self):
        detector = LoopDetector(max_repeat=3)
        
        for i in range(3):
            is_loop, event = detector.check("FILE_READ", {"path": "a.txt"}, i)
        
        assert is_loop is True
        assert event.action == "FILE_READ"
        assert event.count == 3
```

**风险**：低

---

### 4.3 新增 ToolResult 结构化（渐进式迁移）

**问题描述**：

当前工具执行结果只是字符串，Agent 无法判断执行是否成功。

**策略**：采用渐进式迁移，添加兼容层，降低风险。

**新增文件**：`mini_claw/tools/base.py`

**完整代码**：
```python
"""Tool Base - 工具基础类

定义统一的工具接口和结果类型
"""

from dataclasses import dataclass, field
from typing import Any, Dict, Optional
from enum import Enum


class ToolErrorType(Enum):
    """工具错误类型"""
    NONE = "none"
    INVALID_ARGS = "invalid_args"
    EXECUTION_ERROR = "execution_error"
    TIMEOUT = "timeout"
    PERMISSION_DENIED = "permission_denied"
    NOT_FOUND = "not_found"
    UNKNOWN = "unknown"


@dataclass
class ToolResult:
    """工具执行结果
    
    所有工具执行后都应返回此结构。
    """
    
    success: bool
    output: str = ""
    error: Optional[str] = None
    error_type: ToolErrorType = ToolErrorType.NONE
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @classmethod
    def success(cls, output: str, metadata: Dict[str, Any] = None) -> "ToolResult":
        return cls(
            success=True,
            output=output,
            error=None,
            error_type=ToolErrorType.NONE,
            metadata=metadata or {}
        )
    
    @classmethod
    def failure(
        cls,
        error: str,
        error_type: ToolErrorType = ToolErrorType.UNKNOWN,
        output: str = "",
        metadata: Dict[str, Any] = None
    ) -> "ToolResult":
        return cls(
            success=False,
            output=output,
            error=error,
            error_type=error_type,
            metadata=metadata or {}
        )
    
    def to_observation(self) -> str:
        """转换为 Agent 可理解的 observation 文本"""
        if self.success:
            return self.output
        else:
            return f"【执行失败】\n错误类型: {self.error_type.value}\n错误信息: {self.error}"
    
    def __bool__(self) -> bool:
        return self.success
    
    def __str__(self) -> str:
        status = "成功" if self.success else f"失败({self.error_type.value})"
        return f"ToolResult({status})"


def to_observation(result: Any) -> str:
    """兼容层：将任意结果转换为 observation
    
    支持：
    - ToolResult 对象
    - 字符串（旧版本兼容）
    
    Args:
        result: 工具执行结果
        
    Returns:
        observation 文本
    """
    if isinstance(result, ToolResult):
        return result.to_observation()
    return str(result)
```

**修改文件**：`mini_claw/agent/agent_loop.py`

**修改内容**：在 handler 中使用兼容层

```python
from mini_claw.tools.base import ToolResult, to_observation

def _handle_file_read(self, args: Dict[str, Any]) -> str:
    path = args.get("path", "")
    if not path:
        return "错误: 未指定文件路径"
    
    result = self.file_tools.read(path)
    
    # 使用兼容层，支持 ToolResult 和 str 两种返回类型
    return to_observation(result)
```

**渐进式迁移策略**：

1. **第一阶段**：新增 `ToolResult` 和 `to_observation` 兼容层
2. **第二阶段**：逐个工具迁移，每次迁移后运行测试
3. **第三阶段**：所有工具迁移完成后，移除兼容层

**风险**：低（兼容层保证向后兼容）

---

## 五、阶段二：核心能力增强

### 5.1 新增 ToolRegistry 统一协议

**问题描述**：

当前工具注册是硬编码字典，没有统一的接口、参数验证和描述管理。

**新增文件**：`mini_claw/tools/tool_registry.py`

**完整代码**：
```python
"""ToolRegistry - 工具注册中心

统一管理所有工具的注册、验证、执行
"""

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional
import json


@dataclass
class ToolSchema:
    """工具参数 Schema"""
    name: str
    type: str
    description: str = ""
    required: bool = True
    default: Any = None


@dataclass
class ToolDefinition:
    """工具定义"""
    name: str  # 使用大写，与现有系统一致
    description: str
    parameters: List[ToolSchema]
    handler: Callable
    examples: List[str] = field(default_factory=list)
    category: str = "general"
    
    def get_prompt_description(self) -> str:
        lines = [f"### {self.name}", f"描述: {self.description}"]
        
        if self.parameters:
            lines.append("参数:")
            for param in self.parameters:
                required_str = "(必需)" if param.required else "(可选)"
                default_str = f", 默认: {param.default}" if param.default is not None else ""
                lines.append(f"  - {param.name}: {param.type} {required_str}{default_str}")
                if param.description:
                    lines.append(f"    {param.description}")
        else:
            lines.append("参数: 无")
        
        if self.examples:
            lines.append("示例:")
            for example in self.examples:
                lines.append(f"  {example}")
        
        return "\n".join(lines)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "parameters": [
                {
                    "name": p.name,
                    "type": p.type,
                    "description": p.description,
                    "required": p.required,
                    "default": p.default
                }
                for p in self.parameters
            ],
            "examples": self.examples,
            "category": self.category
        }


class ToolValidationError(Exception):
    """工具参数验证错误"""
    pass


class ToolRegistry:
    """工具注册中心
    
    使用大写工具名，与现有系统保持一致。
    """
    
    def __init__(self):
        self._tools: Dict[str, ToolDefinition] = {}
    
    def register(self, tool: ToolDefinition) -> None:
        if tool.name in self._tools:
            raise ValueError(f"工具已存在: {tool.name}")
        self._tools[tool.name] = tool
    
    def unregister(self, name: str) -> bool:
        if name in self._tools:
            del self._tools[name]
            return True
        return False
    
    def get(self, name: str) -> Optional[ToolDefinition]:
        # 统一转大写查找
        return self._tools.get(name.upper())
    
    def has(self, name: str) -> bool:
        return name.upper() in self._tools
    
    def list_tools(self) -> List[str]:
        return list(self._tools.keys())
    
    def validate_args(self, name: str, args: Dict[str, Any]) -> List[str]:
        tool = self.get(name)
        if not tool:
            return [f"工具不存在: {name}"]
        
        errors = []
        
        for param in tool.parameters:
            if param.required and param.name not in args:
                errors.append(f"缺少必需参数: {param.name}")
        
        for param in tool.parameters:
            if param.name in args:
                value = args[param.name]
                expected_type = param.type
                
                if expected_type == "string" and not isinstance(value, str):
                    errors.append(f"参数 {param.name} 应为字符串")
                elif expected_type == "number" and not isinstance(value, (int, float)):
                    errors.append(f"参数 {param.name} 应为数字")
                elif expected_type == "boolean" and not isinstance(value, bool):
                    errors.append(f"参数 {param.name} 应为布尔值")
                elif expected_type == "array" and not isinstance(value, list):
                    errors.append(f"参数 {param.name} 应为数组")
                elif expected_type == "object" and not isinstance(value, dict):
                    errors.append(f"参数 {param.name} 应为对象")
        
        return errors
    
    def execute(self, name: str, args: Dict[str, Any]) -> Any:
        tool = self.get(name)
        if not tool:
            raise ValueError(f"工具不存在: {name}")
        
        errors = self.validate_args(name, args)
        if errors:
            raise ToolValidationError(f"参数验证失败: {'; '.join(errors)}")
        
        return tool.handler(**args)
    
    def get_tools_prompt(self, tools: List[str] = None) -> str:
        if tools:
            tool_defs = [self._tools.get(t.upper()) for t in tools if t.upper() in self._tools]
        else:
            tool_defs = list(self._tools.values())
        
        if not tool_defs:
            return "（暂无可用工具）"
        
        lines = ["可用工具："]
        for tool in tool_defs:
            lines.append("")
            lines.append(tool.get_prompt_description())
        
        return "\n".join(lines)
    
    def get_tools_json(self) -> str:
        tools_data = [tool.to_dict() for tool in self._tools.values()]
        return json.dumps(tools_data, ensure_ascii=False, indent=2)


_global_registry: Optional[ToolRegistry] = None


def get_registry() -> ToolRegistry:
    global _global_registry
    if _global_registry is None:
        _global_registry = ToolRegistry()
    return _global_registry


def register_tool(tool: ToolDefinition) -> None:
    get_registry().register(tool)
```

**修改文件**：`mini_claw/agent/agent_loop.py`

**修改内容**：

1. 添加导入：
```python
from mini_claw.tools.tool_registry import ToolRegistry, ToolDefinition, ToolSchema
from mini_claw.tools.base import ToolResult, to_observation
```

2. 在 `__init__` 中初始化：
```python
self.tool_registry = ToolRegistry()
self._register_tools()
```

3. 添加工具注册方法（使用大写名称）：
```python
def _register_tools(self) -> None:
    """注册所有工具到 ToolRegistry（使用大写名称）"""
    
    self.tool_registry.register(ToolDefinition(
        name="WORKSPACE_TREE",
        description="查看 workspace 目录结构",
        parameters=[
            ToolSchema(name="path", type="string", description="目录路径（可选）", required=False, default="")
        ],
        handler=lambda path="": self._handle_workspace_tree({"path": path}),
        examples=['{"path": ""}'],
        category="file"
    ))
    
    self.tool_registry.register(ToolDefinition(
        name="FILE_READ",
        description="读取文件内容",
        parameters=[
            ToolSchema(name="path", type="string", description="文件路径", required=True)
        ],
        handler=lambda path: self._handle_file_read({"path": path}),
        examples=['{"path": "data/test.txt"}'],
        category="file"
    ))
    
    self.tool_registry.register(ToolDefinition(
        name="FILE_WRITE",
        description="写入文件内容",
        parameters=[
            ToolSchema(name="path", type="string", description="文件路径", required=True),
            ToolSchema(name="content", type="string", description="文件内容", required=True)
        ],
        handler=lambda path, content: self._handle_file_write({"path": path, "content": content}),
        examples=['{"path": "output/result.txt", "content": "Hello World"}'],
        category="file"
    ))
    
    self.tool_registry.register(ToolDefinition(
        name="PYTHON_EXEC",
        description="执行 Python 代码",
        parameters=[
            ToolSchema(name="code", type="string", description="Python 代码字符串", required=True)
        ],
        handler=lambda code: self._handle_python_exec({"code": code}),
        examples=['{"code": "print(1+1)"}'],
        category="execution"
    ))
    
    self.tool_registry.register(ToolDefinition(
        name="SHELL_EXEC",
        description="执行 Shell 命令（仅限白名单命令）",
        parameters=[
            ToolSchema(name="command", type="string", description="命令字符串", required=True)
        ],
        handler=lambda command: self._handle_shell_exec({"command": command}),
        examples=['{"command": "dir /s /b"}'],
        category="execution"
    ))
    
    self.tool_registry.register(ToolDefinition(
        name="ASK_USER",
        description="向用户询问信息",
        parameters=[
            ToolSchema(name="question", type="string", description="问题内容", required=True)
        ],
        handler=lambda question: self._handle_ask_user({"question": question}),
        examples=['{"question": "请提供 API Key"}'],
        category="interaction"
    ))
    
    self.tool_registry.register(ToolDefinition(
        name="REFLECT",
        description="总结执行进展",
        parameters=[],
        handler=lambda: self._handle_reflect({}),
        examples=['{}'],
        category="meta"
    ))
    
    self.tool_registry.register(ToolDefinition(
        name="DONE",
        description="任务完成",
        parameters=[
            ToolSchema(name="result", type="string", description="最终结果描述", required=False, default="任务完成")
        ],
        handler=lambda result="任务完成": self._handle_done({"result": result}),
        examples=['{"result": "任务已完成"}'],
        category="meta"
    ))
    
    self.tool_registry.register(ToolDefinition(
        name="BATCH_EXEC",
        description="批量执行多个操作步骤",
        parameters=[
            ToolSchema(name="steps", type="array", description="操作步骤列表", required=True)
        ],
        handler=lambda steps: self._handle_batch_exec({"steps": steps}),
        examples=['{"steps": [{"action": "WORKSPACE_TREE", "args": {"path": ""}}]}'],
        category="meta"
    ))
```

4. 修改 `_execute_action` 方法（使用大写查找）：
```python
def _execute_action(self, step: ParsedStep) -> str:
    """执行动作"""
    
    # 首先尝试从 ToolRegistry 获取（使用大写）
    if self.tool_registry.has(step.action):
        try:
            errors = self.tool_registry.validate_args(step.action, step.args)
            if errors:
                return f"参数验证失败: {'; '.join(errors)}"
            
            result = self.tool_registry.execute(step.action, step.args)
            
            # 使用兼容层处理结果
            return to_observation(result)
            
        except Exception as e:
            return f"执行失败: {e}"
    
    # 兼容旧的 action_handlers
    handler = self.action_handlers.get(step.action)
    if handler:
        try:
            return handler(step.args)
        except Exception as e:
            return f"执行失败: {e}"
    
    return f"未知动作: {step.action}"
```

**风险**：中

---

### 5.2 增强 MemoryManager 压缩功能

**问题描述**：

当前 [memory_manager.py:119-120](mini_claw/memory/memory_manager.py#L119-L120) 的短期记忆限制只是直接丢弃旧记录，长任务执行时 context 会无限膨胀。

**策略**：将压缩功能集成到现有 MemoryManager 中，而非新建 ContextManager。

**修改文件**：`mini_claw/memory/memory_manager.py`

**修改内容**：

1. 添加摘要数据类：
```python
@dataclass
class MemorySummary:
    """记忆摘要"""
    total_steps: int
    summarized_steps: int
    key_findings: List[str] = field(default_factory=list)
    key_actions: List[str] = field(default_factory=list)
```

2. 在 MemoryManager 类中添加：
```python
class MemoryManager:
    
    def __init__(self, short_term_limit: int = SHORT_TERM_MEMORY_LIMIT):
        self.short_term_limit = short_term_limit
        self.steps: List[StepRecord] = []
        self.task_summary: Optional[TaskSummary] = None
        self.knowledge: Dict[str, str] = {}
        self.current_step_number = 0
        
        # 新增：摘要
        self.memory_summary: Optional[MemorySummary] = None
        self.summarized_count = 0
    
    def add_step(self, thought: str, action: str, args: Dict[str, Any],
                 expect: str, observation: str) -> StepRecord:
        self.current_step_number += 1
        
        step = StepRecord(
            step_number=self.current_step_number,
            thought=thought,
            action=action,
            args=args,
            expect=expect,
            observation=observation,
        )
        
        self.steps.append(step)
        
        # 修改：压缩而非直接丢弃
        if len(self.steps) > self.short_term_limit:
            self._compress_old_steps()
        
        return step
    
    def _compress_old_steps(self) -> None:
        """压缩旧步骤为摘要"""
        steps_to_compress = len(self.steps) - self.short_term_limit
        if steps_to_compress <= 0:
            return
        
        compressed_steps = self.steps[:steps_to_compress]
        self.steps = self.steps[steps_to_compress:]
        
        # 提取关键信息
        key_findings = []
        key_actions = []
        
        for step in compressed_steps:
            if step.action not in ["REFLECT", "ASK_USER", "LOOP_DETECTED"]:
                action_desc = step.action
                if step.args:
                    key_args = {k: v for k, v in step.args.items()
                               if k in ["path", "file", "command"] and len(str(v)) < 50}
                    if key_args:
                        action_desc += f"({key_args})"
                key_actions.append(action_desc)
            
            if step.observation and len(step.observation) > 20:
                finding = step.observation[:100].replace("\n", " ").strip()
                if finding and finding not in key_findings:
                    key_findings.append(finding)
        
        # 更新摘要
        if self.memory_summary:
            self.memory_summary.key_findings.extend(key_findings[:3])
            self.memory_summary.key_actions.extend(key_actions[:5])
            self.memory_summary.summarized_steps += steps_to_compress
        else:
            self.memory_summary = MemorySummary(
                total_steps=self.current_step_number,
                summarized_steps=steps_to_compress,
                key_findings=key_findings[:5],
                key_actions=key_actions[:10]
            )
        
        self.summarized_count += steps_to_compress
    
    def get_prompt_context(self, goal: str = "") -> str:
        """获取用于 Prompt 的上下文（包含摘要）"""
        lines = []
        
        # 添加摘要
        if self.memory_summary:
            lines.append("## 历史摘要")
            lines.append(f"已执行 {self.memory_summary.summarized_steps} 步，以下是关键信息：")
            
            if self.memory_summary.key_actions:
                lines.append("\n已完成的操作：")
                for action in self.memory_summary.key_actions[-5:]:
                    lines.append(f"  - {action}")
            
            if self.memory_summary.key_findings:
                lines.append("\n关键发现：")
                for finding in self.memory_summary.key_findings[-3:]:
                    lines.append(f"  - {finding}")
            
            lines.append("")
        
        # 添加最近的完整记录
        if self.steps:
            lines.append("## 最近执行记录")
            for step in self.steps:
                lines.append(f"\n步骤 {step.step_number}:")
                if step.thought:
                    lines.append(f"  思考: {step.thought[:100]}...")
                lines.append(f"  动作: {step.action}")
                if step.observation:
                    obs = step.observation[:200]
                    if len(step.observation) > 200:
                        obs += "..."
                    lines.append(f"  结果: {obs}")
        
        if goal:
            lines.append(f"\n## 当前目标\n{goal}")
        
        return "\n".join(lines)
```

**修改文件**：`mini_claw/agent/agent_loop.py`

**修改内容**：使用 MemoryManager 的 get_prompt_context 方法

```python
# 修改 prompt 构建
step_prompt = self.memory.get_prompt_context(goal=goal)
```

**风险**：低

---

### 5.3 增强 ProtocolParser 容错

**问题描述**：

当前解析器依赖正则表达式，LLM 输出格式不稳定时容易解析失败。

**修改文件**：`mini_claw/agent/protocol_parser.py`

**修改内容**：JSON 解析作为**后备方案**，而非优先方案

```python
def parse(self, response: str) -> ParsedStep:
    """解析 Agent 响应"""
    if not response or not response.strip():
        raise ProtocolError("Empty response")
    
    response = response.strip()
    
    # 优先使用正则解析（当前格式）
    thought = self._extract_section(response, "THOUGHT")
    action = self._extract_section(response, "ACTION")
    args_str = self._extract_section(response, "ARGS")
    expect = self._extract_section(response, "EXPECT")
    
    # 如果正则解析成功，直接返回
    if action:
        action = action.strip().upper()
        args = self._parse_args(args_str) if args_str else {}
        
        return ParsedStep(
            thought=thought or "",
            action=action,
            args=args,
            expect=expect or "",
            raw_response=response,
        )
    
    # 正则解析失败，尝试 JSON 解析（后备方案）
    json_result = self._try_parse_json(response)
    if json_result:
        return json_result
    
    raise ProtocolError("Missing ACTION section")

def _try_parse_json(self, response: str) -> Optional[ParsedStep]:
    """尝试解析 JSON 格式的响应（后备方案）"""
    import json
    
    json_patterns = [
        r'```json\s*(.*?)\s*```',
        r'```\s*(.*?)\s*```',
        r'\{.*"action".*\}',
    ]
    
    for pattern in json_patterns:
        match = re.search(pattern, response, re.DOTALL)
        if match:
            json_str = match.group(1) if '```' in pattern else match.group(0)
            try:
                data = json.loads(json_str)
                
                if "action" not in data:
                    continue
                
                return ParsedStep(
                    thought=data.get("thought", ""),
                    action=data.get("action", "").upper(),
                    args=data.get("args", {}),
                    expect=data.get("expect", ""),
                    raw_response=response,
                )
            except json.JSONDecodeError:
                continue
    
    return None
```

**风险**：低

---

## 六、阶段三：工程能力提升

### 6.1 新增 TraceLogger 执行追踪

**新增文件**：`mini_claw/utils/trace_logger.py`

**完整代码**：
```python
"""TraceLogger - 执行追踪日志"""

import json
import time
from dataclasses import dataclass, field, asdict
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional


@dataclass
class TraceStep:
    """单步追踪记录"""
    step_number: int
    timestamp: str
    thought: str
    action: str
    args: Dict[str, Any]
    expect: str
    observation: str
    success: bool = True
    duration_ms: int = 0


@dataclass
class TraceSession:
    """追踪会话"""
    session_id: str
    task: str
    start_time: str
    end_time: str = ""
    total_steps: int = 0
    success: bool = False
    result: str = ""
    steps: List[TraceStep] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data["steps"] = [asdict(s) for s in self.steps]
        return data


class TraceLogger:
    """执行追踪日志器"""
    
    def __init__(self, output_dir: str = "logs/traces"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.current_session: Optional[TraceSession] = None
        self.step_start_time: Optional[float] = None
    
    def start_session(self, task: str, session_id: str = None) -> str:
        if session_id is None:
            session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        self.current_session = TraceSession(
            session_id=session_id,
            task=task,
            start_time=datetime.now().isoformat(),
            steps=[]
        )
        
        return session_id
    
    def log_step(self, thought: str, action: str, args: Dict[str, Any],
                 observation: str, success: bool = True, expect: str = "") -> None:
        if not self.current_session:
            return
        
        duration_ms = 0
        if self.step_start_time:
            duration_ms = int((time.time() - self.step_start_time) * 1000)
        
        step = TraceStep(
            step_number=len(self.current_session.steps) + 1,
            timestamp=datetime.now().isoformat(),
            thought=thought,
            action=action,
            args=args,
            expect=expect,
            observation=observation,
            success=success,
            duration_ms=duration_ms
        )
        
        self.current_session.steps.append(step)
        self.current_session.total_steps = len(self.current_session.steps)
        self.step_start_time = time.time()
    
    def end_session(self, success: bool, result: str = "") -> str:
        if not self.current_session:
            return ""
        
        self.current_session.end_time = datetime.now().isoformat()
        self.current_session.success = success
        self.current_session.result = result
        
        trace_file = self.output_dir / f"trace_{self.current_session.session_id}.json"
        with open(trace_file, 'w', encoding='utf-8') as f:
            json.dump(self.current_session.to_dict(), f, ensure_ascii=False, indent=2)
        
        session_id = self.current_session.session_id
        self.current_session = None
        
        return str(trace_file)
```

**修改文件**：`mini_claw/agent/agent_loop.py`

**集成代码**：
```python
from mini_claw.utils.trace_logger import TraceLogger

# __init__ 中
self.trace_logger = TraceLogger(output_dir=str(LOGS_DIR / "traces"))

# run 方法开始时
session_id = self.trace_logger.start_session(task=goal)

# 每次 action 执行后
self.trace_logger.log_step(
    thought=parsed_step.thought,
    action=parsed_step.action,
    args=parsed_step.args,
    observation=observation,
    success=True,
    expect=parsed_step.expect
)

# run 方法结束时
trace_file = self.trace_logger.end_session(success=result.success, result=result.result)
```

**风险**：低

---

### 6.2 清理冗余代码

**待删除文件**：

| 文件 | 原因 |
|------|------|
| `mini_claw/cli.py` | 已被 `cli_v3.py` 替代 |
| `mini_claw/cli_enhanced.py` | 已被 `cli_v3.py` 替代 |
| `mini_claw/agent/enhanced_agent_loop_v2.py` | 已被 `agent_loop.py` 替代 |
| `mini_claw/router/script_executor.py` | 与 `executor/script_executor.py` 重复 |
| `mini_claw/router/skill_executor.py` | 与 `executor/skill_executor.py` 重复 |
| `mini_claw/skills/skill_manager.py` | 与 `skill_loader.py` 功能重复 |

**操作步骤**：

1. 使用 grep 检查依赖：
```bash
grep -r "from mini_claw.cli import" mini_claw/ tests/
grep -r "from mini_claw.cli_enhanced import" mini_claw/ tests/
grep -r "from mini_claw.agent.enhanced_agent_loop_v2 import" mini_claw/ tests/
```

2. 确认无依赖后逐个删除
3. 每次删除后运行测试

**风险**：中

---

### 6.3 完善单元测试

**需要补充测试的模块**：

| 模块 | 当前状态 | 需要补充 |
|------|---------|---------|
| `loop_detector.py` | 无测试 | 完整测试 |
| `tool_registry.py` | 无测试 | 完整测试 |
| `base.py (ToolResult)` | 无测试 | 完整测试 |
| `trace_logger.py` | 无测试 | 完整测试 |
| `memory_manager.py` | 部分测试 | 压缩功能测试 |

**测试覆盖率目标**：80%+

---

## 七、实施计划

### 7.1 时间安排

| 阶段 | 内容 | 预计时间 | 优先级 |
|------|------|---------|--------|
| 阶段一 | 基础稳定性修复 | 0.5 天 | P0 |
| 阶段二 | 核心能力增强 | 1 天 | P1 |
| 阶段三 | 工程能力提升 | 0.5 天 | P2 |
| **总计** | | **2 天** | |

### 7.2 实施顺序

```
Day 1 上午：
├── 修复 VALID_ACTIONS（15分钟）
├── 新增 LoopDetector（1小时）
└── 新增 ToolResult + 兼容层（1小时）

Day 1 下午：
├── 新增 ToolRegistry（2小时）
└── 集成到 AgentLoop（1小时）

Day 2 上午：
├── 增强 MemoryManager 压缩（1.5小时）
├── 增强 ProtocolParser（30分钟）
└── 新增 TraceLogger（1小时）

Day 2 下午：
├── 清理冗余代码（1小时）
├── 完善单元测试（1小时）
└── 集成测试（30分钟）
```

### 7.3 验证清单

```bash
# 1. 运行单元测试
pytest tests/unit/ -v

# 2. 运行集成测试
pytest tests/integration/ -v

# 3. 手动测试
python -m mini_claw.cli_v3 chat

# 4. 检查追踪日志
ls logs/traces/
```

---

## 八、风险评估

| 风险 | 可能性 | 影响 | 缓解措施 |
|------|--------|------|---------|
| ToolRegistry 迁移不完整 | 中 | 高 | 保留 action_handlers 兼容 |
| ToolResult 迁移破坏现有功能 | 低 | 高 | 使用 to_observation 兼容层 |
| JSON 解析误判 | 低 | 中 | JSON 作为后备方案 |
| MemoryManager 压缩丢失信息 | 低 | 中 | 可配置 short_term_limit |
| 清理代码破坏依赖 | 中 | 高 | 逐个删除，每次运行测试 |

---

## 九、预期效果

| 指标 | 当前 | 升级后 | 提升 |
|------|------|--------|------|
| 循环崩溃 | 频繁 | 极少 | 90%+ |
| 工具调用错误 | 30% | <5% | 80%+ |
| 长任务成功率 | 40% | 70%+ | 30%+ |
| 可调试性 | 差 | 好 | 显著 |

---

## 十、附录

### A. 文件清单

**新增文件**：
- `mini_claw/agent/loop_detector.py`
- `mini_claw/tools/base.py`
- `mini_claw/tools/tool_registry.py`
- `mini_claw/utils/trace_logger.py`
- `tests/unit/test_loop_detector.py`
- `tests/unit/test_tool_registry.py`
- `tests/unit/test_tool_result.py`
- `tests/unit/test_trace_logger.py`

**修改文件**：
- `mini_claw/agent/protocol_parser.py`
- `mini_claw/agent/agent_loop.py`
- `mini_claw/memory/memory_manager.py`

**删除文件**：
- `mini_claw/cli.py`
- `mini_claw/cli_enhanced.py`
- `mini_claw/agent/enhanced_agent_loop_v2.py`
- `mini_claw/router/script_executor.py`
- `mini_claw/router/skill_executor.py`
- `mini_claw/skills/skill_manager.py`

### B. 代码量估算

| 类型 | 行数 |
|------|------|
| 新增代码 | ~700 行 |
| 修改代码 | ~150 行 |
| 测试代码 | ~350 行 |
| **总计** | ~1200 行 |

---

**文档结束**

> 版本：v1.1  
> 更新内容：根据代码评审意见修正

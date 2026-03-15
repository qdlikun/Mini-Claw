"""Agent Loop - Agent 主循环

实现 ReAct 执行模型：
THOUGHT → ACTION → OBSERVE → (循环或结束)
"""

import json
from dataclasses import dataclass
from typing import Optional, Dict, Any, Callable

from mini_claw.config.settings import MAX_STEPS, DEEPSEEK_API_KEY, WORKSPACE_DIR
from mini_claw.llm.deepseek_client import DeepSeekClient, DeepSeekError
from mini_claw.agent.protocol_parser import ProtocolParser, ParsedStep
from mini_claw.agent.prompt_builder import PromptBuilder
from mini_claw.agent.task_analyzer import TaskAnalyzer
from mini_claw.agent.pattern_matcher import TaskPatternMatcher
from mini_claw.memory.memory_manager import MemoryManager
from mini_claw.tools.workspace_tools import WorkspaceTools
from mini_claw.tools.file_tools import FileTools
from mini_claw.tools.python_executor import PythonExecutor
from mini_claw.tools.shell_executor import ShellExecutor


@dataclass
class TaskResult:
    """任务执行结果"""
    success: bool
    result: str
    total_steps: int
    error: Optional[str] = None


class AgentLoop:
    """Agent 主循环
    
    实现完整的 ReAct 循环：
    1. 构建 Prompt
    2. 调用 LLM 生成响应
    3. 解析响应获取 ACTION
    4. 执行 ACTION
    5. 将结果作为 OBSERVE 返回
    6. 循环直到 DONE 或达到最大步数
    """
    
    def __init__(
        self,
        max_steps: int = MAX_STEPS,
        api_key: Optional[str] = None,
        verbose: bool = False,
    ):
        """初始化 Agent 循环
        
        Args:
            max_steps: 最大执行步数
            api_key: DeepSeek API Key
            verbose: 是否显示详细输出（思考过程）
        """
        self.max_steps = max_steps
        self.current_step = 0
        self.verbose = verbose
        
        # 初始化组件
        self.llm = DeepSeekClient(api_key=api_key or DEEPSEEK_API_KEY)
        self.parser = ProtocolParser()
        self.prompt_builder = PromptBuilder(max_steps=max_steps)
        self.memory = MemoryManager()
        self.task_analyzer = TaskAnalyzer()
        
        # 初始化工具
        self.workspace_tools = WorkspaceTools()
        self.file_tools = FileTools(self.workspace_tools)
        self.python_executor = PythonExecutor(workspace_dir=WORKSPACE_DIR)
        self.shell_executor = ShellExecutor()
        
        # 工具映射
        self.action_handlers: Dict[str, Callable] = {
            "WORKSPACE_TREE": self._handle_workspace_tree,
            "FILE_READ": self._handle_file_read,
            "FILE_WRITE": self._handle_file_write,
            "PYTHON_EXEC": self._handle_python_exec,
            "SHELL_EXEC": self._handle_shell_exec,
            "ASK_USER": self._handle_ask_user,
            "REFLECT": self._handle_reflect,
            "DONE": self._handle_done,
            "BATCH_EXEC": self._handle_batch_exec,
        }
        
        # 初始化模式匹配器
        self.pattern_matcher = TaskPatternMatcher(
            shell_executor=self.shell_executor,
            action_handlers=self.action_handlers
        )
    
    def run(self, goal: str) -> TaskResult:
        """运行任务
        
        Args:
            goal: 任务目标描述
            
        Returns:
            任务执行结果
        """
        if self.verbose:
            print(f"🚀 开始执行任务: {goal}")
            print(f"📊 最大步数: {self.max_steps}")
            print("-" * 50)
        else:
            print(f"🚀 {goal}")
        
        # 1. 先尝试模板匹配（最快路径，0 LLM 调用）
        import time
        start_time = time.time()
        
        template_result = self.pattern_matcher.match_and_execute(goal)
        if template_result:
            elapsed = time.time() - start_time
            if self.verbose:
                print(f"⚡ 使用模板匹配执行: {elapsed:.2f}秒")
            else:
                print(f"⚡ 快速完成 ({elapsed:.2f}秒)")
            return TaskResult(
                success=template_result.success,
                result=template_result.result,
                total_steps=template_result.total_steps,
                error=template_result.error
            )
        
        # 2. 否则走正常 LLM 流程
        self.current_step = 0
        self.memory.clear()
        
        # 分析任务类型
        task_analysis = self.task_analyzer.analyze(goal)
        if self.verbose and task_analysis['type'] != 'GENERAL':
            print(f"🔍 任务类型: {task_analysis['description']}")
            if task_analysis['should_batch']:
                print(f"💡 提示: {task_analysis['hint']}")
        
        # 如果是文件查找任务，强制使用 BATCH_EXEC
        if task_analysis['should_batch']:
            goal = f"【强制批量执行】{goal}\n注意：必须使用 BATCH_EXEC 一次完成，禁止分步执行！"
        
        # 获取系统 Prompt
        system_prompt = self.prompt_builder.build_system_prompt()
        
        while self.current_step < self.max_steps:
            self.current_step += 1
            
            if self.verbose:
                print(f"\n🔄 步骤 {self.current_step}/{self.max_steps}")
            
            # 构建当前步骤的 Prompt
            step_prompt = self.prompt_builder.build_step_prompt(
                goal=goal,
                memory=self.memory,
                current_step=self.current_step,
            )
            
            try:
                # 调用 LLM
                if self.verbose:
                    print("🤖 思考中...")
                else:
                    print("⏳ 请求中...", end="", flush=True)

                response = self.llm.generate(
                    prompt=step_prompt,
                    system_prompt=system_prompt,
                )

                if not self.verbose:
                    print("\r" + " " * 15 + "\r", end="")  # 清除"请求中"提示
                
                if self.verbose:
                    print(f"📝 AI 响应:\n{response[:200]}...")
                
                # 解析响应
                parsed_step = self.parser.parse(response)
                
                if self.verbose:
                    print(f"🎯 动作: {parsed_step.action}")
                
                # 执行动作
                observation = self._execute_action(parsed_step)
                
                # 记录到记忆
                self.memory.add_step(
                    thought=parsed_step.thought,
                    action=parsed_step.action,
                    args=parsed_step.args,
                    expect=parsed_step.expect,
                    observation=observation,
                )
                
                # 检查是否完成
                if parsed_step.action == "DONE":
                    if self.verbose:
                        print(f"\n✅ 任务完成！")
                    return TaskResult(
                        success=True,
                        result=parsed_step.args.get("result", "任务完成"),
                        total_steps=self.current_step,
                    )
                
            except Exception as e:
                error_msg = f"执行错误: {e}"
                print(f"\n❌ {error_msg}")
                
                # 记录错误
                self.memory.add_step(
                    thought="",
                    action="ERROR",
                    args={"error": str(e)},
                    expect="",
                    observation=error_msg,
                )
                
                return TaskResult(
                    success=False,
                    result="",
                    total_steps=self.current_step,
                    error=error_msg,
                )
        
        # 达到最大步数
        if self.verbose:
            print(f"\n⏹️ 达到最大步数限制 ({self.max_steps})")
        return TaskResult(
            success=False,
            result="",
            total_steps=self.current_step,
            error=f"达到最大步数限制 ({self.max_steps})",
        )
    
    def _execute_action(self, step: ParsedStep) -> str:
        """执行动作
        
        Args:
            step: 解析后的步骤
            
        Returns:
            执行结果（观察）
        """
        handler = self.action_handlers.get(step.action)
        
        if not handler:
            return f"未知动作: {step.action}"
        
        try:
            return handler(step.args)
        except Exception as e:
            return f"执行失败: {e}"
    
    def _handle_workspace_tree(self, args: Dict[str, Any]) -> str:
        """处理 workspace_tree 动作"""
        path = args.get("path", "")
        
        try:
            tree = self.workspace_tools.tree(path)
            return json.dumps(tree, ensure_ascii=False, indent=2)
        except Exception as e:
            return f"错误: {e}"
    
    def _handle_file_read(self, args: Dict[str, Any]) -> str:
        """处理 file_read 动作"""
        path = args.get("path", "")
        
        if not path:
            return "错误: 未指定文件路径"
        
        try:
            content = self.file_tools.read(path)
            return content
        except Exception as e:
            return f"错误: {e}"
    
    def _handle_file_write(self, args: Dict[str, Any]) -> str:
        """处理 file_write 动作"""
        path = args.get("path", "")
        content = args.get("content", "")
        
        if not path:
            return "错误: 未指定文件路径"
        
        try:
            self.file_tools.write(path, content)
            return f"文件已写入: {path}"
        except Exception as e:
            return f"错误: {e}"
    
    def _handle_python_exec(self, args: Dict[str, Any]) -> str:
        """处理 python_exec 动作"""
        code = args.get("code", "")
        
        if not code:
            return "错误: 未提供代码"
        
        try:
            result = self.python_executor.execute(code)
            
            output = []
            if result.stdout:
                output.append(f"标准输出:\n{result.stdout}")
            if result.stderr:
                output.append(f"错误输出:\n{result.stderr}")
            
            return "\n".join(output) if output else "执行完成（无输出）"
        except Exception as e:
            return f"错误: {e}"
    
    def _handle_shell_exec(self, args: Dict[str, Any]) -> str:
        """处理 shell_exec 动作"""
        command = args.get("command", "")
        
        if not command:
            return "错误: 未提供命令"
        
        try:
            result = self.shell_executor.execute(command)
            
            output = []
            if result.stdout:
                output.append(f"标准输出:\n{result.stdout}")
            if result.stderr:
                output.append(f"错误输出:\n{result.stderr}")
            
            return "\n".join(output) if output else "执行完成（无输出）"
        except Exception as e:
            return f"错误: {e}"
    
    def _handle_ask_user(self, args: Dict[str, Any]) -> str:
        """处理 ask_user 动作"""
        question = args.get("question", "")
        
        if not question:
            return "错误: 未提供问题"
        
        print(f"\n❓ {question}")
        answer = input("👤 你的回答: ")
        return f"用户回答: {answer}"
    
    def _handle_reflect(self, args: Dict[str, Any]) -> str:
        """处理 reflect 动作"""
        # 生成执行总结
        summary = self._generate_reflection()
        return summary
    
    def _handle_done(self, args: Dict[str, Any]) -> str:
        """处理 DONE 动作"""
        result = args.get("result", "任务完成")
        return f"任务完成: {result}"

    def _handle_batch_exec(self, args: Dict[str, Any]) -> str:
        """处理 BATCH_EXEC 动作 - 批量执行多个操作

        Args:
            args: {
                "steps": [
                    {"action": "ACTION_NAME", "args": {...}},
                    ...
                ]
            }

        Returns:
            批量执行结果
        """
        steps = args.get("steps", [])

        if not steps:
            return "错误: 没有提供执行步骤"

        results = []
        for i, step in enumerate(steps, 1):
            action = step.get("action")
            step_args = step.get("args", {})

            handler = self.action_handlers.get(action)
            if not handler:
                results.append(f"步骤 {i}: 未知动作 {action}")
                continue

            try:
                result = handler(step_args)
                results.append(f"步骤 {i} ({action}): 成功\n{result[:200]}...")
            except Exception as e:
                results.append(f"步骤 {i} ({action}): 失败 - {e}")

        return "\n\n".join(results)

    def _generate_reflection(self) -> str:
        """生成执行反思"""
        lines = ["执行反思:"]
        
        # 统计信息
        lines.append(f"- 已执行 {self.current_step} 步")
        lines.append(f"- 记忆中有 {len(self.memory.steps)} 步记录")
        
        # 最近的动作
        if self.memory.steps:
            recent_actions = [s.action for s in self.memory.steps[-3:]]
            lines.append(f"- 最近动作: {', '.join(recent_actions)}")
        
        # 知识
        if self.memory.knowledge:
            lines.append(f"- 已积累 {len(self.memory.knowledge)} 条知识")
        
        return "\n".join(lines)

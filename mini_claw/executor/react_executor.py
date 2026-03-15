"""React Executor - 复杂多步骤任务执行器

职责：处理需要多步规划协调的复杂任务
特点：ReAct 循环，逐步推理执行
"""

from dataclasses import dataclass
from typing import Optional, Dict, Any, List
import logging
import json
import re

from mini_claw.llm.deepseek_client import DeepSeekClient
from mini_claw.prompt.react_prompt import ReactPrompt, ReactContext
from mini_claw.config.settings import DEEPSEEK_API_KEY, MAX_STEPS
from mini_claw.tools.workspace_tools import WorkspaceTools
from mini_claw.tools.file_tools import FileTools
from mini_claw.tools.python_executor import PythonExecutor
from mini_claw.tools.shell_executor import ShellExecutor

logger = logging.getLogger(__name__)


@dataclass
class ReactResult:
    """ReAct 执行结果"""
    success: bool
    output: str
    total_steps: int
    error: Optional[str] = None


class ReactExecutor:
    """ReAct 执行器
    
    处理复杂多步骤任务：
    1. THOUGHT: 分析当前情况
    2. ACTION: 选择工具执行
    3. OBSERVE: 获取执行结果
    4. 循环直到 DONE
    """
    
    def __init__(self, api_key: str = None, max_steps: int = MAX_STEPS):
        """初始化执行器
        
        Args:
            api_key: DeepSeek API Key
            max_steps: 最大执行步数
        """
        self.llm = DeepSeekClient(api_key=api_key or DEEPSEEK_API_KEY)
        self.prompt = ReactPrompt(max_steps=max_steps)
        self.max_steps = max_steps
        
        # 初始化工具
        self.workspace_tools = WorkspaceTools()
        self.file_tools = FileTools(self.workspace_tools)
        self.python_executor = PythonExecutor()
        self.shell_executor = ShellExecutor()
        
        # 工具处理器映射
        self.action_handlers = {
            "WORKSPACE_TREE": self._handle_workspace_tree,
            "FILE_READ": self._handle_file_read,
            "FILE_WRITE": self._handle_file_write,
            "PYTHON_EXEC": self._handle_python_exec,
            "SHELL_EXEC": self._handle_shell_exec,
            "ASK_USER": self._handle_ask_user,
            "DONE": self._handle_done,
        }
        
        logger.info("ReactExecutor 初始化完成")
    
    def execute(self, goal: str) -> ReactResult:
        """执行复杂任务
        
        Args:
            goal: 任务目标
            
        Returns:
            执行结果
        """
        logger.info(f"ReactExecutor 执行: {goal[:50]}...")
        
        context = ReactContext(goal=goal)
        history: List[Dict[str, str]] = []
        
        for step in range(1, self.max_steps + 1):
            context.current_step = step
            context.history = history
            
            logger.info(f"步骤 {step}/{self.max_steps}")
            
            # 构建 Prompt
            prompt = self.prompt.build_prompt(context)
            
            # 调用 LLM
            try:
                response = self.llm.generate(
                    prompt=prompt,
                    temperature=0.7,
                    max_tokens=1500
                )
            except Exception as e:
                logger.error(f"LLM 调用失败: {e}")
                return ReactResult(
                    success=False,
                    output="",
                    total_steps=step,
                    error=f"LLM 调用失败: {e}"
                )
            
            # 解析响应
            parsed = self._parse_response(response)
            
            # 记录历史
            history.append({
                "thought": parsed["thought"],
                "action": parsed["action"],
                "args": parsed["args"],
            })
            
            # 检查是否完成
            if parsed["action"] == "DONE":
                logger.info("任务完成")
                return ReactResult(
                    success=True,
                    output=parsed["args"].get("result", "任务完成"),
                    total_steps=step
                )
            
            # 执行动作
            observation = self._execute_action(parsed["action"], parsed["args"])
            
            # 记录观察
            history[-1]["observation"] = observation
        
        # 达到最大步数
        logger.info("达到最大步数限制")
        return ReactResult(
            success=False,
            output="",
            total_steps=self.max_steps,
            error=f"达到最大步数限制 ({self.max_steps})"
        )
    
    def _parse_response(self, response: str) -> Dict[str, Any]:
        """解析 LLM 响应
        
        Args:
            response: LLM 响应
            
        Returns:
            解析结果 {thought, action, args, expect}
        """
        result = {
            "thought": "",
            "action": "",
            "args": {},
            "expect": ""
        }
        
        # 提取 THOUGHT
        thought_match = re.search(r'THOUGHT:\s*(.*?)(?=\n\s*ACTION:|$)', response, re.DOTALL)
        if thought_match:
            result["thought"] = thought_match.group(1).strip()
        
        # 提取 ACTION
        action_match = re.search(r'ACTION:\s*(\w+)', response)
        if action_match:
            result["action"] = action_match.group(1).upper()
        
        # 提取 ARGS
        args_match = re.search(r'ARGS:\s*```json\s*(.*?)\s*```', response, re.DOTALL)
        if args_match:
            try:
                result["args"] = json.loads(args_match.group(1))
            except json.JSONDecodeError:
                pass
        
        # 提取 EXPECT
        expect_match = re.search(r'EXPECT:\s*(.*?)(?=\n\s*[A-Z_]+:|$)', response, re.DOTALL)
        if expect_match:
            result["expect"] = expect_match.group(1).strip()
        
        return result
    
    def _execute_action(self, action: str, args: Dict[str, Any]) -> str:
        """执行动作
        
        Args:
            action: 动作名称
            args: 动作参数
            
        Returns:
            执行结果
        """
        handler = self.action_handlers.get(action)
        
        if not handler:
            return f"未知动作: {action}"
        
        try:
            return handler(args)
        except Exception as e:
            return f"执行失败: {e}"
    
    def _handle_workspace_tree(self, args: Dict[str, Any]) -> str:
        """处理 workspace_tree 动作"""
        path = args.get("path", "")
        tree = self.workspace_tools.tree(path)
        return json.dumps(tree, ensure_ascii=False, indent=2)
    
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
                output.append(result.stdout)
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
                output.append(result.stdout)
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
    
    def _handle_done(self, args: Dict[str, Any]) -> str:
        """处理 DONE 动作"""
        result = args.get("result", "任务完成")
        return f"任务完成: {result}"

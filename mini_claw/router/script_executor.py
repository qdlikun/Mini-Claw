"""Script Executor - 脚本执行器

执行一次性脚本任务，如数据处理、格式转换等
"""

import re
from typing import Optional
from dataclasses import dataclass


@dataclass
class TaskResult:
    """任务执行结果"""
    success: bool
    result: str
    total_steps: int
    error: Optional[str] = None


class ScriptExecutor:
    """脚本执行器
    
    使用 LLM 生成脚本，然后执行
    """
    
    # 脚本生成 Prompt
    SCRIPT_PROMPT = """你是一个Python脚本生成器。

任务：{task}

请生成一个Python脚本来完成这个任务。
要求：
1. 只输出Python代码，不要解释
2. 代码要完整可运行
3. 使用print()输出结果
4. 处理可能的异常

生成的代码：
"""
    
    def __init__(self, llm_client, python_executor):
        """初始化
        
        Args:
            llm_client: LLM 客户端（用于生成脚本）
            python_executor: Python 执行器
        """
        self.llm = llm_client
        self.python_executor = python_executor
    
    def run(self, task: str) -> TaskResult:
        """执行脚本任务
        
        Args:
            task: 任务描述
            
        Returns:
            执行结果
        """
        try:
            # 1. 生成脚本
            print("📝 生成脚本...")
            code = self._generate_script(task)
            
            if not code:
                return TaskResult(
                    success=False,
                    result="",
                    total_steps=1,
                    error="脚本生成失败"
                )
            
            # 2. 执行脚本
            print("🚀 执行脚本...")
            result = self.python_executor.execute(code)
            
            # 3. 返回结果
            output = result.stdout if result.stdout else "脚本执行完成（无输出）"
            
            if result.stderr:
                output += f"\n\n错误输出:\n{result.stderr}"
            
            return TaskResult(
                success=result.returncode == 0,
                result=output,
                total_steps=2,  # 生成 + 执行
                error=result.stderr if result.returncode != 0 else None
            )
            
        except Exception as e:
            return TaskResult(
                success=False,
                result="",
                total_steps=1,
                error=f"脚本执行失败: {e}"
            )
    
    def _generate_script(self, task: str) -> Optional[str]:
        """生成Python脚本
        
        Args:
            task: 任务描述
            
        Returns:
            Python代码，如果失败返回None
        """
        try:
            prompt = self.SCRIPT_PROMPT.format(task=task)
            
            # 调用 LLM 生成代码
            response = self.llm.generate(
                prompt=prompt,
                max_tokens=500,
                temperature=0.3,
            )
            
            # 提取代码块
            code = self._extract_code(response)
            
            return code
            
        except Exception as e:
            print(f"⚠️ 脚本生成失败: {e}")
            return None
    
    def _extract_code(self, text: str) -> str:
        """从文本中提取Python代码
        
        Args:
            text: 包含代码的文本
            
        Returns:
            提取的代码
        """
        # 尝试提取 ```python 代码块
        import re
        
        # 匹配 ```python ... ```
        match = re.search(r'```python\s*(.*?)```', text, re.DOTALL)
        if match:
            return match.group(1).strip()
        
        # 匹配 ``` ... ```
        match = re.search(r'```\s*(.*?)```', text, re.DOTALL)
        if match:
            return match.group(1).strip()
        
        # 如果没有代码块标记，返回整个文本
        return text.strip()

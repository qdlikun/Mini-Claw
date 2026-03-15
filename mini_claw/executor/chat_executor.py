"""Chat Executor - 纯对话执行器

职责：处理不涉及文件操作的通用问答
"""

from dataclasses import dataclass
from typing import Optional
import logging

from mini_claw.llm.deepseek_client import DeepSeekClient
from mini_claw.prompt.chat_prompt import ChatPrompt
from mini_claw.config.settings import DEEPSEEK_API_KEY

logger = logging.getLogger(__name__)


@dataclass
class ExecutorResult:
    """执行器结果"""
    success: bool
    output: str
    error: Optional[str] = None
    steps: int = 1


class ChatExecutor:
    """纯对话执行器
    
    处理不涉及文件操作或数据分析的通用问答
    """
    
    def __init__(self, api_key: str = None):
        """初始化执行器
        
        Args:
            api_key: DeepSeek API Key
        """
        self.llm = DeepSeekClient(api_key=api_key or DEEPSEEK_API_KEY)
        self.prompt = ChatPrompt()
        
        logger.info("ChatExecutor 初始化完成")
    
    def execute(self, user_input: str) -> ExecutorResult:
        """执行对话
        
        Args:
            user_input: 用户输入
            
        Returns:
            执行结果
        """
        logger.info(f"ChatExecutor 执行: {user_input[:50]}...")
        
        try:
            prompt = self.prompt.build_prompt(user_input)
            
            response = self.llm.generate(
                prompt=prompt,
                temperature=0.7,
                max_tokens=1000
            )
            
            return ExecutorResult(
                success=True,
                output=response.strip(),
                steps=1
            )
            
        except Exception as e:
            logger.error(f"ChatExecutor 执行失败: {e}")
            return ExecutorResult(
                success=False,
                output="",
                error=str(e),
                steps=1
            )

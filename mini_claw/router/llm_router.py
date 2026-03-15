"""LLM Router - 基于 LLM 的任务路由器

职责：使用 LLM 判断任务类型
特点：不懂就问，不瞎猜
"""

from dataclasses import dataclass
from typing import Optional, List, Tuple
import logging
import re

from mini_claw.llm.deepseek_client import DeepSeekClient
from mini_claw.prompt.router_prompt import RouterPrompt, RouteResult
from mini_claw.config.settings import DEEPSEEK_API_KEY

logger = logging.getLogger(__name__)


@dataclass
class RouterDecision:
    """路由决策结果"""
    task_type: str  # chat/data_explore/script/react/skill/unclear
    confidence: float
    question: Optional[str] = None
    reasoning: Optional[str] = None
    file_name: Optional[str] = None  # 提取的文件名
    skill_name: Optional[str] = None  # 匹配的 skill 名称
    skill_params: Optional[dict] = None  # skill 参数
    
    def needs_question(self) -> bool:
        """是否需要提问"""
        if self.task_type == "unclear":
            return True
        if self.confidence < 0.85:
            return True
        if self.question:
            return True
        return False


class LLMRouter:
    """LLM 路由器
    
    使用 LLM 判断任务类型，核心原则：
    1. 不懂就问，不瞎猜
    2. 置信度 < 0.85 就提问
    3. 返回明确的决策结果
    """
    
    TASK_TYPES = ["chat", "data_explore", "script", "react", "skill", "unclear"]
    
    def __init__(self, api_key: str = None):
        """初始化路由器
        
        Args:
            api_key: DeepSeek API Key
        """
        self.llm = DeepSeekClient(api_key=api_key or DEEPSEEK_API_KEY)
        self.prompt = RouterPrompt()
        self.available_skills: List[str] = []
        self.skill_details: dict = {}  # 新增：skill 详情
        
        logger.info("LLMRouter 初始化完成")
    
    def set_available_skills(self, skills: List[str]) -> None:
        """设置可用的 Skills
        
        Args:
            skills: Skill 名称列表
        """
        self.available_skills = skills
        logger.info(f"可用 Skills: {skills}")
    
    def set_skill_details(self, skill_details: dict) -> None:
        """设置 Skill 详情
        
        Args:
            skill_details: skill 详情字典 {name: {description, when_to_use, parameters}}
        """
        self.skill_details = skill_details
        self.available_skills = list(skill_details.keys())
        logger.info(f"可用 Skills: {list(skill_details.keys())}")
    
    def route(self, user_input: str) -> RouterDecision:
        """路由判断
        
        Args:
            user_input: 用户输入
            
        Returns:
            路由决策结果
        """
        logger.info(f"开始路由判断: {user_input[:50]}...")
        
        try:
            prompt = self.prompt.build_prompt(
                user_input=user_input,
                available_skills=self.available_skills,
                skill_details=self.skill_details
            )
            logger.info(f"Prompt 构建完成，长度: {len(prompt)}")
            
            response = self.llm.generate(
                prompt=prompt,
                temperature=0.1,  # 低温度，更确定性的判断
                max_tokens=500
            )
            logger.info(f"LLM 响应长度: {len(response)}")
            
            result = self.prompt.parse_response(response)
            logger.info(f"解析结果: task_type={result.task_type}, confidence={result.confidence}")
            
            decision = RouterDecision(
                task_type=result.task_type,
                confidence=result.confidence,
                question=result.question,
                reasoning=result.reasoning,
                file_name=result.file_name,
                skill_name=result.skill_name,
                skill_params=result.skill_params
            )
            
            logger.info(f"路由结果: {decision.task_type} (置信度: {decision.confidence:.2f})")
            
            if decision.needs_question():
                logger.info(f"需要提问: {decision.question}")
            
            return decision
            
        except Exception as e:
            logger.error(f"路由判断失败: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return RouterDecision(
                task_type="unclear",
                confidence=0.0,
                question="抱歉，我无法理解您的请求。请详细描述您想做什么？\n\n例如：\n1. 分析某个数据文件\n2. 查询信息\n3. 执行某个任务"
            )
    
    def quick_route(self, user_input: str) -> Tuple[str, bool]:
        """快速路由（简化版，用于简单场景）
        
        Args:
            user_input: 用户输入
            
        Returns:
            (task_type, needs_question)
        """
        decision = self.route(user_input)
        return decision.task_type, decision.needs_question()


class HybridRouter:
    """混合路由器
    
    结合启发式规则和 LLM 判断：
    1. 先用启发式规则快速判断
    2. 规则无法判断时使用 LLM
    """
    
    def __init__(self, llm_router: LLMRouter = None):
        """初始化混合路由器
        
        Args:
            llm_router: LLM 路由器实例
        """
        self.llm_router = llm_router or LLMRouter()
    
    def route(self, user_input: str) -> RouterDecision:
        """路由判断
        
        Args:
            user_input: 用户输入
            
        Returns:
            路由决策结果
        """
        user_lower = user_input.lower().strip()
        
        # 快速路径：纯问候语
        greetings = ["你好", "您好", "hello", "hi", "在吗", "嗨"]
        if any(user_lower == g or user_lower.startswith(g + " ") or user_lower.startswith(g + "，") 
               for g in greetings):
            return RouterDecision(
                task_type="chat",
                confidence=0.95,
                reasoning="纯问候语"
            )
        
        # 快速路径：记下来（支持多种表达方式）
        if "记下来" in user_lower or ("保存" in user_lower and "方法" in user_lower):
            return RouterDecision(
                task_type="memory",
                confidence=0.95,
                reasoning="用户要求保存方法到记忆"
            )
        
        # 快速路径：生成skill
        if user_lower.startswith("生成skill") or user_lower.startswith("创建skill"):
            return RouterDecision(
                task_type="skill_generation",
                confidence=0.95,
                reasoning="用户要求生成技能"
            )
        
        # 快速路径：简单文件操作
        simple_patterns = [
            (r'查找.*?csv', "simple"),
            (r'查找.*?txt', "simple"),
            (r'查找.*?py', "simple"),
            (r'查找.*?json', "simple"),
            (r'查找.*?xlsx', "simple"),
            (r'查找.*?文件', "simple"),
            (r'搜索.*?文件', "simple"),
            (r'列出.*?目录', "simple"),
            (r'查看.*?目录', "simple"),
            (r'查看.*?文件', "simple"),
            (r'有哪些文件', "simple"),
            (r'显示.*?目录', "simple"),
        ]
        
        for pattern, task_type in simple_patterns:
            if re.search(pattern, user_lower):
                return RouterDecision(
                    task_type=task_type,
                    confidence=0.90,
                    reasoning=f"匹配快速路径: {pattern}"
                )
        
        # 其他情况使用 LLM 判断
        return self.llm_router.route(user_input)

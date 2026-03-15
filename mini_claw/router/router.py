"""Router - 任务路由器

使用向量搜索判断任务类型，实现任务分流
"""

import time
from typing import Optional
from dataclasses import dataclass

from mini_claw.utils.vector_search_simple import TaskTypeVectorRouter


@dataclass
class RouteResult:
    """路由结果"""
    task_type: str  # 'chat', 'simple', 'script', 'agent', 'skill'
    confidence: float  # 置信度 0-1
    reasoning: str  # 判断理由


class TaskRouter:
    """任务路由器
    
    使用向量搜索判断任务应该进入哪种执行模式
    支持 chat, simple, script, agent, skill 五种类型
    """
    
    def __init__(self, use_vector_search: bool = True):
        """初始化路由器
        
        Args:
            use_vector_search: 是否使用向量搜索（默认True）
                              如果False则使用简单的关键词匹配作为备用
        """
        self.use_vector_search = use_vector_search
        self.vector_router: Optional[TaskTypeVectorRouter] = None
        
        if use_vector_search:
            try:
                self.vector_router = TaskTypeVectorRouter()
                print("✅ 向量路由器初始化成功")
            except Exception as e:
                print(f"⚠️ 向量路由器初始化失败: {e}，将使用备用方案")
                self.use_vector_search = False
    
    def route(self, task: str) -> RouteResult:
        """判断任务类型
        
        Args:
            task: 用户任务描述
            
        Returns:
            路由结果，包含任务类型、置信度、理由
        """
        start_time = time.time()
        
        # 首先应用启发式规则（快速路径）
        heuristic_result = self._apply_heuristics(task)
        if heuristic_result:
            elapsed = time.time() - start_time
            print(f"🎯 Router 判断: {heuristic_result.task_type} (置信度: {heuristic_result.confidence:.2f}, 耗时: {elapsed:.3f}s)")
            return heuristic_result
        
        if self.use_vector_search and self.vector_router:
            # 使用向量搜索判断
            task_type, confidence, reasoning = self.vector_router.route(task)
            result = RouteResult(
                task_type=task_type,
                confidence=confidence,
                reasoning=reasoning
            )
        else:
            # 使用备用方案（简单关键词匹配）
            result = self._route_with_fallback(task)
        
        elapsed = time.time() - start_time
        print(f"🎯 Router 判断: {result.task_type} (置信度: {result.confidence:.2f}, 耗时: {elapsed:.3f}s)")
        
        return result
    
    def _apply_heuristics(self, task: str) -> Optional[RouteResult]:
        """应用启发式规则快速判断
        
        对于某些明显特征的任务，直接返回结果，不走向量搜索
        """
        task_lower = task.lower()
        
        # 规则1: 明确提到 skill → skill 类型
        if 'skill' in task_lower or '技能' in task_lower:
            return RouteResult(
                task_type='skill',
                confidence=0.95,
                reasoning='明确提到 skill/技能'
            )
        
        # 规则2: 纯问候语 → chat 类型
        chat_patterns = ['你是谁', '你好', '在吗', 'hello', 'hi ', 'hi，']
        for pattern in chat_patterns:
            if task_lower.strip() == pattern or task_lower.startswith(pattern + '，') or task_lower.startswith(pattern + ' '):
                return RouteResult(
                    task_type='chat',
                    confidence=0.95,
                    reasoning='纯问候语'
                )
        
        # 规则3: 列出/查看文件 → simple 类型
        simple_patterns = ['列出文件', '查看目录', '显示文件', '有哪些文件', 'tree', 'ls ', 'dir ']
        for pattern in simple_patterns:
            if pattern in task_lower:
                return RouteResult(
                    task_type='simple',
                    confidence=0.9,
                    reasoning='文件操作指令'
                )
        
        # 规则4: 包含数据分析关键词但不包含 skill → script 类型
        # 这是为了修正 "分析资金流向" 被误判为 skill 的问题
        data_analysis_keywords = ['分析', '统计', '计算', '分组', '汇总', '资金流向', '交易', '收支']
        has_data_keyword = any(kw in task_lower for kw in data_analysis_keywords)
        
        if has_data_keyword and 'skill' not in task_lower:
            # 进一步判断：如果是复杂的多步骤分析，可能是 agent
            complex_indicators = ['综合', '深度', '完整', '详细', '多步骤', '系统性']
            if any(ind in task_lower for ind in complex_indicators):
                return RouteResult(
                    task_type='agent',
                    confidence=0.75,
                    reasoning='复杂数据分析任务'
                )
            else:
                return RouteResult(
                    task_type='script',
                    confidence=0.8,
                    reasoning='数据分析任务'
                )
        
        # 没有匹配到启发式规则，返回 None 继续使用向量搜索
        return None
    
    def _route_with_fallback(self, task: str) -> RouteResult:
        """备用路由方案（简单关键词匹配）
        
        当向量搜索不可用时使用
        """
        task_lower = task.lower()
        
        # chat 类型关键词
        chat_keywords = ['你是谁', '你好', '在吗', '你能做什么', '帮助', 'hello', 'hi']
        for keyword in chat_keywords:
            if keyword in task_lower:
                return RouteResult(
                    task_type='chat',
                    confidence=0.8,
                    reasoning=f'匹配关键词: {keyword}'
                )
        
        # simple 类型关键词
        simple_keywords = ['列出', '查看目录', '显示文件', 'tree', 'ls', 'dir']
        for keyword in simple_keywords:
            if keyword in task_lower:
                return RouteResult(
                    task_type='simple',
                    confidence=0.8,
                    reasoning=f'匹配关键词: {keyword}'
                )
        
        # skill 类型关键词
        skill_keywords = ['skill', '技能']
        for keyword in skill_keywords:
            if keyword in task_lower:
                return RouteResult(
                    task_type='skill',
                    confidence=0.8,
                    reasoning=f'匹配关键词: {keyword}'
                )
        
        # script 类型关键词
        script_keywords = ['分析', '统计', '计算', 'csv', 'excel', 'json', '数据']
        for keyword in script_keywords:
            if keyword in task_lower:
                return RouteResult(
                    task_type='script',
                    confidence=0.7,
                    reasoning=f'匹配关键词: {keyword}'
                )
        
        # 默认 agent
        return RouteResult(
            task_type='agent',
            confidence=0.5,
            reasoning='无法匹配任何模式，默认使用agent'
        )

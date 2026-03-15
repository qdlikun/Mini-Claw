"""LoopDetector - 循环检测器

检测 Agent 是否陷入循环，触发干预机制
"""

from collections import deque
from dataclasses import dataclass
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

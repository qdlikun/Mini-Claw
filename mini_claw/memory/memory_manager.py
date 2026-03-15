"""Memory Manager - 记忆管理器

管理 Agent 的短期记忆和长期记忆：
- 短期记忆：最近 N 步的执行记录
- 任务摘要：任务执行的关键信息总结
- 知识记忆：执行过程中积累的知识
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any
from datetime import datetime
import json
from pathlib import Path

from mini_claw.config.settings import SHORT_TERM_MEMORY_LIMIT


@dataclass
class StepRecord:
    """单步执行记录"""
    step_number: int
    thought: str
    action: str
    args: Dict[str, Any]
    expect: str
    observation: str
    timestamp: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict:
        """转换为字典"""
        return {
            "step_number": self.step_number,
            "thought": self.thought,
            "action": self.action,
            "args": self.args,
            "expect": self.expect,
            "observation": self.observation,
            "timestamp": self.timestamp.isoformat(),
        }


@dataclass
class TaskSummary:
    """任务摘要"""
    goal: str
    total_steps: int
    key_actions: List[str]
    key_findings: List[str]
    final_result: str
    created_at: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict:
        """转换为字典"""
        return {
            "goal": self.goal,
            "total_steps": self.total_steps,
            "key_actions": self.key_actions,
            "key_findings": self.key_findings,
            "final_result": self.final_result,
            "created_at": self.created_at.isoformat(),
        }


@dataclass
class MemorySummary:
    """记忆摘要"""
    total_steps: int
    summarized_steps: int
    key_findings: List[str] = field(default_factory=list)
    key_actions: List[str] = field(default_factory=list)


class MemoryManager:
    """记忆管理器
    
    管理 Agent 的所有记忆：
    - 短期记忆：最近执行的步骤
    - 任务摘要：任务完成后的总结
    - 知识记忆：执行过程中积累的知识
    """
    
    def __init__(self, short_term_limit: int = SHORT_TERM_MEMORY_LIMIT):
        """初始化记忆管理器
        
        Args:
            short_term_limit: 短期记忆的最大步数
        """
        self.short_term_limit = short_term_limit
        self.steps: List[StepRecord] = []
        self.task_summary: Optional[TaskSummary] = None
        self.knowledge: Dict[str, str] = {}
        self.current_step_number = 0
        
        self.memory_summary: Optional[MemorySummary] = None
        self.summarized_count = 0
    
    def add_step(
        self,
        thought: str,
        action: str,
        args: Dict[str, Any],
        expect: str,
        observation: str,
    ) -> StepRecord:
        """添加执行步骤到记忆
        
        Args:
            thought: 思考内容
            action: 执行的动作
            args: 动作参数
            expect: 预期结果
            observation: 实际观察结果
            
        Returns:
            创建的步骤记录
        """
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
        
        # 保持短期记忆限制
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
        """获取用于 Prompt 的上下文（包含摘要）
        
        Args:
            goal: 当前任务目标
            
        Returns:
            格式化的上下文文本
        """
        lines = []
        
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
    
    def get_recent_steps(self, n: Optional[int] = None) -> List[StepRecord]:
        """获取最近的步骤记录
        
        Args:
            n: 获取的步数，默认返回所有
            
        Returns:
            步骤记录列表
        """
        if n is None or n >= len(self.steps):
            return self.steps.copy()
        return self.steps[-n:].copy()
    
    def get_last_step(self) -> Optional[StepRecord]:
        """获取最后一步记录
        
        Returns:
            最后一步记录，如果没有则返回 None
        """
        if not self.steps:
            return None
        return self.steps[-1]
    
    def format_recent_steps(self, n: Optional[int] = None) -> str:
        """格式化最近的步骤为文本
        
        Args:
            n: 格式化的步数
            
        Returns:
            格式化的步骤文本
        """
        steps = self.get_recent_steps(n)
        if not steps:
            return "（无执行记录）"
        
        lines = []
        for step in steps:
            lines.append(f"步骤 {step.step_number}:")
            lines.append(f"  思考: {step.thought[:100]}...")
            lines.append(f"  动作: {step.action}")
            lines.append(f"  结果: {step.observation[:100]}...")
            lines.append("")
        
        return "\n".join(lines)
    
    def create_task_summary(
        self,
        goal: str,
        final_result: str,
        key_actions: Optional[List[str]] = None,
        key_findings: Optional[List[str]] = None,
    ) -> TaskSummary:
        """创建任务摘要
        
        Args:
            goal: 任务目标
            final_result: 最终结果
            key_actions: 关键动作列表
            key_findings: 关键发现列表
            
        Returns:
            任务摘要
        """
        # 自动提取关键动作
        if key_actions is None:
            key_actions = self._extract_key_actions()
        
        # 自动提取关键发现
        if key_findings is None:
            key_findings = self._extract_key_findings()
        
        self.task_summary = TaskSummary(
            goal=goal,
            total_steps=self.current_step_number,
            key_actions=key_actions,
            key_findings=key_findings,
            final_result=final_result,
        )
        
        return self.task_summary
    
    def _extract_key_actions(self) -> List[str]:
        """提取关键动作"""
        key_actions = []
        for step in self.steps:
            if step.action not in ["reflect", "ask_user"]:
                action_desc = f"{step.action}"
                if step.args:
                    action_desc += f" ({', '.join(step.args.keys())})"
                key_actions.append(action_desc)
        
        # 去重并限制数量
        seen = set()
        unique_actions = []
        for action in key_actions:
            if action not in seen and len(unique_actions) < 10:
                seen.add(action)
                unique_actions.append(action)
        
        return unique_actions
    
    def _extract_key_findings(self) -> List[str]:
        """提取关键发现"""
        findings = []
        
        for step in self.steps:
            # 从观察结果中提取关键信息
            observation = step.observation
            if len(observation) > 20 and len(findings) < 5:
                # 截取前 100 字符作为发现
                finding = observation[:100].replace("\n", " ")
                if finding not in findings:
                    findings.append(finding)
        
        return findings
    
    def store_knowledge(self, key: str, value: str) -> None:
        """存储知识
        
        Args:
            key: 知识键
            value: 知识值
        """
        self.knowledge[key] = value
    
    def get_knowledge(self, key: str) -> Optional[str]:
        """获取知识
        
        Args:
            key: 知识键
            
        Returns:
            知识值，如果不存在返回 None
        """
        return self.knowledge.get(key)
    
    def has_knowledge(self, key: str) -> bool:
        """检查是否存在知识
        
        Args:
            key: 知识键
            
        Returns:
            是否存在
        """
        return key in self.knowledge
    
    def format_knowledge(self) -> str:
        """格式化知识为文本
        
        Returns:
            格式化的知识文本
        """
        if not self.knowledge:
            return "（无知识记录）"
        
        lines = ["已积累的知识:"]
        for key, value in self.knowledge.items():
            lines.append(f"  - {key}: {value[:100]}...")
        
        return "\n".join(lines)
    
    def clear(self) -> None:
        """清空所有记忆"""
        self.steps.clear()
        self.task_summary = None
        self.knowledge.clear()
        self.current_step_number = 0
    
    def save_to_file(self, path: Path) -> None:
        """保存记忆到文件
        
        Args:
            path: 文件路径
        """
        data = {
            "steps": [step.to_dict() for step in self.steps],
            "knowledge": self.knowledge,
            "current_step_number": self.current_step_number,
        }
        
        if self.task_summary:
            data["task_summary"] = self.task_summary.to_dict()
        
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    def load_from_file(self, path: Path) -> None:
        """从文件加载记忆
        
        Args:
            path: 文件路径
        """
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        self.steps = [
            StepRecord(
                step_number=s["step_number"],
                thought=s["thought"],
                action=s["action"],
                args=s["args"],
                expect=s["expect"],
                observation=s["observation"],
                timestamp=datetime.fromisoformat(s["timestamp"]),
            )
            for s in data.get("steps", [])
        ]
        
        self.knowledge = data.get("knowledge", {})
        self.current_step_number = data.get("current_step_number", 0)
        
        # 恢复 task_summary
        if "task_summary" in data:
            ts = data["task_summary"]
            self.task_summary = TaskSummary(
                goal=ts["goal"],
                total_steps=ts["total_steps"],
                key_actions=ts["key_actions"],
                key_findings=ts["key_findings"],
                final_result=ts["final_result"],
                created_at=datetime.fromisoformat(ts["created_at"]),
            )

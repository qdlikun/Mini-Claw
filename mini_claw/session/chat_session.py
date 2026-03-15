"""Chat Session - 会话上下文管理

核心功能：
1. Messages 数组：管理对话历史
2. Context：存储结构化上下文（当前文件、列名、上次结果）
3. 动态构建 System Prompt：注入当前上下文
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
import json


@dataclass
class SessionContext:
    """会话结构化上下文"""
    current_file: Optional[str] = None
    columns: Optional[List[str]] = None
    data_preview: Optional[str] = None
    last_result: Optional[str] = None
    last_task_type: Optional[str] = None
    last_code: Optional[str] = None  # 新增：上次执行的代码
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "current_file": self.current_file,
            "columns": self.columns,
            "data_preview": self.data_preview,
            "last_result": self.last_result[:500] if self.last_result else None,
            "last_task_type": self.last_task_type,
            "last_code": self.last_code[:1000] if self.last_code else None,
        }
    
    def clear(self):
        """清空上下文"""
        self.current_file = None
        self.columns = None
        self.data_preview = None
        self.last_result = None
        self.last_task_type = None


class ChatSession:
    """聊天会话管理
    
    正宗的 LLM 上下文管理方式：
    1. Messages 数组传递对话历史
    2. Context 存储结构化数据
    3. 动态构建 System Prompt
    """
    
    MAX_HISTORY = 20  # 最大历史消息数
    
    def __init__(self, system_prompt: str = ""):
        """初始化会话
        
        Args:
            system_prompt: 基础 System Prompt
        """
        self.base_system_prompt = system_prompt
        self.messages: List[Dict[str, str]] = []
        self.context = SessionContext()
    
    def add_user_message(self, content: str):
        """添加用户消息
        
        Args:
            content: 消息内容
        """
        self.messages.append({
            "role": "user",
            "content": content
        })
        self._trim_history()
    
    def add_assistant_message(self, content: str):
        """添加助手消息
        
        Args:
            content: 消息内容
        """
        self.messages.append({
            "role": "assistant",
            "content": content
        })
        self._trim_history()
    
    def _trim_history(self):
        """裁剪历史消息，保持最大数量"""
        if len(self.messages) > self.MAX_HISTORY:
            self.messages = self.messages[-self.MAX_HISTORY:]
    
    def get_messages_for_llm(self) -> List[Dict[str, str]]:
        """获取传递给 LLM 的消息数组
        
        Returns:
            包含 System Prompt 和对话历史的消息数组
        """
        messages = []
        
        # 添加动态 System Prompt
        system_prompt = self._build_system_prompt()
        messages.append({
            "role": "system",
            "content": system_prompt
        })
        
        # 添加对话历史
        messages.extend(self.messages)
        
        return messages
    
    def _build_system_prompt(self) -> str:
        """构建包含上下文的 System Prompt"""
        parts = [self.base_system_prompt]
        
        # 添加全局路径信息
        parts.append("\n\n" + "=" * 50)
        parts.append("【系统路径信息】")
        parts.append("=" * 50)
        parts.append("工作目录: D:/Dev/MiniClaw/MiniClaw")
        parts.append("数据目录: D:/Dev/MiniClaw/MiniClaw/workspace/data")
        parts.append("技能目录: D:/Dev/MiniClaw/MiniClaw/workspace/skills")
        parts.append("记忆目录: D:/Dev/MiniClaw/MiniClaw/workspace/working_memory")
        parts.append("=" * 50)
        
        # 添加结构化上下文
        context_parts = []
        
        if self.context.current_file:
            context_parts.append(f"【当前文件】\n{self.context.current_file}")
        
        if self.context.columns:
            context_parts.append(f"【列名】\n{json.dumps(self.context.columns, ensure_ascii=False)}")
        
        if self.context.data_preview:
            preview = self.context.data_preview[:300] if len(self.context.data_preview) > 300 else self.context.data_preview
            context_parts.append(f"【数据预览】\n{preview}")
        
        if self.context.last_result:
            result = self.context.last_result[:500] if len(self.context.last_result) > 500 else self.context.last_result
            context_parts.append(f"【上次分析结果】\n{result}")
        
        if context_parts:
            parts.append("\n\n" + "=" * 50)
            parts.append("【当前会话上下文】")
            parts.append("=" * 50)
            parts.extend(context_parts)
            parts.append("=" * 50)
        
        return "\n".join(parts)
    
    def update_context(
        self,
        current_file: str = None,
        columns: List[str] = None,
        data_preview: str = None,
        last_result: str = None,
        last_task_type: str = None,
        last_code: str = None
    ):
        """更新上下文
        
        Args:
            current_file: 当前文件路径
            columns: 列名列表
            data_preview: 数据预览
            last_result: 上次结果
            last_task_type: 上次任务类型
            last_code: 上次执行的代码
        """
        if current_file is not None:
            self.context.current_file = current_file
        if columns is not None:
            self.context.columns = columns
        if data_preview is not None:
            self.context.data_preview = data_preview
        if last_result is not None:
            self.context.last_result = last_result
        if last_task_type is not None:
            self.context.last_task_type = last_task_type
        if last_code is not None:
            self.context.last_code = last_code
    
    def get_context(self) -> SessionContext:
        """获取当前上下文"""
        return self.context
    
    def clear_history(self):
        """清空对话历史"""
        self.messages = []
    
    def clear_context(self):
        """清空上下文"""
        self.context.clear()
    
    def reset(self):
        """重置会话"""
        self.clear_history()
        self.clear_context()
    
    def get_history_summary(self) -> str:
        """获取历史摘要"""
        if not self.messages:
            return "无对话历史"
        
        summary = []
        for i, msg in enumerate(self.messages[-10:], 1):
            role = "用户" if msg["role"] == "user" else "助手"
            content = msg["content"][:50] + "..." if len(msg["content"]) > 50 else msg["content"]
            summary.append(f"{i}. {role}: {content}")
        
        return "\n".join(summary)
    
    def export_session(self) -> Dict[str, Any]:
        """导出会话数据"""
        return {
            "messages": self.messages,
            "context": self.context.to_dict()
        }
    
    def import_session(self, data: Dict[str, Any]):
        """导入会话数据"""
        self.messages = data.get("messages", [])
        context_data = data.get("context", {})
        self.context = SessionContext(
            current_file=context_data.get("current_file"),
            columns=context_data.get("columns"),
            data_preview=context_data.get("data_preview"),
            last_result=context_data.get("last_result"),
            last_task_type=context_data.get("last_task_type")
        )

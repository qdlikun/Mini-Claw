"""Logger - 日志系统

记录 Agent 运行日志：
- Prompt 和 Response
- Action 和 Result
- 错误信息
- 性能指标
"""

import json
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any

from mini_claw.config.settings import LOGS_DIR


class AgentLogger:
    """Agent 日志记录器
    
    记录所有 Agent 活动：
    - Prompt 和 Response
    - Action 执行
    - 错误信息
    """
    
    def __init__(self, log_dir: Optional[Path] = None, task_id: Optional[str] = None):
        """初始化日志记录器
        
        Args:
            log_dir: 日志目录
            task_id: 任务 ID，用于命名日志文件
        """
        self.log_dir = Path(log_dir or LOGS_DIR)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        
        # 创建日志文件
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        if task_id:
            log_file = self.log_dir / f"task_{task_id}_{timestamp}.log"
        else:
            log_file = self.log_dir / f"agent_{timestamp}.log"
        
        # 配置日志
        self.logger = logging.getLogger(f"agent_{task_id or timestamp}")
        self.logger.setLevel(logging.DEBUG)
        
        # 文件处理器
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        
        # 控制台处理器
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        
        # 格式化器
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)
        
        # 添加处理器
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)
        
        # 详细日志文件（JSON 格式）
        self.detail_log = self.log_dir / f"detail_{timestamp}.jsonl"
    
    def log_prompt(self, prompt: str, step: Optional[int] = None) -> None:
        """记录 Prompt
        
        Args:
            prompt: Prompt 文本
            step: 步骤编号
        """
        prefix = f"[Step {step}] " if step is not None else ""
        self.logger.debug(f"{prefix}Prompt:\n{prompt}")
        
        self._write_detail({
            "type": "prompt",
            "step": step,
            "timestamp": datetime.now().isoformat(),
            "content": prompt,
        })
    
    def log_response(self, response: str, step: Optional[int] = None) -> None:
        """记录 Response
        
        Args:
            response: Response 文本
            step: 步骤编号
        """
        prefix = f"[Step {step}] " if step is not None else ""
        self.logger.debug(f"{prefix}Response:\n{response}")
        
        self._write_detail({
            "type": "response",
            "step": step,
            "timestamp": datetime.now().isoformat(),
            "content": response,
        })
    
    def log_action(self, action: str, args: Dict[str, Any], step: Optional[int] = None) -> None:
        """记录 Action
        
        Args:
            action: 动作名称
            args: 动作参数
            step: 步骤编号
        """
        prefix = f"[Step {step}] " if step is not None else ""
        self.logger.info(f"{prefix}Action: {action}, Args: {args}")
        
        self._write_detail({
            "type": "action",
            "step": step,
            "timestamp": datetime.now().isoformat(),
            "action": action,
            "args": args,
        })
    
    def log_observation(self, observation: str, step: Optional[int] = None) -> None:
        """记录 Observation
        
        Args:
            observation: 观察结果
            step: 步骤编号
        """
        prefix = f"[Step {step}] " if step is not None else ""
        # 截断过长的观察结果
        obs_display = observation[:200] + "..." if len(observation) > 200 else observation
        self.logger.info(f"{prefix}Observation: {obs_display}")
        
        self._write_detail({
            "type": "observation",
            "step": step,
            "timestamp": datetime.now().isoformat(),
            "content": observation,
        })
    
    def log_error(self, error: Exception, step: Optional[int] = None) -> None:
        """记录错误
        
        Args:
            error: 异常对象
            step: 步骤编号
        """
        prefix = f"[Step {step}] " if step is not None else ""
        self.logger.error(f"{prefix}Error: {error}", exc_info=True)
        
        self._write_detail({
            "type": "error",
            "step": step,
            "timestamp": datetime.now().isoformat(),
            "error": str(error),
            "error_type": type(error).__name__,
        })
    
    def log_task_start(self, goal: str, max_steps: int) -> None:
        """记录任务开始
        
        Args:
            goal: 任务目标
            max_steps: 最大步数
        """
        self.logger.info(f"Task started: {goal}")
        self.logger.info(f"Max steps: {max_steps}")
        
        self._write_detail({
            "type": "task_start",
            "timestamp": datetime.now().isoformat(),
            "goal": goal,
            "max_steps": max_steps,
        })
    
    def log_task_end(self, success: bool, result: str, total_steps: int) -> None:
        """记录任务结束
        
        Args:
            success: 是否成功
            result: 任务结果
            total_steps: 总步数
        """
        status = "completed" if success else "failed"
        self.logger.info(f"Task {status}: {result}")
        self.logger.info(f"Total steps: {total_steps}")
        
        self._write_detail({
            "type": "task_end",
            "timestamp": datetime.now().isoformat(),
            "success": success,
            "result": result,
            "total_steps": total_steps,
        })
    
    def log_llm_call(self, prompt_length: int, response_length: int, duration_ms: float) -> None:
        """记录 LLM 调用指标
        
        Args:
            prompt_length: Prompt 长度
            response_length: Response 长度
            duration_ms: 调用耗时（毫秒）
        """
        self.logger.debug(f"LLM call: prompt={prompt_length} chars, response={response_length} chars, time={duration_ms:.2f}ms")
        
        self._write_detail({
            "type": "llm_call",
            "timestamp": datetime.now().isoformat(),
            "prompt_length": prompt_length,
            "response_length": response_length,
            "duration_ms": duration_ms,
        })
    
    def _write_detail(self, data: Dict[str, Any]) -> None:
        """写入详细日志
        
        Args:
            data: 日志数据
        """
        try:
            with open(self.detail_log, 'a', encoding='utf-8') as f:
                f.write(json.dumps(data, ensure_ascii=False) + '\n')
        except Exception:
            pass  # 忽略写入错误


# 全局日志记录器
_global_logger: Optional[AgentLogger] = None


def get_logger(task_id: Optional[str] = None) -> AgentLogger:
    """获取全局日志记录器
    
    Args:
        task_id: 任务 ID
        
    Returns:
        日志记录器
    """
    global _global_logger
    if _global_logger is None or task_id:
        _global_logger = AgentLogger(task_id=task_id)
    return _global_logger


def set_logger(logger: AgentLogger) -> None:
    """设置全局日志记录器
    
    Args:
        logger: 日志记录器
    """
    global _global_logger
    _global_logger = logger

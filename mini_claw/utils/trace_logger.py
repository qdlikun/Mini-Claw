"""TraceLogger - 执行追踪日志"""

import json
import time
from dataclasses import dataclass, field, asdict
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional


@dataclass
class TraceStep:
    """单步追踪记录"""
    step_number: int
    timestamp: str
    thought: str
    action: str
    args: Dict[str, Any]
    expect: str
    observation: str
    success: bool = True
    duration_ms: int = 0


@dataclass
class TraceSession:
    """追踪会话"""
    session_id: str
    task: str
    start_time: str
    end_time: str = ""
    total_steps: int = 0
    success: bool = False
    result: str = ""
    steps: List[TraceStep] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data["steps"] = [asdict(s) for s in self.steps]
        return data


class TraceLogger:
    """执行追踪日志器"""
    
    def __init__(self, output_dir: str = "logs/traces"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.current_session: Optional[TraceSession] = None
        self.step_start_time: Optional[float] = None
    
    def start_session(self, task: str, session_id: str = None) -> str:
        if session_id is None:
            session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        self.current_session = TraceSession(
            session_id=session_id,
            task=task,
            start_time=datetime.now().isoformat(),
            steps=[]
        )
        
        self.step_start_time = time.time()
        return session_id
    
    def log_step(self, thought: str, action: str, args: Dict[str, Any],
                 observation: str, success: bool = True, expect: str = "") -> None:
        if not self.current_session:
            return
        
        duration_ms = 0
        if self.step_start_time:
            duration_ms = int((time.time() - self.step_start_time) * 1000)
        
        step = TraceStep(
            step_number=len(self.current_session.steps) + 1,
            timestamp=datetime.now().isoformat(),
            thought=thought,
            action=action,
            args=args,
            expect=expect,
            observation=observation,
            success=success,
            duration_ms=duration_ms
        )
        
        self.current_session.steps.append(step)
        self.current_session.total_steps = len(self.current_session.steps)
        self.step_start_time = time.time()
    
    def end_session(self, success: bool, result: str = "") -> str:
        if not self.current_session:
            return ""
        
        self.current_session.end_time = datetime.now().isoformat()
        self.current_session.success = success
        self.current_session.result = result
        
        trace_file = self.output_dir / f"trace_{self.current_session.session_id}.json"
        with open(trace_file, 'w', encoding='utf-8') as f:
            json.dump(self.current_session.to_dict(), f, ensure_ascii=False, indent=2)
        
        session_id = self.current_session.session_id
        self.current_session = None
        
        return str(trace_file)
    
    def get_current_session_id(self) -> Optional[str]:
        if self.current_session:
            return self.current_session.session_id
        return None
    
    def get_step_count(self) -> int:
        if self.current_session:
            return len(self.current_session.steps)
        return 0

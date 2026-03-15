"""TraceLogger 单元测试"""

import pytest
import json
import os
from pathlib import Path
from mini_claw.utils.trace_logger import TraceLogger, TraceStep, TraceSession


class TestTraceStep:
    
    def test_creation(self):
        """测试创建 TraceStep"""
        step = TraceStep(
            step_number=1,
            timestamp="2026-01-01T00:00:00",
            thought="测试思考",
            action="FILE_READ",
            args={"path": "test.txt"},
            expect="文件内容",
            observation="成功",
            success=True,
            duration_ms=100
        )
        
        assert step.step_number == 1
        assert step.action == "FILE_READ"
        assert step.success is True


class TestTraceSession:
    
    def test_to_dict(self):
        """测试转换为字典"""
        session = TraceSession(
            session_id="test_session",
            task="测试任务",
            start_time="2026-01-01T00:00:00",
            steps=[
                TraceStep(
                    step_number=1,
                    timestamp="2026-01-01T00:00:01",
                    thought="思考",
                    action="TEST",
                    args={},
                    expect="",
                    observation="结果"
                )
            ]
        )
        
        data = session.to_dict()
        
        assert data["session_id"] == "test_session"
        assert len(data["steps"]) == 1


class TestTraceLogger:
    
    def test_start_session(self):
        """测试开始会话"""
        logger = TraceLogger(output_dir="logs/traces")
        
        session_id = logger.start_session(task="测试任务")
        
        assert session_id is not None
        assert logger.current_session is not None
        assert logger.current_session.task == "测试任务"
    
    def test_log_step(self):
        """测试记录步骤"""
        logger = TraceLogger(output_dir="logs/traces")
        logger.start_session(task="测试")
        
        logger.log_step(
            thought="测试思考",
            action="FILE_READ",
            args={"path": "test.txt"},
            observation="文件内容",
            success=True
        )
        
        assert logger.get_step_count() == 1
    
    def test_end_session(self):
        """测试结束会话"""
        logger = TraceLogger(output_dir="logs/traces")
        logger.start_session(task="测试")
        
        logger.log_step(
            thought="思考",
            action="TEST",
            args={},
            observation="结果"
        )
        
        trace_file = logger.end_session(success=True, result="完成")
        
        assert trace_file != ""
        assert logger.current_session is None
        
        trace_path = Path(trace_file)
        assert trace_path.exists()
        
        with open(trace_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        assert data["success"] is True
        assert data["result"] == "完成"
        assert len(data["steps"]) == 1
        
        trace_path.unlink()
    
    def test_get_current_session_id(self):
        """测试获取当前会话 ID"""
        logger = TraceLogger(output_dir="logs/traces")
        
        assert logger.get_current_session_id() is None
        
        session_id = logger.start_session(task="测试")
        assert logger.get_current_session_id() == session_id
    
    def test_multiple_steps(self):
        """测试多个步骤"""
        logger = TraceLogger(output_dir="logs/traces")
        logger.start_session(task="多步骤测试")
        
        for i in range(3):
            logger.log_step(
                thought=f"思考 {i}",
                action=f"ACTION_{i}",
                args={"index": i},
                observation=f"结果 {i}"
            )
        
        assert logger.get_step_count() == 3
        
        trace_file = logger.end_session(success=True)
        trace_path = Path(trace_file)
        trace_path.unlink()

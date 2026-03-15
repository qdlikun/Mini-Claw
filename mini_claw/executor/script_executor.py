"""Script Executor - 数据分析脚本执行器

职责：生成并执行数据分析代码
特点：专业、精准、自动修复
"""

from dataclasses import dataclass
from typing import Optional
import logging
import os

from mini_claw.llm.deepseek_client import DeepSeekClient
from mini_claw.prompt.script_prompt import ScriptPrompt, ScriptContext
from mini_claw.tools.python_executor import PythonExecutor
from mini_claw.config.settings import DEEPSEEK_API_KEY, WORKSPACE_DIR

logger = logging.getLogger(__name__)


@dataclass
class ExecutorResult:
    """执行器结果"""
    success: bool
    output: str
    error: Optional[str] = None
    steps: int = 1
    code: Optional[str] = None
    columns: Optional[list] = None  # 新增：列名
    data_preview: Optional[str] = None  # 新增：数据预览


class ScriptExecutor:
    """数据分析脚本执行器
    
    专门处理数据分析任务：
    1. 生成 Python 代码
    2. 执行代码
    3. 自动修复错误（最多4次）
    4. 返回结果
    """
    
    MAX_FIX_ATTEMPTS = 4  # 最大修复次数（从2增加到4）
    
    def __init__(self, api_key: str = None, workspace_dir: str = None):
        """初始化执行器
        
        Args:
            api_key: DeepSeek API Key
            workspace_dir: 工作目录
        """
        self.llm = DeepSeekClient(api_key=api_key or DEEPSEEK_API_KEY)
        self.prompt = ScriptPrompt()
        self.python_executor = PythonExecutor(
            workspace_dir=workspace_dir or WORKSPACE_DIR
        )
        
        logger.info("ScriptExecutor 初始化完成")
    
    def execute(
        self, 
        user_request: str, 
        file_path: str = None,
        context: ScriptContext = None,
        session_context = None  # 新增：Session Context
    ) -> ExecutorResult:
        """执行数据分析任务
        
        Args:
            user_request: 用户请求
            file_path: 数据文件路径
            context: 执行上下文
            session_context: Session 上下文（包含对话历史）
            
        Returns:
            执行结果
        """
        logger.info(f"ScriptExecutor 执行: {user_request[:50]}...")
        
        if context is None:
            context = ScriptContext(file_path=file_path)
        
        # 如果有 Session Context，合并信息
        if session_context:
            if not file_path and session_context.current_file:
                file_path = session_context.current_file
                context.file_path = file_path
            if not context.columns and session_context.columns:
                context.columns = session_context.columns
            if not context.data_preview and session_context.data_preview:
                context.data_preview = session_context.data_preview
        
        # 如果有文件路径，预读取文件信息
        if file_path and os.path.exists(file_path):
            context = self._enrich_context(file_path, context)
        
        try:
            # 步骤1: 生成代码
            print("   📝 正在生成代码...")
            prompt = self.prompt.build_prompt(user_request, context)
            
            llm_response = self.llm.generate(
                prompt=prompt,
                temperature=0.3,
                max_tokens=2000
            )
            
            code = self.prompt.extract_code(llm_response)
            
            if not code:
                return ExecutorResult(
                    success=False,
                    output="",
                    error="LLM 未生成有效代码",
                    steps=1
                )
            
            print("   ✅ 代码生成完成")
            
            # 增强代码（添加辅助函数）
            enhanced_code = self.prompt.enhance_code(code, file_path)
            
            # 步骤2: 执行代码
            print("   🚀 正在执行代码...")
            result = self.python_executor.execute(enhanced_code)
            
            if result.success:
                print("   ✅ 代码执行成功")
                logger.info("代码执行成功")
                return ExecutorResult(
                    success=True,
                    output=result.stdout or "代码执行完成（无输出）",
                    steps=1,
                    code=code,
                    columns=context.columns,  # 返回列名
                    data_preview=context.data_preview  # 返回数据预览
                )
            
            # 步骤3: 自动修复（最多4次）
            print("   ⚠️ 代码执行失败，尝试自动修复...")
            return self._auto_fix(
                user_request=user_request,
                original_code=enhanced_code,
                error_message=result.stderr,
                context=context,
                attempts_left=self.MAX_FIX_ATTEMPTS
            )
            
        except Exception as e:
            logger.error(f"ScriptExecutor 执行失败: {e}")
            return ExecutorResult(
                success=False,
                output="",
                error=str(e),
                steps=1
            )
    
    def _auto_fix(
        self,
        user_request: str,
        original_code: str,
        error_message: str,
        context: ScriptContext,
        attempts_left: int
    ) -> ExecutorResult:
        """自动修复代码
        
        Args:
            user_request: 原始用户请求
            original_code: 原始代码
            error_message: 错误信息
            context: 执行上下文
            attempts_left: 剩余尝试次数
            
        Returns:
            执行结果
        """
        if attempts_left <= 0:
            logger.info("已达到最大修复次数，停止修复")
            return ExecutorResult(
                success=False,
                output="",
                error=f"代码执行失败，已尝试修复 {self.MAX_FIX_ATTEMPTS} 次。\n\n错误信息：\n{error_message}",
                steps=self.MAX_FIX_ATTEMPTS + 1
            )
        
        attempt_num = self.MAX_FIX_ATTEMPTS - attempts_left + 1
        print(f"   🔧 正在修复代码（第 {attempt_num}/{self.MAX_FIX_ATTEMPTS} 次）...")
        logger.info(f"尝试修复代码（剩余 {attempts_left} 次）...")
        
        try:
            # 构建修复 Prompt
            fix_prompt = self.prompt.build_fix_prompt(
                user_request=user_request,
                previous_code=original_code,
                error_message=error_message,
                context=context
            )
            
            # 请求 LLM 修复
            fixed_response = self.llm.generate(
                prompt=fix_prompt,
                temperature=0.3,
                max_tokens=2000
            )
            
            fixed_code = self.prompt.extract_code(fixed_response)
            
            if not fixed_code:
                print("   ❌ 修复失败：LLM 未返回有效代码")
                return self._auto_fix(
                    user_request=user_request,
                    original_code=original_code,
                    error_message="LLM 未返回修复后的代码",
                    context=context,
                    attempts_left=attempts_left - 1
                )
            
            # 增强修复后的代码
            enhanced_code = self.prompt.enhance_code(fixed_code, context.file_path)
            
            # 执行修复后的代码
            print("   🚀 正在执行修复后的代码...")
            result = self.python_executor.execute(enhanced_code)
            
            if result.success:
                print("   ✅ 代码修复成功！")
                logger.info("代码修复成功")
                return ExecutorResult(
                    success=True,
                    output=f"[代码已自动修复]\n\n{result.stdout or '代码执行完成（无输出）'}",
                    steps=self.MAX_FIX_ATTEMPTS - attempts_left + 2,
                    code=fixed_code
                )
            
            # 继续尝试修复
            print(f"   ⚠️ 修复后仍有错误，继续尝试...")
            return self._auto_fix(
                user_request=user_request,
                original_code=enhanced_code,
                error_message=result.stderr,
                context=context,
                attempts_left=attempts_left - 1
            )
            
        except Exception as e:
            print(f"   ❌ 修复过程出错: {e}")
            logger.error(f"自动修复失败: {e}")
            return self._auto_fix(
                user_request=user_request,
                original_code=original_code,
                error_message=str(e),
                context=context,
                attempts_left=attempts_left - 1
            )
    
    def _enrich_context(self, file_path: str, context: ScriptContext) -> ScriptContext:
        """预读取文件信息，丰富上下文
        
        Args:
            file_path: 文件路径
            context: 当前上下文
            
        Returns:
            丰富后的上下文
        """
        import pandas as pd
        
        try:
            # 智能读取 CSV
            encodings = ['gbk', 'utf-8', 'gb18030', 'latin1']
            df = None
            
            for encoding in encodings:
                try:
                    df = pd.read_csv(file_path, encoding=encoding, nrows=20)
                    break
                except UnicodeDecodeError:
                    continue
                except Exception:
                    continue
            
            if df is not None:
                context.columns = list(df.columns)
                context.data_preview = df.head(5).to_string()
                logger.info(f"预读取文件成功，列名: {context.columns}")
            
        except Exception as e:
            logger.warning(f"预读取文件失败: {e}")
        
        return context

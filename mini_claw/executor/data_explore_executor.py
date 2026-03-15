"""Data Explore Executor - 数据探索执行器

职责：查看数据文件，给出分析建议
特点：像专家一样思考，给出专业建议
"""

from dataclasses import dataclass
from typing import Optional
import logging
import os
import pandas as pd

from mini_claw.llm.deepseek_client import DeepSeekClient
from mini_claw.prompt.data_explore_prompt import DataExplorePrompt, DataExploreContext
from mini_claw.config.settings import DEEPSEEK_API_KEY, WORKSPACE_DIR

logger = logging.getLogger(__name__)


@dataclass
class ExecutorResult:
    """执行器结果"""
    success: bool
    output: str
    error: Optional[str] = None
    steps: int = 1


class DataExploreExecutor:
    """数据探索执行器
    
    用于探索性查看数据文件，给出分析方向建议
    场景：用户说"看看这个文件"、"站在刑侦角度分析这个数据"
    """
    
    def __init__(self, api_key: str = None, workspace_dir: str = None):
        """初始化执行器
        
        Args:
            api_key: DeepSeek API Key
            workspace_dir: 工作目录
        """
        self.llm = DeepSeekClient(api_key=api_key or DEEPSEEK_API_KEY)
        self.prompt = DataExplorePrompt()
        self.workspace_dir = workspace_dir or WORKSPACE_DIR
        
        logger.info("DataExploreExecutor 初始化完成")
    
    def execute(self, user_request: str, file_path: str = None) -> ExecutorResult:
        """执行数据探索
        
        Args:
            user_request: 用户请求
            file_path: 数据文件路径（可选）
            
        Returns:
            执行结果
        """
        logger.info(f"DataExploreExecutor 执行: {user_request[:50]}...")
        
        try:
            # 构建上下文
            context = self._build_context(file_path)
            
            # 构建 Prompt
            prompt = self.prompt.build_prompt(user_request, context)
            
            # 调用 LLM
            logger.info("分析数据中...")
            response = self.llm.generate(
                prompt=prompt,
                temperature=0.7,
                max_tokens=2000
            )
            
            return ExecutorResult(
                success=True,
                output=response.strip(),
                steps=1
            )
            
        except Exception as e:
            logger.error(f"DataExploreExecutor 执行失败: {e}")
            return ExecutorResult(
                success=False,
                output="",
                error=str(e),
                steps=1
            )
    
    def _build_context(self, file_path: str = None) -> DataExploreContext:
        """构建数据探索上下文
        
        Args:
            file_path: 文件路径
            
        Returns:
            数据探索上下文
        """
        context = DataExploreContext()
        
        if not file_path:
            return context
        
        # 解析文件路径
        full_path = self._resolve_path(file_path)
        
        if not full_path or not os.path.exists(full_path):
            logger.warning(f"文件不存在: {file_path}")
            return context
        
        context.file_path = full_path
        
        try:
            # 读取数据预览
            if file_path.endswith('.csv'):
                df = self._read_csv_smart(full_path)
                
                context.columns = list(df.columns)
                context.data_preview = df.head(10).to_string()
                
                # 判断数据类型
                context.data_type = self._detect_data_type(df)
                
        except Exception as e:
            logger.error(f"读取文件失败: {e}")
        
        return context
    
    def _resolve_path(self, file_path: str) -> Optional[str]:
        """解析文件路径
        
        Args:
            file_path: 用户提供的路径
            
        Returns:
            完整路径
        """
        if os.path.isabs(file_path):
            return file_path
        
        # 尝试多个可能的路径
        candidates = [
            file_path,
            os.path.join(self.workspace_dir, file_path),
            os.path.join(self.workspace_dir, "data", file_path),
            os.path.join(self.workspace_dir, "workspace", file_path),
        ]
        
        for candidate in candidates:
            if os.path.exists(candidate):
                return candidate
        
        return None
    
    def _read_csv_smart(self, file_path: str) -> pd.DataFrame:
        """智能读取 CSV 文件
        
        Args:
            file_path: 文件路径
            
        Returns:
            DataFrame
        """
        encodings = ['gbk', 'utf-8', 'gb18030', 'latin1']
        
        for encoding in encodings:
            try:
                return pd.read_csv(file_path, encoding=encoding, nrows=100)
            except UnicodeDecodeError:
                continue
            except Exception as e:
                logger.warning(f"使用 {encoding} 编码读取失败: {e}")
                continue
        
        raise ValueError(f"无法读取文件: {file_path}")
    
    def _detect_data_type(self, df: pd.DataFrame) -> str:
        """检测数据类型
        
        Args:
            df: DataFrame
            
        Returns:
            数据类型（alipay/wechat/bank/unknown）
        """
        columns = [col.lower() for col in df.columns]
        columns_str = ' '.join(columns)
        
        # 支付宝特征
        alipay_keywords = ['交易创建时间', '交易对方信息', '金额', '收/支', '支付宝']
        if any(kw.lower() in columns_str for kw in alipay_keywords):
            return "alipay"
        
        # 微信特征
        wechat_keywords = ['交易时间', '交易类型', '交易对方', '金额', '微信']
        if any(kw.lower() in columns_str for kw in wechat_keywords):
            return "wechat"
        
        # 银行特征
        bank_keywords = ['交易日期', '交易金额', '账户余额', '对方账号', '银行']
        if any(kw.lower() in columns_str for kw in bank_keywords):
            return "bank"
        
        return "unknown"

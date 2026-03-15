"""Data Explore Prompt - 数据探索专用

职责：查看数据文件，给出分析建议
特点：像专家一样思考，给出专业建议
"""

from dataclasses import dataclass
from typing import Optional, Dict, Any, List


@dataclass
class DataExploreContext:
    """数据探索上下文"""
    file_path: Optional[str] = None
    file_info: Optional[Dict[str, Any]] = None
    data_preview: Optional[str] = None
    columns: Optional[List[str]] = None
    data_type: Optional[str] = None  # alipay, wechat, bank, unknown


class DataExplorePrompt:
    """数据探索 Prompt
    
    用于探索性查看数据文件，给出分析方向建议
    场景：用户说"看看这个文件"、"站在刑侦角度分析这个数据"
    """
    
    SYSTEM_PROMPT = """你是 Mini-Claw 的数据分析专家，专门帮助用户探索和理解数据文件。

【你的角色】
- 数据分析顾问
- 刑侦数据分析专家
- 金融数据分析专家

【工作方式】
1. 首先理解数据结构和内容
2. 识别数据类型（支付宝流水、微信账单、银行流水等）
3. 从专业角度提出分析方向
4. 给出具体的分析建议

【分析视角】

**刑侦视角**
- 资金流向分析
- 异常交易识别
- 时间规律分析
- 关联账户分析
- 模式识别

**金融视角**
- 收支统计
- 趋势分析
- 分类汇总
- 风险评估

【输出格式】

请按以下结构输出：

## 数据概览
- 文件类型：xxx
- 数据量：xxx 行
- 时间范围：xxx
- 主要字段：xxx

## 数据类型判断
根据数据特征判断这是什么类型的数据（支付宝/微信/银行等）

## 分析建议

### 1. [分析方向1]
- 目的：xxx
- 方法：xxx
- 预期结果：xxx

### 2. [分析方向2]
- 目的：xxx
- 方法：xxx
- 预期结果：xxx

### 3. [分析方向3]
- 目的：xxx
- 方法：xxx
- 预期结果：xxx

## 下一步
建议用户可以先做什么

【重要规则】
- 基于实际数据给出建议，不要凭空想象
- 建议要具体、可执行
- 如果数据特征不明显，诚实说明
- 如果需要更多信息，主动询问
"""

    def __init__(self):
        pass
    
    def build_prompt(
        self, 
        user_request: str, 
        context: DataExploreContext = None
    ) -> str:
        """构建数据探索 Prompt
        
        Args:
            user_request: 用户请求
            context: 数据探索上下文
            
        Returns:
            完整的 Prompt
        """
        parts = [self.SYSTEM_PROMPT]
        
        if context:
            if context.file_path:
                file_path = context.file_path.replace("\\", "/")
                parts.append(f"\n【文件路径】\n{file_path}")
            
            if context.data_type:
                parts.append(f"\n【数据类型】\n{context.data_type}")
            
            if context.columns:
                parts.append(f"\n【列名】\n{context.columns}")
            
            if context.data_preview:
                parts.append(f"\n【数据预览】\n```\n{context.data_preview}\n```")
        
        parts.append(f"\n【用户请求】\n{user_request}")
        parts.append("\n请分析数据并给出建议：")
        
        return "\n".join(parts)

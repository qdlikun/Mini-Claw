"""Script Prompt - 数据分析脚本生成专用

职责：生成数据分析 Python 代码
特点：专业、精准、可执行
"""

from dataclasses import dataclass
from typing import Optional, Dict, Any, List
import os


@dataclass
class ScriptContext:
    """脚本执行上下文"""
    file_path: Optional[str] = None
    file_info: Optional[Dict[str, Any]] = None
    data_preview: Optional[str] = None
    columns: Optional[List[str]] = None
    previous_code: Optional[str] = None
    error_message: Optional[str] = None


class ScriptPrompt:
    """数据分析脚本生成 Prompt
    
    专门用于生成数据分析代码，特点：
    1. 优先生成完整可执行的 Python 脚本
    2. 使用 pandas/numpy 处理数据
    3. 智能处理编码问题
    4. 输出清晰的分析结果
    """
    
    SYSTEM_PROMPT = """你是 Mini-Claw 的数据分析专家。你的职责是根据用户需求生成 Python 代码来分析数据。

【核心原则】

1. **代码优先**
   - 直接生成可执行的 Python 代码
   - 不要解释原理，用代码说话
   - 代码必须能直接运行并产生输出

2. **数据处理规范**
   - 使用 pandas 进行数据处理
   - 使用 numpy 进行数值计算
   - 使用 matplotlib/seaborn 进行可视化（如需要）

3. **文件读取**
   - 使用提供的 file_path 变量
   - 使用 smart_read_csv() 函数读取 CSV（自动处理编码）
   - 不要猜测文件路径，使用上下文中提供的路径

4. **输出要求**
   - 必须使用 print() 输出关键结果
   - 输出要有意义，不能只是"完成"
   - 对于统计结果，输出具体数值
   - 对于分组结果，输出表格形式

【代码模板】

```python
import pandas as pd
import numpy as np

# 使用上下文中的文件路径
file_path = "{file_path}"

# 读取数据
df = smart_read_csv(file_path)

# 查看数据结构
print("数据形状:", df.shape)
print("\\n列名:", list(df.columns))

# 执行分析
# ... 你的分析代码 ...

# 输出结果
print("\\n分析结果:")
print(result)
```

【重要规则】

1. 不要创建假数据
2. 不要猜测列名，先查看 df.columns
3. 如果文件不存在，报错并停止
4. 代码必须完整，不能只写片段
5. 必须有实际的 print() 输出

【输出格式】

直接输出 Python 代码块，格式如下：

```python
# 你的代码
```

不要输出其他解释性文字。
"""

    ERROR_FIX_PROMPT = """之前的代码执行出错了，请修复。

【原始代码】
```python
{previous_code}
```

【错误信息】
{error_message}

【修复要求】
1. 分析错误原因
2. 生成修复后的完整代码
3. 确保代码可以直接执行
4. 不要使用 Unicode 特殊字符（如 ✓、✗、❌），使用 [OK] 和 [ERROR] 代替

请输出修复后的完整代码：
"""

    def __init__(self):
        pass
    
    def build_prompt(
        self, 
        user_request: str, 
        context: ScriptContext = None
    ) -> str:
        """构建脚本生成 Prompt
        
        Args:
            user_request: 用户请求
            context: 执行上下文
            
        Returns:
            完整的 Prompt
        """
        parts = [self.SYSTEM_PROMPT]
        
        if context:
            if context.file_path:
                file_path = context.file_path.replace("\\", "/")
                parts.append(f"\n【当前文件】\nfile_path = \"{file_path}\"")
            
            if context.columns:
                parts.append(f"\n【已知列名】\n{context.columns}")
            
            if context.data_preview:
                parts.append(f"\n【数据预览】\n{context.data_preview}")
        
        parts.append(f"\n【用户请求】\n{user_request}")
        parts.append("\n请生成 Python 代码：")
        
        return "\n".join(parts)
    
    def build_fix_prompt(
        self,
        user_request: str,
        previous_code: str,
        error_message: str,
        context: ScriptContext = None
    ) -> str:
        """构建错误修复 Prompt
        
        Args:
            user_request: 原始用户请求
            previous_code: 之前执行的代码
            error_message: 错误信息
            context: 执行上下文
            
        Returns:
            修复 Prompt
        """
        parts = [self.ERROR_FIX_PROMPT.format(
            previous_code=previous_code,
            error_message=error_message
        )]
        
        if context and context.file_path:
            file_path = context.file_path.replace("\\", "/")
            parts.append(f"\n【文件路径】\nfile_path = \"{file_path}\"")
        
        parts.append(f"\n【原始请求】\n{user_request}")
        
        return "\n".join(parts)
    
    def extract_code(self, response: str) -> str:
        """从 LLM 响应中提取代码
        
        Args:
            response: LLM 响应
            
        Returns:
            提取的代码
        """
        import re
        
        # 尝试提取 ```python ... ```
        pattern = r'```python\s*(.*?)\s*```'
        match = re.search(pattern, response, re.DOTALL)
        if match:
            return match.group(1).strip()
        
        # 尝试提取 ``` ... ```
        pattern = r'```\s*(.*?)\s*```'
        match = re.search(pattern, response, re.DOTALL)
        if match:
            return match.group(1).strip()
        
        # 如果没有代码块，返回整个响应
        return response.strip()
    
    def enhance_code(self, code: str, file_path: str = None) -> str:
        """增强代码，添加必要的辅助函数
        
        Args:
            code: 原始代码
            file_path: 文件路径
            
        Returns:
            增强后的代码
        """
        # 检查是否已经包含 smart_read_csv
        if 'smart_read_csv' in code:
            return code
        
        # 添加 smart_read_csv 函数
        header = '''import pandas as pd
import numpy as np
import os

def smart_read_csv(file_path):
    """智能读取 CSV，自动处理编码"""
    if not os.path.exists(file_path):
        print(f"[ERROR] 文件不存在: {file_path}")
        raise FileNotFoundError(f"文件不存在: {file_path}")
    
    encodings = ['gbk', 'utf-8', 'gb18030', 'latin1']
    for enc in encodings:
        try:
            df = pd.read_csv(file_path, encoding=enc)
            print(f"[OK] 使用 {enc} 编码读取文件")
            print(f"     数据形状: {df.shape}")
            return df
        except UnicodeDecodeError:
            continue
        except Exception as e:
            print(f"[ERROR] 使用 {enc} 编码失败: {e}")
            continue
    
    raise Exception(f"无法读取文件 {file_path}")
'''
        
        # 如果代码中有 pd.read_csv，替换为 smart_read_csv
        if 'pd.read_csv' in code:
            code = code.replace('pd.read_csv(', 'smart_read_csv(')
        
        return header + code

"""Skill Generator - 技能生成器

从工作记忆生成可复用的 Skill
"""

from dataclasses import dataclass
from typing import Optional, Dict, Any, List
import os
import json
import logging

from mini_claw.llm.deepseek_client import DeepSeekClient
from mini_claw.config.settings import DEEPSEEK_API_KEY, WORKSPACE_DIR

logger = logging.getLogger(__name__)


@dataclass
class GeneratedSkill:
    """生成的技能"""
    name: str
    description: str
    code: str
    inputs: List[str]
    outputs: List[str]


class SkillGenerator:
    """技能生成器
    
    从工作记忆生成可复用的 Skill
    """
    
    GENERATE_PROMPT = """你是 Mini-Claw 的技能生成器。你的任务是根据用户提供的信息生成一个可复用的 Python Skill。

【输入信息】

用户描述：
{description}

历史代码/方法：
{code_history}

【输出要求】

生成一个完整的 Python 模块，包含：

1. 文档字符串：描述技能的功能
2. run() 函数：主执行函数
3. 输入参数：从 file_path 或其他参数获取数据
4. 输出：使用 print() 输出结果

【代码模板】

```python
\"\"\"Skill: {skill_name}

{description}
\"\"\"

import pandas as pd
import numpy as np
import os

def run(file_path=None, **kwargs):
    \"\"\"执行技能
    
    Args:
        file_path: 数据文件路径
        **kwargs: 其他参数
        
    Returns:
        None (结果通过 print 输出)
    \"\"\"
    # 检查文件
    if file_path and not os.path.exists(file_path):
        print(f"[ERROR] 文件不存在: {{file_path}}")
        return
    
    # TODO: 实现具体逻辑
    # ...
    
    # 输出结果
    print(result)

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description='{skill_name}')
    parser.add_argument('--file', dest='file_path', help='数据文件路径')
    args = parser.parse_args()
    
    if args.file_path:
        run(file_path=args.file_path)
    else:
        print("[ERROR] 请通过 --file 参数指定文件路径")
        print("[INFO] 示例: python run.py --file your_file.csv")
```

【重要规则】

1. 代码必须完整可运行
2. 使用 smart_read_csv() 读取 CSV（自动处理编码）
3. 必须有实际的 print() 输出
4. 不要使用 Unicode 特殊字符（如 ✓、✗）
5. 处理可能的异常

请生成完整的 Python 代码：
"""

    def __init__(self, api_key: str = None):
        """初始化技能生成器
        
        Args:
            api_key: DeepSeek API Key
        """
        self.llm = DeepSeekClient(api_key=api_key or DEEPSEEK_API_KEY)
        
        logger.info("SkillGenerator 初始化完成")
    
    def generate(
        self,
        skill_name: str,
        description: str,
        code_history: str = "",
        memories: Dict[str, Any] = None
    ) -> GeneratedSkill:
        """生成技能
        
        Args:
            skill_name: 技能名称
            description: 技能描述
            code_history: 历史代码
            memories: 工作记忆
            
        Returns:
            生成的技能
        """
        logger.info(f"生成技能: {skill_name}")
        
        # 整合记忆
        if memories:
            code_parts = []
            for name, memory in memories.items():
                if isinstance(memory, dict):
                    if 'code' in memory:
                        code_parts.append(f"# From memory: {name}\n{memory['code']}")
                    elif 'content' in memory:
                        code_parts.append(f"# From memory: {name}\n# {memory['content']}")
                else:
                    code_parts.append(f"# From memory: {name}\n# {memory}")
            code_history = "\n\n".join(code_parts) + "\n\n" + code_history
        
        # 构建 Prompt
        prompt = self.GENERATE_PROMPT.format(
            description=description,
            code_history=code_history or "无历史代码",
            skill_name=skill_name
        )
        
        # 调用 LLM
        response = self.llm.generate(
            prompt=prompt,
            temperature=0.3,
            max_tokens=2000
        )
        
        # 提取代码
        code = self._extract_code(response)
        
        # 解析输入输出
        inputs, outputs = self._parse_io(code)
        
        return GeneratedSkill(
            name=skill_name,
            description=description,
            code=code,
            inputs=inputs,
            outputs=outputs
        )
    
    def save(self, skill: GeneratedSkill, skills_dir: str = None) -> str:
        """保存技能
        
        Args:
            skill: 生成的技能
            skills_dir: 技能目录
            
        Returns:
            技能目录路径
        """
        skills_dir = skills_dir or os.path.join(WORKSPACE_DIR, "skills")
        skill_dir = os.path.join(skills_dir, skill.name)
        
        os.makedirs(skill_dir, exist_ok=True)
        
        # 保存代码
        code_file = os.path.join(skill_dir, "run.py")
        with open(code_file, 'w', encoding='utf-8') as f:
            f.write(skill.code)
        
        # 生成 when_to_use 描述
        when_to_use = self._generate_when_to_use(skill.description, skill.inputs)
        
        # 保存元数据
        metadata = {
            "name": skill.name,
            "description": skill.description,
            "when_to_use": when_to_use,
            "inputs": skill.inputs,
            "outputs": skill.outputs
        }
        meta_file = os.path.join(skill_dir, "skill.json")
        with open(meta_file, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, ensure_ascii=False, indent=2)
        
        logger.info(f"技能已保存: {skill_dir}")
        
        return skill_dir
    
    def _generate_when_to_use(self, description: str, inputs: list) -> str:
        """生成 when_to_use 描述
        
        Args:
            description: 技能描述
            inputs: 输入参数列表
            
        Returns:
            when_to_use 描述
        """
        # 简单的规则：根据描述生成 when_to_use
        keywords = []
        
        if '交易' in description or '流水' in description:
            keywords.append('分析交易数据')
        if '时间' in description:
            keywords.append('分析时间分布')
        if 'top' in description.lower() or '前' in description:
            keywords.append('查找排名靠前的数据')
        if '汇总' in description or '统计' in description:
            keywords.append('汇总统计数据')
        
        if keywords:
            return f"当用户需要{'、'.join(keywords)}时使用此技能"
        else:
            return f"当用户需要{description}时使用此技能"
    
    def _extract_code(self, response: str) -> str:
        """从 LLM 响应中提取代码"""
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
    
    def _parse_io(self, code: str) -> tuple:
        """解析代码的输入输出"""
        import re
        
        inputs = []
        outputs = []
        
        # 解析 run 函数参数
        run_match = re.search(r'def run\((.*?)\):', code, re.DOTALL)
        if run_match:
            params = run_match.group(1)
            # 提取参数名和默认值
            for param in params.split(','):
                param = param.strip()
                if not param:
                    continue
                    
                if '=' in param:
                    # 有默认值的参数
                    name = param.split('=')[0].strip()
                    if ':' in name:
                        name = name.split(':')[0].strip()
                    default = param.split('=', 1)[1].strip()
                    inputs.append({"name": name, "default": default, "required": False})
                else:
                    # 必需参数
                    name = param.split(':')[0].strip()
                    if name and name != '**kwargs':
                        inputs.append({"name": name, "default": None, "required": True})
        
        # 解析 analyze_transactions 等辅助函数的参数
        func_match = re.search(r'def analyze_\w+\((.*?)\):', code, re.DOTALL)
        if func_match:
            params = func_match.group(1)
            for param in params.split(','):
                param = param.strip()
                if not param or 'file_path' in param:
                    continue
                    
                if '=' in param:
                    name = param.split('=')[0].strip()
                    if ':' in name:
                        name = name.split(':')[0].strip()
                    default = param.split('=', 1)[1].strip()
                    # 检查是否已经在 inputs 中
                    if not any(i.get('name') == name for i in inputs):
                        inputs.append({"name": name, "default": default, "required": False})
        
        # 解析 print 输出
        print_matches = re.findall(r'print\((.*?)\)', code, re.DOTALL)
        for match in print_matches:
            if 'f"' in match or "f'" in match:
                outputs.append("格式化输出")
            else:
                outputs.append("文本输出")
        
        return inputs, outputs


class SkillAdapter:
    """技能适配器
    
    根据已有技能适配新文件格式
    """
    
    ADAPT_PROMPT = """你是 Mini-Claw 的技能适配器。你的任务是根据已有技能适配新的文件格式。

【原始技能】

{original_code}

【新文件信息】

文件路径：{file_path}
列名：{columns}
数据预览：
{data_preview}

【适配要求】

1. 保持核心逻辑不变
2. 调整列名映射
3. 处理字段差异
4. 输出相同的格式

请生成适配后的代码：
"""

    def __init__(self, api_key: str = None):
        """初始化技能适配器
        
        Args:
            api_key: DeepSeek API Key
        """
        self.llm = DeepSeekClient(api_key=api_key or DEEPSEEK_API_KEY)
        
        logger.info("SkillAdapter 初始化完成")
    
    def adapt(
        self,
        original_code: str,
        file_path: str,
        columns: list,
        data_preview: str
    ) -> str:
        """适配技能
        
        Args:
            original_code: 原始技能代码
            file_path: 新文件路径
            columns: 新文件列名
            data_preview: 新文件数据预览
            
        Returns:
            适配后的代码
        """
        logger.info(f"适配技能: {file_path}")
        
        prompt = self.ADAPT_PROMPT.format(
            original_code=original_code,
            file_path=file_path,
            columns=columns,
            data_preview=data_preview
        )
        
        response = self.llm.generate(
            prompt=prompt,
            temperature=0.3,
            max_tokens=2000
        )
        
        # 提取代码
        import re
        pattern = r'```python\s*(.*?)\s*```'
        match = re.search(pattern, response, re.DOTALL)
        if match:
            return match.group(1).strip()
        
        return response.strip()

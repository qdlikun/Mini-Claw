"""Skill Manager - 技能管理器

管理和执行预定义的 skills
"""

from typing import Dict, Any, Optional
from pathlib import Path
import json


class SkillManager:
    """技能管理器
    
    管理和执行预定义的技能
    """
    
    def __init__(self, skills_dir: Optional[Path] = None):
        """初始化技能管理器
        
        Args:
            skills_dir: 技能目录，默认为项目根目录下的 skills/
        """
        self.skills: Dict[str, Any] = {}
        self.skills_dir = skills_dir or Path(__file__).parent.parent.parent / "skills"
        
        # 注册内置技能
        self._register_builtin_skills()
    
    def _register_builtin_skills(self):
        """注册内置技能"""
        from mini_claw.tools.workspace_tools import WorkspaceTools
        from mini_claw.tools.file_tools import FileTools
        from mini_claw.tools.python_executor import PythonExecutor
        from mini_claw.config.settings import WORKSPACE_DIR
        
        workspace_tools = WorkspaceTools()
        file_tools = FileTools(workspace_tools)
        python_executor = PythonExecutor(workspace_dir=WORKSPACE_DIR)
        
        # 文件操作技能
        self.register_skill(
            "file_operations",
            "文件操作技能：读取、写入、查找文件",
            self._create_file_operations_handler(file_tools)
        )
        
        # 数据分析技能
        self.register_skill(
            "data_analysis",
            "数据分析技能：分析 CSV、JSON 等数据文件",
            self._create_data_analysis_handler(file_tools, python_executor)
        )
        
        # 代码执行技能
        self.register_skill(
            "code_execution",
            "代码执行技能：执行 Python 代码",
            self._create_code_execution_handler(python_executor)
        )
    
    def register_skill(self, name: str, description: str, handler):
        """注册技能
        
        Args:
            name: 技能名称
            description: 技能描述
            handler: 技能处理函数
        """
        self.skills[name] = {
            "name": name,
            "description": description,
            "handler": handler
        }
    
    def execute_skill(self, name: str, **kwargs) -> Any:
        """执行技能
        
        Args:
            name: 技能名称
            **kwargs: 技能参数
            
        Returns:
            技能执行结果
            
        Raises:
            ValueError: 技能不存在
        """
        if name not in self.skills:
            # 尝试模糊匹配
            for skill_name in self.skills:
                if name.lower() in skill_name.lower() or skill_name.lower() in name.lower():
                    name = skill_name
                    break
            else:
                raise ValueError(f"技能 '{name}' 不存在")
        
        skill = self.skills[name]
        return skill["handler"](**kwargs)
    
    def list_skills(self) -> Dict[str, str]:
        """列出所有技能
        
        Returns:
            技能名称和描述的字典
        """
        return {name: info["description"] for name, info in self.skills.items()}
    
    def _create_file_operations_handler(self, file_tools):
        """创建文件操作技能处理器"""
        def handler(action: str = "read", path: str = "", content: str = ""):
            if action == "read":
                return file_tools.read(path)
            elif action == "write":
                return file_tools.write(path, content)
            elif action == "list":
                return file_tools.list_dir(path)
            else:
                raise ValueError(f"未知的文件操作: {action}")
        return handler
    
    def _create_data_analysis_handler(self, file_tools, python_executor):
        """创建数据分析技能处理器"""
        def handler(action: str = "analyze", path: str = ""):
            if not path:
                return "错误: 未指定文件路径"
            
            # 读取文件
            try:
                content = file_tools.read_file(path)
            except Exception as e:
                return f"读取文件失败: {e}"
            
            # 根据文件类型分析
            if path.endswith('.csv'):
                code = f"""
import pandas as pd
from io import StringIO

# 读取 CSV
df = pd.read_csv(StringIO('''{content}'''))

# 输出基本信息
print("数据形状:", df.shape)
print("\\n列名:", list(df.columns))
print("\\n前5行:")
print(df.head())
print("\\n数据类型:")
print(df.dtypes)
print("\\n统计信息:")
print(df.describe())
"""
            elif path.endswith('.json'):
                code = f"""
import json

# 读取 JSON
data = json.loads('''{content}''')

# 输出基本信息
print("数据类型:", type(data))
if isinstance(data, dict):
    print("\\n键:", list(data.keys()))
    print("\\n内容:")
    print(json.dumps(data, indent=2, ensure_ascii=False))
elif isinstance(data, list):
    print("\\n列表长度:", len(data))
    print("\\n前5项:")
    for i, item in enumerate(data[:5]):
        print(f"  {{i}}: {{item}}")
"""
            else:
                return f"不支持的文件类型: {path}"
            
            # 执行分析代码
            result = python_executor.execute(code)
            return result.stdout if result.returncode == 0 else result.stderr
        
        return handler
    
    def _create_code_execution_handler(self, python_executor):
        """创建代码执行技能处理器"""
        def handler(code: str = ""):
            if not code:
                return "错误: 未提供代码"
            
            result = python_executor.execute(code)
            return result.stdout if result.returncode == 0 else result.stderr
        
        return handler

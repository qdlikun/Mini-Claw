"""Skill Executor - 技能执行器

职责：执行已学习的技能
特点：直接调用，无需推理
"""

from dataclasses import dataclass
from typing import Optional, Dict, Any
import logging
import json
import os
import subprocess

from mini_claw.skills.skill_loader import SkillLoader
from mini_claw.config.settings import WORKSPACE_DIR

logger = logging.getLogger(__name__)


@dataclass
class SkillResult:
    """Skill 执行结果"""
    success: bool
    output: str
    error: Optional[str] = None
    skill_name: str = ""


class SkillExecutor:
    """技能执行器
    
    执行已学习的技能
    """
    
    def __init__(self, workspace_dir: str = None):
        """初始化执行器
        
        Args:
            workspace_dir: 工作目录
        """
        self.skill_loader = SkillLoader()
        self.workspace_dir = workspace_dir or WORKSPACE_DIR
        
        logger.info("SkillExecutor 初始化完成")
    
    def execute(self, skill_name: str, file_path: str = None, params: dict = None) -> SkillResult:
        """执行技能
        
        Args:
            skill_name: 技能名称
            file_path: 文件路径（可选）
            params: 其他参数字典（可选）
            
        Returns:
            执行结果
        """
        logger.info(f"SkillExecutor 执行: {skill_name}")
        
        # 检查技能是否存在
        if not self.skill_loader.has_skill(skill_name):
            return SkillResult(
                success=False,
                output="",
                error=f"技能 '{skill_name}' 不存在",
                skill_name=skill_name
            )
        
        try:
            # 获取技能
            skill = self.skill_loader.get_skill(skill_name)
            
            # 构建 run.py 路径
            run_py = skill.path / "run.py"
            
            if not run_py.exists():
                return SkillResult(
                    success=False,
                    output="",
                    error=f"技能文件不存在: {run_py}",
                    skill_name=skill_name
                )
            
            # 执行 run.py
            cmd = ["python", str(run_py)]
            if file_path:
                cmd.extend(["--file", file_path])
            
            # 添加额外参数
            if params:
                for key, value in params.items():
                    if isinstance(value, list):
                        # 列表参数用逗号分隔
                        cmd.extend([f"--{key}", ",".join(str(v) for v in value)])
                    else:
                        cmd.extend([f"--{key}", str(value)])
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=60
            )
            
            if result.returncode == 0:
                return SkillResult(
                    success=True,
                    output=result.stdout,
                    skill_name=skill_name
                )
            else:
                return SkillResult(
                    success=False,
                    output=result.stdout,
                    error=result.stderr,
                    skill_name=skill_name
                )
            
        except Exception as e:
            logger.error(f"技能执行失败: {e}")
            return SkillResult(
                success=False,
                output="",
                error=str(e),
                skill_name=skill_name
            )
    
    def list_skills(self) -> Dict[str, str]:
        """列出所有可用技能
        
        Returns:
            技能名称和描述的字典
        """
        skills = {}
        for skill in self.skill_loader.list_skills():
            skills[skill.name] = skill.description
        return skills
    
    def has_skill(self, skill_name: str) -> bool:
        """检查技能是否存在
        
        Args:
            skill_name: 技能名称
            
        Returns:
            是否存在
        """
        return self.skill_loader.has_skill(skill_name)
    
    def create_skill_from_memory(
        self,
        skill_name: str,
        description: str,
        code: str
    ) -> bool:
        """从记忆创建技能
        
        Args:
            skill_name: 技能名称
            description: 技能描述
            code: 技能代码
            
        Returns:
            是否创建成功
        """
        try:
            # 创建技能目录
            skill_dir = os.path.join(self.workspace_dir, "skills", skill_name)
            os.makedirs(skill_dir, exist_ok=True)
            
            # 保存技能代码
            code_file = os.path.join(skill_dir, "run.py")
            with open(code_file, 'w', encoding='utf-8') as f:
                f.write(code)
            
            # 保存技能元数据
            metadata = {
                "name": skill_name,
                "description": description
            }
            meta_file = os.path.join(skill_dir, "skill.json")
            with open(meta_file, 'w', encoding='utf-8') as f:
                json.dump(metadata, f, ensure_ascii=False, indent=2)
            
            # 重新加载技能
            self.skill_manager._register_builtin_skills()
            
            logger.info(f"技能创建成功: {skill_name}")
            return True
            
        except Exception as e:
            logger.error(f"技能创建失败: {e}")
            return False

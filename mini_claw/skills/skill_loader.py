"""Skill Loader - Skill 加载器

加载和管理 Skill：
- 扫描 skills/ 目录
- 解析 skill.md 元数据
- 注册和运行 Skill
"""

import json
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Any

from mini_claw.config.settings import SKILLS_DIR, WORKSPACE_DIR


@dataclass
class Skill:
    """Skill 定义"""
    name: str
    description: str
    when_to_use: str
    path: Path
    parameters: Dict[str, str] = field(default_factory=dict)
    
    def __repr__(self) -> str:
        return f"Skill({self.name})"


class SkillError(Exception):
    """Skill 错误"""
    pass


class SkillNotFoundError(SkillError):
    """Skill 未找到"""
    pass


class SkillLoader:
    """Skill 加载器
    
    管理所有 Skill：
    - 扫描 skills/ 目录
    - 解析 skill.md
    - 注册 Skill
    - 执行 Skill
    """
    
    def __init__(self, skills_dir: Optional[Path] = None):
        """初始化 Skill 加载器
        
        Args:
            skills_dir: Skill 目录，默认使用 workspace/skills/
        """
        if skills_dir is None:
            self.skills_dir = SKILLS_DIR
        else:
            self.skills_dir = Path(skills_dir)
        
        self.skills: Dict[str, Skill] = {}
        self._scan_skills()
    
    def _scan_skills(self) -> None:
        """扫描 skills 目录"""
        if not self.skills_dir.exists():
            return
        
        for skill_path in self.skills_dir.iterdir():
            if skill_path.is_dir():
                try:
                    skill = self._load_skill(skill_path)
                    if skill:
                        self.skills[skill.name] = skill
                except Exception as e:
                    print(f"警告: 加载 Skill {skill_path.name} 失败: {e}")
    
    def _load_skill(self, skill_path: Path) -> Optional[Skill]:
        """加载单个 Skill
        
        Args:
            skill_path: Skill 目录路径
            
        Returns:
            Skill 对象，如果无效返回 None
        """
        skill_md = skill_path / "skill.md"
        skill_json = skill_path / "skill.json"
        run_py = skill_path / "run.py"
        
        # 优先解析 skill.md，其次 skill.json
        if skill_md.exists():
            metadata = self._parse_skill_md(skill_md)
        elif skill_json.exists():
            metadata = self._parse_skill_json(skill_json)
        else:
            return None
        
        if not metadata.get("name"):
            return None
        
        return Skill(
            name=metadata["name"],
            description=metadata.get("description", ""),
            when_to_use=metadata.get("when_to_use", metadata.get("when_to_use", "")),
            path=skill_path,
            parameters=metadata.get("parameters", {}),
        )
    
    def _parse_skill_json(self, skill_json: Path) -> Dict[str, Any]:
        """解析 skill.json 文件
        
        Args:
            skill_json: skill.json 文件路径
            
        Returns:
            解析后的元数据
        """
        with open(skill_json, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # 将 inputs 列表转换为字典格式
        parameters = {}
        inputs = data.get("inputs", [])
        if isinstance(inputs, list):
            for item in inputs:
                if isinstance(item, str):
                    parameters[item] = ""
                elif isinstance(item, dict) and "name" in item:
                    parameters[item["name"]] = item.get("description", "")
        elif isinstance(inputs, dict):
            parameters = inputs
        
        return {
            "name": data.get("name", ""),
            "description": data.get("description", ""),
            "when_to_use": data.get("when_to_use", data.get("description", "")),
            "parameters": parameters
        }
    
    def _parse_skill_md(self, skill_md: Path) -> Dict[str, Any]:
        """解析 skill.md 文件
        
        Args:
            skill_md: skill.md 文件路径
            
        Returns:
            解析后的元数据
        """
        content = skill_md.read_text(encoding='utf-8')
        
        metadata = {}
        current_section = None
        current_content = []
        
        for line in content.split('\n'):
            # 检查是否是章节标题
            if line.startswith('##'):
                # 保存上一个章节
                if current_section:
                    metadata[current_section] = '\n'.join(current_content).strip()
                
                # 开始新章节
                current_section = line[2:].strip().lower().replace(' ', '_')
                current_content = []
            elif current_section is not None:
                current_content.append(line)
        
        # 保存最后一个章节
        if current_section:
            metadata[current_section] = '\n'.join(current_content).strip()
        
        # 解析参数
        if 'parameters' in metadata:
            params = {}
            for line in metadata['parameters'].split('\n'):
                if ':' in line:
                    key, value = line.split(':', 1)
                    params[key.strip()] = value.strip()
            metadata['parameters'] = params
        
        return metadata
    
    def get_skill(self, name: str) -> Optional[Skill]:
        """获取 Skill
        
        Args:
            name: Skill 名称
            
        Returns:
            Skill 对象，如果不存在返回 None
        """
        return self.skills.get(name)
    
    def list_skills(self) -> List[Skill]:
        """列出所有 Skill
        
        Returns:
            Skill 列表
        """
        return list(self.skills.values())
    
    def has_skill(self, name: str) -> bool:
        """检查是否存在 Skill
        
        Args:
            name: Skill 名称
            
        Returns:
            是否存在
        """
        return name in self.skills
    
    def run_skill(self, name: str, **kwargs) -> str:
        """运行 Skill
        
        Args:
            name: Skill 名称
            **kwargs: 传递给 Skill 的参数
            
        Returns:
            Skill 执行结果
            
        Raises:
            SkillNotFoundError: Skill 不存在
            SkillError: 执行失败
        """
        skill = self.get_skill(name)
        if not skill:
            raise SkillNotFoundError(f"Skill 不存在: {name}")
        
        run_py = skill.path / "run.py"
        
        if not run_py.exists():
            raise SkillError(f"Skill {name} 缺少 run.py")
        
        # 构建命令
        cmd = ["python", str(run_py)]
        
        # 添加参数
        for key, value in kwargs.items():
            cmd.extend([f"--{key}", str(value)])
        
        try:
            # 执行 Skill
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=60,
                cwd=WORKSPACE_DIR,
            )
            
            if result.returncode != 0:
                raise SkillError(f"Skill 执行失败: {result.stderr}")
            
            return result.stdout
            
        except subprocess.TimeoutExpired:
            raise SkillError("Skill 执行超时")
        except Exception as e:
            raise SkillError(f"Skill 执行错误: {e}")
    
    def get_skill_descriptions(self) -> str:
        """获取所有 Skill 的描述文本
        
        Returns:
            格式化的描述文本
        """
        if not self.skills:
            return "（暂无 Skill）"
        
        lines = ["可用 Skill:"]
        for skill in self.skills.values():
            lines.append(f"\n### {skill.name}")
            lines.append(f"描述: {skill.description}")
            lines.append(f"使用时机: {skill.when_to_use}")
            if skill.parameters:
                lines.append("参数:")
                for param, desc in skill.parameters.items():
                    lines.append(f"  - {param}: {desc}")
        
        return '\n'.join(lines)
    
    def reload(self) -> None:
        """重新加载所有 Skill"""
        self.skills.clear()
        self._scan_skills()

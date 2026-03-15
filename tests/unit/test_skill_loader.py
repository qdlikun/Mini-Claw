"""Skill Loader 单元测试"""

import pytest
from pathlib import Path

from mini_claw.skills.skill_loader import SkillLoader, Skill, SkillError, SkillNotFoundError


class TestSkillLoader:
    """SkillLoader 测试类"""
    
    @pytest.fixture
    def temp_skills_dir(self, tmp_path):
        """创建临时 skills 目录"""
        skills_dir = tmp_path / "skills"
        skills_dir.mkdir()
        
        # 创建有效的 Skill
        valid_skill = skills_dir / "csv_analyzer"
        valid_skill.mkdir()
        (valid_skill / "skill.md").write_text("""
## Name
csv_analyzer

## Description
Analyze CSV files

## When to use
When need to analyze CSV data

## Parameters
path: CSV file path
output: Output file path
""", encoding='utf-8')
        (valid_skill / "run.py").write_text("print('CSV analysis done')", encoding='utf-8')
        
        # 创建无效的 Skill（缺少 name）
        invalid_skill = skills_dir / "invalid"
        invalid_skill.mkdir()
        (invalid_skill / "skill.md").write_text("""
## Description
Skill without name
""", encoding='utf-8')
        
        return skills_dir
    
    @pytest.fixture
    def loader(self, temp_skills_dir):
        """创建 SkillLoader 实例"""
        return SkillLoader(skills_dir=temp_skills_dir)
    
    def test_scan_skills(self, loader):
        """测试扫描 skills"""
        assert len(loader.skills) == 1
        assert "csv_analyzer" in loader.skills
    
    def test_get_skill(self, loader):
        """测试获取 skill"""
        skill = loader.get_skill("csv_analyzer")
        
        assert skill is not None
        assert skill.name == "csv_analyzer"
        assert skill.description == "Analyze CSV files"
    
    def test_get_skill_not_found(self, loader):
        """测试获取不存在的 skill"""
        skill = loader.get_skill("nonexistent")
        assert skill is None
    
    def test_list_skills(self, loader):
        """测试列出所有 skills"""
        skills = loader.list_skills()
        
        assert len(skills) == 1
        assert skills[0].name == "csv_analyzer"
    
    def test_has_skill(self, loader):
        """测试检查 skill 是否存在"""
        assert loader.has_skill("csv_analyzer") is True
        assert loader.has_skill("nonexistent") is False
    
    def test_run_skill(self, loader):
        """测试运行 skill"""
        result = loader.run_skill("csv_analyzer", path="test.csv")
        
        assert "CSV analysis done" in result
    
    def test_run_skill_not_found(self, loader):
        """测试运行不存在的 skill"""
        with pytest.raises(SkillNotFoundError):
            loader.run_skill("nonexistent")
    
    def test_run_skill_no_run_py(self, loader, temp_skills_dir):
        """测试运行缺少 run.py 的 skill"""
        # 创建没有 run.py 的 skill
        skill_dir = temp_skills_dir / "no_run"
        skill_dir.mkdir()
        (skill_dir / "skill.md").write_text("""
## Name
no_run

## Description
没有 run.py
""")
        
        loader.reload()
        
        with pytest.raises(SkillError):
            loader.run_skill("no_run")
    
    def test_get_skill_descriptions(self, loader):
        """测试获取 skill 描述"""
        desc = loader.get_skill_descriptions()
        
        assert "csv_analyzer" in desc
        assert "Analyze CSV files" in desc
    
    def test_get_skill_descriptions_empty(self, tmp_path):
        """测试获取空 skill 描述"""
        loader = SkillLoader(skills_dir=tmp_path / "empty")
        desc = loader.get_skill_descriptions()
        
        assert "暂无 Skill" in desc
    
    def test_reload(self, loader, temp_skills_dir):
        """测试重新加载"""
        # 添加新 skill
        new_skill = temp_skills_dir / "new_skill"
        new_skill.mkdir()
        (new_skill / "skill.md").write_text("""
## Name
new_skill

## Description
New Skill
""", encoding='utf-8')
        (new_skill / "run.py").write_text("print('new')", encoding='utf-8')
        
        # 重新加载前
        assert len(loader.skills) == 1
        
        # 重新加载
        loader.reload()
        
        # 重新加载后
        assert len(loader.skills) == 2
        assert "new_skill" in loader.skills


class TestSkill:
    """Skill 测试类"""
    
    def test_create_skill(self, tmp_path):
        """测试创建 skill"""
        skill = Skill(
            name="test",
            description="测试",
            when_to_use="测试时使用",
            path=tmp_path,
            parameters={"arg1": "参数1"},
        )
        
        assert skill.name == "test"
        assert skill.description == "测试"
        assert skill.when_to_use == "测试时使用"
        assert skill.parameters == {"arg1": "参数1"}
    
    def test_skill_repr(self):
        """测试 skill 字符串表示"""
        skill = Skill(
            name="test",
            description="测试",
            when_to_use="",
            path=Path("."),
        )
        
        assert "test" in repr(skill)

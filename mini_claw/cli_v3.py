"""Mini-Claw V3 CLI - 集成 LLM Router + 统一执行器 + Session 上下文

核心改进：
1. 使用 LLM 判断任务类型
2. 不同任务类型走不同执行器
3. 不懂就问，不瞎猜
4. Session 机制：记住对话历史和上下文

修改记录：
- 2026-03-15 03:25:00 - 将 ReactExecutor 替换为 AgentLoop，统一使用 ProtocolParser
"""

import sys
import time
import argparse
from typing import Optional

from mini_claw.router.llm_router import LLMRouter, HybridRouter, RouterDecision
from mini_claw.executor.chat_executor import ChatExecutor
from mini_claw.executor.script_executor import ScriptExecutor
from mini_claw.executor.data_explore_executor import DataExploreExecutor
from mini_claw.agent.agent_loop import AgentLoop  # 2026-03-15 03:25:00 - 改用 AgentLoop
from mini_claw.executor.skill_executor import SkillExecutor
from mini_claw.skills.skill_generator import SkillGenerator
from mini_claw.session.chat_session import ChatSession
from mini_claw.config.settings import VERSION, WORKSPACE_DIR
from mini_claw.memory.working_memory import WorkingMemoryManager


class MiniClawV3:
    """Mini-Claw V3 主控制器
    
    架构：
    用户输入 → LLM Router → 执行器 → 输出结果
    
    Session 机制：
    - Messages 数组：传递对话历史给 LLM
    - Context：存储当前文件、列名、上次结果
    """
    
    def __init__(self):
        """初始化"""
        self.router = HybridRouter()
        self.chat_executor = ChatExecutor()
        self.script_executor = ScriptExecutor()
        self.data_explore_executor = DataExploreExecutor()
        self.agent_loop = AgentLoop(verbose=True)  # 2026-03-15 03:25:00 - 改用 AgentLoop
        self.skill_executor = SkillExecutor()
        self.skill_generator = SkillGenerator()
        self.working_memory = WorkingMemoryManager()
        
        # Session 上下文管理
        self.session = ChatSession()
        
        # 保存最后提取的文件路径
        self._last_file_path = None
        
        self._update_available_skills()
    
    def _update_available_skills(self):
        """更新可用技能列表"""
        skills = self.skill_executor.list_skills()
        
        # 构建 skill 详情字典
        skill_details = {}
        for name in skills.keys():
            skill = self.skill_executor.skill_loader.get_skill(name)
            if skill:
                skill_details[name] = {
                    'description': skill.description,
                    'when_to_use': skill.when_to_use,
                    'parameters': skill.parameters
                }
        
        # 传递给 router
        self.router.llm_router.set_skill_details(skill_details)
    
    def process(self, user_input: str) -> str:
        """处理用户输入
        
        Args:
            user_input: 用户输入
            
        Returns:
            处理结果
        """
        # 添加用户消息到 Session
        self.session.add_user_message(user_input)
        
        print(f"\n🔍 分析任务类型...")
        
        decision = self.router.route(user_input)
        
        print(f"   任务类型: {decision.task_type}")
        print(f"   置信度: {decision.confidence:.2f}")
        
        if decision.reasoning:
            print(f"   理由: {decision.reasoning}")
        
        if decision.needs_question():
            print(f"\n❓ {decision.question}")
            result = decision.question or "请提供更多信息"
            self.session.add_assistant_message(result)
            return result
        
        # 使用 Router 返回的 file_name
        file_path = None
        if decision.file_name:
            file_path = self._search_file(decision.file_name)
            if file_path:
                print(f"   文件: {file_path}")
        
        # 如果 Router 没有返回文件名，尝试从用户输入中提取
        if not file_path:
            file_path = self._extract_file_path(user_input)
        
        result = self._execute(decision.task_type, user_input, skill_name=decision.skill_name, skill_params=decision.skill_params, file_path=file_path)
        
        # 添加助手消息到 Session
        self.session.add_assistant_message(result)
        
        # 更新 Session Context
        # 只有当提取到新文件时才更新 current_file
        update_kwargs = {
            'last_result': result,
            'last_task_type': decision.task_type
        }
        if self._last_file_path is not None:
            update_kwargs['current_file'] = self._last_file_path
        
        self.session.update_context(**update_kwargs)
        
        return result
    
    def _search_file(self, file_name: str) -> Optional[str]:
        """在 workspace 目录下搜索文件
        
        Args:
            file_name: 文件名（不含路径）
            
        Returns:
            完整文件路径，如果找不到返回 None
        """
        import os
        
        workspace_dir = str(WORKSPACE_DIR)
        for root, dirs, files in os.walk(workspace_dir):
            for file in files:
                if file == file_name or file_name in file:
                    file_path = os.path.join(root, file)
                    self._last_file_path = file_path
                    return file_path
        
        return None
    
    def _execute(self, task_type: str, user_input: str, skill_name: str = None, skill_params: dict = None, file_path: str = None) -> str:
        """执行任务
        
        Args:
            task_type: 任务类型
            user_input: 用户输入
            skill_name: 匹配的 skill 名称（可选）
            
        Returns:
            执行结果
        """
        if task_type == "chat":
            return self._execute_chat(user_input)
        elif task_type == "simple":
            return self._execute_simple(user_input)
        elif task_type == "data_explore":
            return self._execute_data_explore(user_input)
        elif task_type == "script":
            return self._execute_script(user_input)
        elif task_type == "react":
            return self._execute_react(user_input)
        elif task_type == "skill":
            return self._execute_skill(user_input, skill_name=skill_name, skill_params=skill_params, file_path=file_path)
        elif task_type == "memory":
            return self._execute_memory(user_input)
        elif task_type == "skill_generation":
            return self._execute_skill_generation(user_input)
        else:
            return "无法识别的任务类型"
    
    def _execute_simple(self, user_input: str) -> str:
        """执行简单操作"""
        print("\n⚡ [Simple 模式]")
        
        from mini_claw.router.simple_executor import SimpleExecutor
        from mini_claw.tools.workspace_tools import WorkspaceTools
        from mini_claw.tools.file_tools import FileTools
        from mini_claw.tools.shell_executor import ShellExecutor
        
        workspace_tools = WorkspaceTools()
        file_tools = FileTools(workspace_tools)
        shell_executor = ShellExecutor()
        
        executor = SimpleExecutor(workspace_tools, file_tools, shell_executor)
        result = executor.run(user_input)
        
        if result.success:
            return result.result
        else:
            return f"执行失败: {result.error}"
    
    def _execute_chat(self, user_input: str) -> str:
        """执行纯对话"""
        print("\n💬 [Chat 模式]")
        result = self.chat_executor.execute(user_input)
        return result.output
    
    def _execute_data_explore(self, user_input: str) -> str:
        """执行数据探索"""
        print("\n📊 [Data Explore 模式]")
        
        file_path = self._extract_file_path(user_input)
        
        # 如果没有提取到，使用 Session 中的当前文件
        if not file_path and self.session.context.current_file:
            file_path = self.session.context.current_file
            print(f"   使用上下文文件: {file_path}")
        
        result = self.data_explore_executor.execute(user_input, file_path)
        
        if result.success:
            # 更新 Session Context
            if file_path:
                self.session.update_context(current_file=file_path)
            return result.output
        else:
            return f"数据探索失败: {result.error}"
    
    def _execute_script(self, user_input: str) -> str:
        """执行数据分析脚本"""
        print("\n🔧 [Script 模式]")
        
        # 尝试从用户输入提取文件路径
        file_path = self._extract_file_path(user_input)
        
        # 如果没有提取到，使用 Session 中的当前文件
        if not file_path and self.session.context.current_file:
            file_path = self.session.context.current_file
            print(f"   使用上下文文件: {file_path}")
        
        # 传递 Session Context 给 ScriptExecutor
        result = self.script_executor.execute(
            user_request=user_input,
            file_path=file_path,
            session_context=self.session.context
        )
        
        if result.success:
            # 更新 Session Context（包括列名、数据预览和代码）
            if file_path:
                # 从 ScriptExecutor 的 context 中获取列名和数据预览
                if hasattr(result, 'columns') and result.columns:
                    self.session.update_context(
                        current_file=file_path,
                        columns=result.columns
                    )
                else:
                    self.session.update_context(current_file=file_path)
            
            # 保存执行的代码到 Session Context
            if hasattr(result, 'code') and result.code:
                self.session.update_context(
                    last_code=result.code  # 新增：保存代码
                )
            
            return result.output
        else:
            return f"脚本执行失败: {result.error}"
    
    def _execute_react(self, user_input: str) -> str:
        """执行 ReAct 任务
        
        修改记录：
        - 2026-03-15 03:25:00 - 改用 AgentLoop，返回结构不同
        """
        print("\n🔄 [ReAct 模式]")
        result = self.agent_loop.run(user_input)  # 2026-03-15 03:25:00 - 使用 AgentLoop
        
        if result.success:
            return result.result  # 2026-03-15 03:25:00 - AgentLoop 返回 result
        else:
            return f"任务执行失败: {result.error}"
    
    def _execute_skill(self, user_input: str, skill_name: str = None, skill_params: dict = None, file_path: str = None) -> str:
        """执行技能"""
        print("\n⚡ [Skill 模式]")
        
        # 如果 Router 已经匹配了 skill，直接使用
        if skill_name:
            print(f"   匹配技能: {skill_name}")
        else:
            # 否则尝试从用户输入中提取
            skill_name = self._extract_skill_name(user_input)
        
        # 如果没有提取到技能名称，列出可用技能
        if not skill_name:
            available = self.skill_executor.list_skills()
            if available:
                result = "请指定要使用的技能。可用技能：\n"
                for name, desc in available.items():
                    result += f"  • {name}: {desc}\n"
                result += f"\n示例: 使用 {list(available.keys())[0]} 分析 xxx.csv"
                return result
            else:
                return "当前没有可用的技能"
        
        # 检查技能是否存在
        if not self.skill_executor.has_skill(skill_name):
            available = self.skill_executor.list_skills()
            return f"技能 '{skill_name}' 不存在。可用技能：{', '.join(available.keys())}"
        
        # 显示技能信息
        skill = self.skill_executor.skill_loader.get_skill(skill_name)
        if skill:
            print(f"   技能: {skill.name}")
            print(f"   描述: {skill.description}")
        
        # 使用 Router 传递的文件路径
        if not file_path:
            # 如果没有，尝试从用户输入中提取
            file_path = self._extract_file_path(user_input)
        
        # 如果还是没有，使用 Session 中的当前文件
        if not file_path and self.session.context.current_file:
            file_path = self.session.context.current_file
            print(f"   使用上下文文件: {file_path}")
        
        # 使用参数：优先使用 Router 传递的参数
        params = skill_params or {}
        
        # 如果 Router 没有传递参数，尝试从用户输入中提取
        if not params:
            params = self._extract_skill_params(user_input, skill)
        
        result = self.skill_executor.execute(skill_name, file_path=file_path, params=params)
        
        if result.success:
            return result.output
        else:
            return f"技能执行失败: {result.error}"
    
    def _extract_skill_params(self, user_input: str, skill) -> dict:
        """从用户输入中提取技能参数
        
        Args:
            user_input: 用户输入
            skill: Skill 对象
            
        Returns:
            参数字典
        """
        import re
        
        params = {}
        
        if not skill or not skill.parameters:
            return params
        
        # 遍历技能参数，尝试从用户输入中提取
        for param in skill.parameters:
            param_name = param.get('name', '')
            if not param_name or param_name in ['file_path', 'kwargs']:
                continue
            
            param_default = param.get('default', '')
            
            # 特殊处理 target_parties 参数
            if param_name == 'target_parties':
                # 尝试匹配 "A和B之间的交易" 格式
                # 支持多种格式：
                # - "苏州硕博和廖祖波之间的交易"
                # - "文件中苏州硕博和廖祖波之间的交易"
                # - "苏州硕博和廖祖波的交易"
                
                patterns = [
                    # "中A和B之间" - 处理 "文件中A和B之间" 的情况
                    r'中([^\s,，、]+?)\s*[和与跟]\s*([^\s,，、]+?)\s*之间',
                    # "A和B之间"
                    r'([^\s,，、]+?)\s*[和与跟]\s*([^\s,，、]+?)\s*之间',
                    # "中A和B" - 处理 "文件中A和B" 的情况
                    r'中([^\s,，、]+?)\s*[和与跟]\s*([^\s,，、]+)',
                    # "A和B"
                    r'([^\s,，、]+?)\s*[和与跟]\s*([^\s,，、]+)',
                ]
                
                for pattern in patterns:
                    match = re.search(pattern, user_input)
                    if match:
                        parties = [match.group(1), match.group(2)]
                        # 过滤掉一些常见的非人名词
                        if parties[0] not in ['文件', '数据', '交易'] and parties[1] not in ['交易', '数据']:
                            params[param_name] = parties
                            print(f"   参数 {param_name} = {parties}")
                            break
            
            # 尝试匹配 "参数名=值" 或 "参数名 值" 格式
            pattern1 = rf'{param_name}\s*=\s*([^\s,]+(?:,[^\s,]+)*)'
            pattern2 = rf'{param_name}\s+([^\s,]+(?:,[^\s,]+)*)'
            
            match = re.search(pattern1, user_input, re.IGNORECASE)
            if not match:
                match = re.search(pattern2, user_input, re.IGNORECASE)
            
            if match:
                value = match.group(1)
                if ',' in value:
                    value = value.split(',')
                params[param_name] = value
                print(f"   参数 {param_name} = {value}")
        
        return params
    
    def _execute_memory(self, user_input: str) -> str:
        """执行记忆保存"""
        print("\n💾 [Memory 模式]")
        
        # 提取名称 - 支持多种表达方式
        # "记下来 xxx" -> "xxx"
        # "把这个记下来 xxx" -> "xxx"
        # "记下来" (没有名称) -> 自动生成
        name = user_input
        for prefix in ["把这个记下来", "记下来", "保存方法"]:
            if name.startswith(prefix):
                name = name[len(prefix):].strip()
                break
        
        if not name:
            name = f"方法_{int(time.time())}"
        
        # 从 Session Context 获取上次结果和代码
        last_result = self.session.context.last_result
        last_code = self.session.context.last_code
        
        if not last_result:
            return "❌ 没有可保存的内容，请先执行一个任务"
        
        try:
            # 确保有当前工作记忆
            if not self.working_memory.current_memory:
                self.working_memory.create_memory(
                    task_id=f"task_{int(time.time())}",
                    name=name,
                    description="用户保存的方法"
                )
            
            # 添加记录到工作记忆
            from mini_claw.memory.working_memory import MemoryRecord, generate_memory_id
            
            record = MemoryRecord(
                id=generate_memory_id(),
                timestamp=time.time(),
                round_num=1,
                user_command=self.session.messages[-2]["content"] if len(self.session.messages) >= 2 else "",
                summary=name,
                category="algorithm",
                algorithm="用户保存的分析方法",
                code=last_code or "",  # 保存执行的代码
                result=last_result[:1000] if last_result else "",
                context={
                    "file_path": self.session.context.current_file,
                    "columns": self.session.context.columns
                }
            )
            
            self.working_memory.current_memory.add_record(record)
            
            # 保存
            self.working_memory.save_with_name(name, "用户保存的分析方法")
            
            return f"✅ 已保存到记忆: {name}\n   包含: {'代码 + ' if last_code else ''}结果"
            
        except Exception as e:
            return f"❌ 保存失败: {e}"
    
    def _execute_skill_generation(self, user_input: str) -> str:
        """执行技能生成"""
        print("\n🔨 [Skill Generation 模式]")
        
        # 提取技能名称和描述 - 支持多种表达方式
        # "生成skill xxx yyy" -> skill_name="xxx", description="yyy"
        # "生成skill xxx" -> skill_name="xxx", description=""
        name = user_input
        for prefix in ["生成skill", "生成 Skill", "创建skill", "创建 Skill"]:
            if name.startswith(prefix):
                name = name[len(prefix):].strip()
                break
        
        if not name:
            name = f"skill_{int(time.time())}"
        
        # 分割名称和描述
        parts = name.split(maxsplit=1)
        skill_name = parts[0] if parts else f"skill_{int(time.time())}"
        description = parts[1] if len(parts) > 1 else "自动生成的技能"
        
        try:
            # 获取当前工作记忆
            if not self.working_memory.current_memory:
                return "❌ 没有可用的记忆，请先使用'记下来'保存方法"
            
            # 整合记忆内容
            code_history = ""
            if self.working_memory.current_memory.records:
                code_parts = []
                for record in self.working_memory.current_memory.records:
                    code_parts.append(f"# {record.summary}\n# {record.algorithm}\n{record.code}")
                code_history = "\n\n".join(code_parts)
            
            # 使用 SkillGenerator 生成技能
            generated_skill = self.skill_generator.generate(
                skill_name=skill_name,
                description=description,
                code_history=code_history,
                memories=None
            )
            
            # 保存技能
            skill_dir = self.skill_generator.save(generated_skill)
            
            # 更新可用技能列表
            self._update_available_skills()
            
            return f"✅ 技能创建成功: {skill_name}\n   保存位置: {skill_dir}"
            
        except Exception as e:
            return f"❌ 技能创建失败: {e}"
    
    def _match_skill_by_intent(self, user_input: str) -> Optional[str]:
        """根据用户意图匹配技能"""
        user_lower = user_input.lower()
        
        if any(kw in user_lower for kw in ['查找', '列出', '文件', '目录', 'ls', 'dir', 'tree']):
            return 'file_operations'
        
        if any(kw in user_lower for kw in ['分析', '统计', 'csv', 'excel', '数据']):
            return 'data_analysis'
        
        if any(kw in user_lower for kw in ['执行代码', '运行', 'python', '代码']):
            return 'code_execution'
        
        return None
    
    def _extract_file_path(self, text: str) -> Optional[str]:
        """从文本中提取文件路径并搜索完整路径"""
        import re
        import os
        
        # 更精确的文件名匹配：以数字、字母、下划线开头，避免匹配到动词
        patterns = [
            r'([a-zA-Z0-9_][a-zA-Z0-9_\-\u4e00-\u9fa5]*\.(?:csv|json|txt|xlsx|xls))',
        ]
        
        filename = None
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                filename = match.group(1)
                break
        
        if not filename:
            return None
        
        # 在 workspace 目录下搜索文件
        workspace_dir = str(WORKSPACE_DIR)
        for root, dirs, files in os.walk(workspace_dir):
            for file in files:
                if file == filename or filename in file:
                    file_path = os.path.join(root, file)
                    self._last_file_path = file_path  # 保存最后提取的文件路径
                    return file_path
        
        # 如果找不到，返回文件名（让后续处理报错）
        self._last_file_path = filename
        return filename
    
    def _extract_skill_name(self, text: str) -> Optional[str]:
        """从文本中提取技能名称"""
        import re
        
        # 支持技能名称包含 - 和 _
        skill_name_pattern = r'[\w-]+'
        
        # 注意：顺序很重要，先匹配更具体的模式
        patterns = [
            rf'使用\s+技能\s+({skill_name_pattern})',   # 使用 技能 xxx
            rf'用\s+技能\s+({skill_name_pattern})',     # 用 技能 xxx
            rf'使用\s+({skill_name_pattern})\s+skill',  # 使用 xxx skill
            rf'使用\s+({skill_name_pattern})\s+技能',   # 使用 xxx 技能
            rf'用\s+({skill_name_pattern})\s+skill',    # 用 xxx skill
            rf'run\s+({skill_name_pattern})\s+skill',
            rf'使用\s+({skill_name_pattern})\s+分析',   # 使用 xxx 分析
            rf'使用\s+({skill_name_pattern})\s+统计',   # 使用 xxx 统计
            rf'用\s+({skill_name_pattern})\s+分析',     # 用 xxx 分析
            rf'技能\s+({skill_name_pattern})',          # 技能 xxx（宽松匹配）
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                skill_name = match.group(1)
                # 验证技能是否存在
                if self.skill_executor.has_skill(skill_name):
                    return skill_name
        
        # 模糊匹配：尝试从可用技能中查找
        available = self.skill_executor.list_skills()
        for skill_name in available.keys():
            if skill_name.lower() in text.lower():
                return skill_name
        
        return None
    
    def save_to_memory(self, name: str, content: str):
        """保存到工作记忆"""
        # 使用 _execute_memory 方法保存
        result = self._execute_memory(f"记下来 {name}")
        print(result)
    
    def create_skill_from_memory(self, skill_name: str, description: str):
        """从记忆创建技能"""
        # 检查是否有当前工作记忆
        if not self.working_memory.current_memory:
            print("❌ 没有可用的记忆，请先使用'记下来'保存方法")
            return False
        
        # 整合记忆内容
        code_history = ""
        if self.working_memory.current_memory.records:
            code_parts = []
            for record in self.working_memory.current_memory.records:
                code_parts.append(f"# {record.summary}\n# {record.algorithm}\n{record.code}")
            code_history = "\n\n".join(code_parts)
        
        print(f"\n🔨 生成技能: {skill_name}...")
        
        try:
            # 使用 SkillGenerator 生成技能
            generated_skill = self.skill_generator.generate(
                skill_name=skill_name,
                description=description,
                code_history=code_history,
                memories=None
            )
            
            # 保存技能
            skill_dir = self.skill_generator.save(generated_skill)
            
            print(f"✅ 技能创建成功: {skill_name}")
            print(f"   保存位置: {skill_dir}")
            
            self._update_available_skills()
            return True
            
        except Exception as e:
            print(f"❌ 技能创建失败: {e}")
            return False
    
    def _generate_skill_code(self, memories: dict, skill_name: str, description: str) -> str:
        """从记忆生成技能代码"""
        code_parts = [
            f'"""Skill: {skill_name}"""',
            f'"""Description: {description}"""',
            '',
            'import pandas as pd',
            'import numpy as np',
            '',
            'def run(file_path=None):',
            '    """执行技能"""',
        ]
        
        for name, memory in memories.items():
            if 'code' in memory:
                code_parts.append(f'    # From memory: {name}')
                code_parts.append(f'    # {memory.get("code", "")}')
        
        code_parts.extend([
            '    # TODO: 实现具体逻辑',
            '    pass',
            '',
            'if __name__ == "__main__":',
            '    run()',
        ])
        
        return '\n'.join(code_parts)


def cmd_task(args):
    """task 命令处理"""
    agent = MiniClawV3()
    
    task = args.task
    if not task:
        print("❌ 请提供任务描述")
        return 1
    
    try:
        result = agent.process(task)
        print(f"\n📝 结果:\n{result}")
        return 0
    except KeyboardInterrupt:
        print("\n\n⚠️ 任务已取消")
        return 130
    except Exception as e:
        print(f"\n❌ 执行失败: {e}")
        return 1


def cmd_chat(args):
    """chat 命令处理"""
    agent = MiniClawV3()
    
    # 获取可用技能
    skills = agent.skill_executor.list_skills()
    
    print("\n" + "=" * 60)
    print("🤖 Mini-Claw V3 - 智能 AI Agent")
    print("=" * 60)
    print("\n📝 常用命令：")
    print("  /help          - 显示帮助信息")
    print("  /skills        - 列出所有可用技能")
    print("  exit / quit    - 退出程序")
    print("\n💾 记忆命令：")
    print("  记下来 <名称>  - 保存当前方法到记忆")
    print("  生成skill <名称> <描述> - 从记忆创建技能")
    print("\n⚡ 技能使用：")
    print("  使用 <技能名> 分析 <文件>")
    print("  用 <技能名> skill")
    if skills:
        print(f"\n📦 已有技能：{', '.join(skills.keys())}")
    print("\n" + "=" * 60)
    print("💬 输入任务开始对话...")
    print("=" * 60)
    
    while True:
        try:
            user_input = input("\n👤 You: ").strip()
            
            if not user_input:
                continue
            
            # 退出命令
            if user_input.lower() in ['exit', 'quit', '退出']:
                print("\n👋 再见！")
                break
            
            # 帮助命令
            if user_input.lower() in ['/help', 'help', '帮助']:
                print("\n" + "=" * 60)
                print("📖 Mini-Claw V3 帮助")
                print("=" * 60)
                print("\n📝 常用命令：")
                print("  /help          - 显示帮助信息")
                print("  /skills        - 列出所有可用技能")
                print("  exit / quit    - 退出程序")
                print("\n💾 记忆命令：")
                print("  记下来 <名称>  - 保存当前方法到记忆")
                print("    示例: 记下来 统计用户方法")
                print("  生成skill <名称> <描述> - 从记忆创建技能")
                print("    示例: 生成skill user_counter 统计用户数量")
                print("\n⚡ 技能使用：")
                print("  使用 <技能名> 分析 <文件>")
                print("    示例: 使用 ut-top10 分析 xxx.csv")
                print("  用 <技能名> skill")
                print("    示例: 用 ut-top10 skill")
                print("\n💡 提示：")
                print("  - 直接输入任务描述，AI 会自动判断并执行")
                print("  - 支持中文和英文混合输入")
                print("=" * 60)
                continue
            
            # 列出技能命令
            if user_input.lower() in ['/skills', 'skills', '技能列表']:
                skills = agent.skill_executor.list_skills()
                if skills:
                    print("\n📦 可用技能：")
                    for name, desc in skills.items():
                        print(f"\n  • {name}: {desc}")
                        # 显示参数信息
                        skill = agent.skill_executor.skill_loader.get_skill(name)
                        if skill and skill.parameters:
                            print(f"    参数：")
                            for param in skill.parameters:
                                param_name = param.get('name', '')
                                param_default = param.get('default')
                                param_required = param.get('required', False)
                                if param_required:
                                    print(f"      - {param_name} (必需)")
                                elif param_default:
                                    print(f"      - {param_name} = {param_default}")
                                else:
                                    print(f"      - {param_name}")
                        print(f"    使用: 使用 {name} 分析 <文件>")
                else:
                    print("\n📦 当前没有可用技能")
                    print("   使用 '生成skill <名称> <描述>' 创建技能")
                continue
            
            if user_input.startswith('记下来 '):
                name = user_input[4:].strip()
                agent.save_to_memory(name, "用户保存的方法")
                continue
            
            if user_input.startswith('生成skill '):
                parts = user_input[9:].strip().split(maxsplit=1)
                if len(parts) >= 2:
                    skill_name, description = parts[0], parts[1]
                    agent.create_skill_from_memory(skill_name, description)
                else:
                    print("用法: 生成skill <技能名> <描述>")
                continue
            
            result = agent.process(user_input)
            print(f"\n🤖 Mini-Claw:\n{result}")
            
        except KeyboardInterrupt:
            print("\n\n👋 再见！")
            break
        except Exception as e:
            print(f"\n❌ 错误: {e}")
    
    return 0


def main():
    """主入口"""
    parser = argparse.ArgumentParser(
        description="Mini-Claw V3 - 智能 AI Agent",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument('--version', action='version', version=f'Mini-Claw {VERSION}')
    
    subparsers = parser.add_subparsers(dest='command', help='可用命令')
    
    task_parser = subparsers.add_parser('task', help='执行单个任务')
    task_parser.add_argument('task', nargs='?', help='任务描述')
    task_parser.set_defaults(func=cmd_task)
    
    chat_parser = subparsers.add_parser('chat', help='进入交互模式')
    chat_parser.set_defaults(func=cmd_chat)
    
    args = parser.parse_args()
    
    if args.command is None:
        return cmd_chat(args)
    
    return args.func(args)


if __name__ == '__main__':
    sys.exit(main())

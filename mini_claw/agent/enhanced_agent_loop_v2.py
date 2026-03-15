"""
增强版Agent Loop V2 - 修复代码执行问题

主要改进：
- 正确执行LLM生成的Python代码
- 返回实际执行结果，不是幻觉
- 添加颜色区分和进度提示
"""

import json
import os
import re
import time
import sys
from dataclasses import dataclass
from typing import Optional, Dict, Any, List

from mini_claw.config.settings import MAX_STEPS, DEEPSEEK_API_KEY
from mini_claw.llm.deepseek_client import DeepSeekClient
from mini_claw.memory.working_memory import (
    WorkingMemoryManager, WorkingMemory, MemoryRecord,
    generate_memory_id, generate_task_id
)
from mini_claw.tools.workspace_tools import WorkspaceTools
from mini_claw.tools.file_tools import FileTools
from mini_claw.tools.python_executor import PythonExecutor
from mini_claw.tools.shell_executor import ShellExecutor
from mini_claw.utils.vector_search_simple import FilePathVectorMatcher

import logging
logger = logging.getLogger(__name__)

# 颜色定义
class Colors:
    """终端颜色"""
    USER = '\033[94m'      # 蓝色 - 用户
    AGENT = '\033[92m'     # 绿色 - AI
    SYSTEM = '\033[93m'    # 黄色 - 系统
    ERROR = '\033[91m'     # 红色 - 错误
    THINKING = '\033[96m'  # 青色 - 思考中
    RESET = '\033[0m'      # 重置

    @classmethod
    def user(cls, text: str) -> str:
        return f"{cls.USER}👤 {text}{cls.RESET}"
    
    @classmethod
    def agent(cls, text: str) -> str:
        return f"{cls.AGENT}🤖 {text}{cls.RESET}"
    
    @classmethod
    def system(cls, text: str) -> str:
        return f"{cls.SYSTEM}⚙️  {text}{cls.RESET}"
    
    @classmethod
    def error(cls, text: str) -> str:
        return f"{cls.ERROR}❌ {text}{cls.RESET}"
    
    @classmethod
    def thinking(cls, text: str) -> str:
        return f"{cls.THINKING}💭 {text}{cls.RESET}"


class EnhancedAgentLoopV2:
    """
    增强版Agent Loop V2 - 真正能执行代码的版本
    
    工作流程：
    1. 用户输入
    2. 构建Prompt（包含工作记忆）
    3. 调用LLM生成代码
    4. 执行代码
    5. 返回实际结果
    """
    
    def __init__(self, workspace_path: str = "workspace", verbose: bool = False):
        self.verbose = verbose
        self.workspace_path = workspace_path
        
        # 对话状态
        self.round_count = 0
        self.recent_turns: List[Dict[str, str]] = []
        
        # 当前分析上下文（关键修复：记住当前文件路径）
        self.current_context: Dict[str, Any] = {
            'file_path': None,  # 当前分析的文件路径
            'data_info': {},    # 数据基本信息
            'last_analysis': '' # 上次分析内容
        }
        
        # 初始化组件
        self.llm = DeepSeekClient(api_key=DEEPSEEK_API_KEY)
        self.working_memory_manager = WorkingMemoryManager(workspace_path)
        self.working_memory: Optional[WorkingMemory] = None
        self.loaded_memory: Optional[WorkingMemory] = None
        
        # 初始化工具
        self.workspace_tools = WorkspaceTools()
        self.file_tools = FileTools(self.workspace_tools)
        self.python_executor = PythonExecutor(workspace_dir=workspace_path)
        self.shell_executor = ShellExecutor()
        
        # 初始化文件路径向量匹配器
        self.file_matcher = FilePathVectorMatcher()
        self._init_file_matcher()
        
        # 创建初始工作记忆
        self._create_working_memory()
        
        logger.info("EnhancedAgentLoopV2初始化完成")
    
    def _init_file_matcher(self):
        """初始化文件匹配器，扫描workspace目录"""
        import os
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        workspace_dir = os.path.join(base_dir, self.workspace_path)
        
        if os.path.exists(workspace_dir):
            try:
                self.file_matcher.scan_directory(workspace_dir)
            except Exception as e:
                logger.warning(f"文件匹配器初始化失败: {e}")
        else:
            logger.warning(f"Workspace目录不存在: {workspace_dir}")
    
    def _create_working_memory(self, name: str = "", description: str = "") -> None:
        """创建新的工作记忆"""
        task_id = generate_task_id()
        self.working_memory = self.working_memory_manager.create_memory(
            task_id=task_id,
            name=name,
            description=description
        )
        logger.info(f"创建工作记忆: {self.working_memory}")
    
    def run(self, user_input: str) -> str:
        """
        处理用户输入
        
        流程：
        1. 检查特殊命令
        2. 提取文件路径（如果用户输入中包含）
        3. 使用Router判断任务类型
        4. 根据类型执行
        """
        self.round_count += 1
        
        # 1. 检查特殊命令
        command_result = self._check_special_commands(user_input)
        if command_result:
            return command_result
        
        # 2. 处理文件路径（关键：先搜索验证，找不到直接报错）
        file_found = self._process_file_path(user_input)
        if not file_found and self._extract_file_path(user_input):
            # 用户明确提到了文件但没找到
            extracted = self._extract_file_path(user_input)
            return f"❌ 错误：找不到文件 '{extracted}'\n请检查文件路径是否正确，或文件是否存在于 workspace/data/ 目录下。"
        
        # 3. 使用Router判断任务类型
        from mini_claw.router.router import TaskRouter
        router = TaskRouter()
        route_result = router.route(user_input)
        
        # 4. 根据任务类型处理
        if route_result.task_type == 'chat':
            # 纯聊天问答：直接回答，不执行代码
            return self._handle_chat_query(user_input)
        elif route_result.task_type == 'simple':
            # 简单工具任务：执行工具操作
            return self._handle_simple_task(user_input)
        elif route_result.task_type == 'skill':
            # Skill任务：执行预定义的Skill
            return self._handle_skill_task(user_input)
        else:
            # 脚本或复杂任务：生成并执行代码
            return self._handle_script_task(user_input)
    
    def _process_file_path(self, user_input: str) -> bool:
        """
        处理文件路径：使用向量搜索匹配用户描述和文件名
        
        策略：
        1. 使用向量搜索匹配用户描述和workspace目录下的文件
        2. 如果相似度 > 0.8，直接使用该文件
        3. 如果有多个 > 0.8，列出前3个让用户选择
        4. 如果都 < 0.8，提示用户明确指定文件名
        
        Returns:
            bool: True表示找到文件，False表示未找到
        """
        import os
        
        # 如果已经有绝对路径且存在，直接返回成功
        if self.current_context['file_path'] and os.path.exists(self.current_context['file_path']):
            print(Colors.system(f"[文件路径] 使用已验证的绝对路径: {self.current_context['file_path']}"))
            return True
        
        # 检查文件匹配器是否可用
        if not self.file_matcher.file_paths:
            print(Colors.system("[文件路径] 文件索引为空，尝试重新扫描..."))
            self._init_file_matcher()
            
            if not self.file_matcher.file_paths:
                print(Colors.system("[文件路径] ✗ workspace目录为空或无法访问"))
                return False
        
        # 使用向量搜索查找文件
        print(Colors.system(f"[文件路径] 使用向量搜索匹配: '{user_input}'"))
        
        try:
            best_match, candidates = self.file_matcher.find_file(
                user_input, 
                threshold=0.8, 
                top_k=3
            )
            
            if best_match:
                # 找到高置信度匹配
                self.current_context['file_path'] = best_match
                best_score = candidates[0][1] if candidates else 0
                print(Colors.system(f"[文件路径] ✓ 找到匹配文件 (相似度: {best_score:.3f}): {best_match}"))
                return True
            elif candidates and candidates[0][1] >= 0.6:
                # 有候选但置信度不够高，列出让用户选择
                print(Colors.system("[文件路径] 找到多个可能匹配的文件，请选择："))
                for i, (path, score) in enumerate(candidates, 1):
                    filename = os.path.basename(path)
                    print(Colors.system(f"  {i}. {filename} (相似度: {score:.3f})"))
                
                # 暂时使用第一个作为默认，后续可以添加交互选择
                self.current_context['file_path'] = candidates[0][0]
                print(Colors.system(f"[文件路径] ⚠ 默认使用第一个: {candidates[0][0]}"))
                return True
            else:
                # 没有找到匹配
                if candidates:
                    print(Colors.system(f"[文件路径] ✗ 未找到高置信度匹配 (最高相似度: {candidates[0][1]:.3f} < 0.8)"))
                    print(Colors.system("  可能的文件："))
                    for i, (path, score) in enumerate(candidates[:3], 1):
                        filename = os.path.basename(path)
                        print(Colors.system(f"    {i}. {filename} (相似度: {score:.3f})"))
                else:
                    print(Colors.system("[文件路径] ✗ 未找到任何匹配文件"))
                return False
                
        except Exception as e:
            logger.error(f"文件路径匹配失败: {e}")
            print(Colors.system(f"[文件路径] ✗ 匹配过程出错: {e}"))
            return False
    
    def _handle_chat_query(self, user_input: str) -> str:
        """
        处理纯聊天问答
        直接调用LLM回答，不执行代码
        """
        # 构建聊天问答的Prompt
        prompt = f"""你是Mini-Claw智能助手，是用户的专属AI助手。请直接回答用户的问题。

用户问题：{user_input}

请直接回答，不要生成代码。介绍自己时，请说你是用户的智能助手Mini-Claw。"""
        
        # 显示思考提示
        import threading
        import itertools
        
        stop_animation = threading.Event()
        
        def animate():
            for c in itertools.cycle(['.', '..', '...', '....']):
                if stop_animation.is_set():
                    break
                print(f"\r{Colors.thinking(f'正在思考中{c}')}", end='', flush=True)
        
        anim_thread = threading.Thread(target=animate)
        anim_thread.start()
        
        try:
            llm_response = self.llm.generate(prompt=prompt)
            stop_animation.set()
            anim_thread.join()
            print(f"\r{Colors.thinking('思考完成 ✓')}")
            
            # 记录本轮
            self._record_turn(user_input, llm_response)
            
            return llm_response.strip()
            
        except Exception as e:
            stop_animation.set()
            anim_thread.join()
            logger.error(f"LLM调用失败: {e}")
            return f"❌ 请求失败: {e}"
    
    def _handle_simple_task(self, user_input: str) -> str:
        """
        处理简单工具任务
        执行实际的工具操作（如列出文件）
        """
        # 使用WorkspaceTools执行简单操作
        from mini_claw.tools.workspace_tools import WorkspaceTools
        
        workspace_tools = WorkspaceTools()
        
        # 判断用户意图并执行相应操作
        user_lower = user_input.lower()
        
        if 'csv' in user_lower or '文件' in user_lower:
            # 查找CSV文件
            try:
                import os
                data_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'workspace', 'data')
                if os.path.exists(data_dir):
                    files = [f for f in os.listdir(data_dir) if f.endswith('.csv')]
                    if files:
                        return f"📁 找到以下CSV文件：\n" + "\n".join([f"  - {f}" for f in files])
                    else:
                        return "📁 data目录中没有找到CSV文件"
                else:
                    return "❌ data目录不存在"
            except Exception as e:
                return f"❌ 查找文件失败: {e}"
        else:
            # 列出工作区目录
            try:
                tree = workspace_tools.get_workspace_tree()
                return f"📁 工作区目录结构：\n{tree}"
            except Exception as e:
                return f"❌ 获取目录失败: {e}"
    
    def _handle_skill_task(self, user_input: str) -> str:
        """
        处理Skill任务
        执行预定义的Skill
        """
        from mini_claw.skills import SkillManager
        
        skill_manager = SkillManager()
        
        # 尝试从用户输入中提取skill名称
        import re
        skill_match = re.search(r'使用(\w+)skill|执行(\w+)skill', user_input.lower())
        
        if skill_match:
            skill_name = skill_match.group(1) or skill_match.group(2)
            try:
                result = skill_manager.execute_skill(skill_name, user_input)
                return f"🔧 Skill '{skill_name}' 执行结果:\n{result}"
            except Exception as e:
                return f"❌ Skill执行失败: {e}"
        else:
            # 列出可用skills
            try:
                skills = skill_manager.list_skills()
                if skills:
                    return f"🔧 可用Skills:\n" + "\n".join([f"  - {s}" for s in skills])
                else:
                    return "🔧 暂无可用Skills。使用'生成skill'命令创建新Skill。"
            except Exception as e:
                return f"❌ 获取Skills列表失败: {e}"
    
    def _handle_script_task(self, user_input: str) -> str:
        """
        处理脚本/复杂任务
        生成并执行代码
        """
        # 步骤0: 文件路径已在run方法中验证，直接使用
        if self.current_context['file_path']:
            print(Colors.system(f"\n【文件路径】使用: {self.current_context['file_path']}"))
        
        # 步骤1: 构建Prompt
        print(Colors.system("\n【步骤1/4】构建Prompt..."))
        prompt = self._build_prompt(user_input)
        print(Colors.system(f"  ✓ Prompt长度: {len(prompt)} 字符"))
        
        # 步骤2: 调用LLM生成代码
        print(Colors.system("\n【步骤2/4】调用LLM生成代码..."))
        import threading
        import itertools
        
        stop_animation = threading.Event()
        
        def animate():
            for c in itertools.cycle(['.', '..', '...', '....']):
                if stop_animation.is_set():
                    break
                print(f"\r{Colors.thinking(f'  思考中{c}')}", end='', flush=True)
        
        anim_thread = threading.Thread(target=animate)
        anim_thread.start()
        
        try:
            llm_response = self.llm.generate(prompt=prompt)
            stop_animation.set()
            anim_thread.join()
            print(f"\r{Colors.system('  ✓ LLM响应完成')}")
            
            # 显示LLM生成的内容摘要
            response_preview = llm_response[:200] + "..." if len(llm_response) > 200 else llm_response
            print(Colors.system(f"\n  LLM生成的内容预览:"))
            print(Colors.system(f"  {response_preview}"))
        except Exception as e:
            stop_animation.set()
            anim_thread.join()
            logger.error(f"LLM调用失败: {e}")
            return f"❌ 请求失败: {e}"
        
        # 步骤3: 提取并执行代码（带自动修复）
        print(Colors.system("\n【步骤3/4】提取并执行代码..."))
        execution_result = self._extract_and_execute(llm_response)
        
        # 检查是否执行失败，如果失败则尝试自动修复
        if "执行失败" in execution_result or "执行错误" in execution_result or "Traceback" in execution_result:
            print(Colors.system("  ✗ 代码执行失败，正在尝试自动修复..."))
            execution_result = self._auto_fix_and_retry(user_input, llm_response, execution_result)
        else:
            print(Colors.system("  ✓ 代码执行成功"))
        
        # 步骤4: 记录结果
        print(Colors.system("\n【步骤4/4】记录到工作记忆..."))
        self._record_turn(user_input, execution_result)
        print(Colors.system("  ✓ 记录完成"))
        
        return execution_result
    
    def _auto_fix_and_retry(self, user_input: str, original_code: str, error_message: str) -> str:
        """
        自动修复代码错误并重试
        
        Args:
            user_input: 用户原始输入
            original_code: LLM生成的原始代码
            error_message: 错误信息
            
        Returns:
            修复后的执行结果
        """
        print(Colors.system("\n  【自动修复】分析错误原因..."))
        
        # 构建修复Prompt
        fix_prompt = f"""你是一位Python专家。之前生成的代码执行出错了，请修复它。

用户原始请求：
{user_input}

原始代码：
```python
{original_code}
```

错误信息：
{error_message}

请分析错误原因并生成修复后的代码。注意：
1. 如果是编码问题，添加 sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
2. 如果是文件路径问题，使用绝对路径
3. 如果是导入问题，确保所有导入都正确
4. 不要使用Unicode特殊字符（如✓、✗、❌、✅等），使用[X]和[OK]代替
5. 确保代码有实际的输出（使用print()输出分析结果）
6. 代码必须执行实际的文件分析，不能只是定义函数

只输出修复后的完整Python代码，不要其他解释。"""
        
        # 调用LLM生成修复后的代码
        try:
            print(Colors.system("  正在请求LLM修复代码..."))
            fixed_response = self.llm.generate(prompt=fix_prompt)
            print(Colors.system("  ✓ 收到修复后的代码"))
            
            # 执行修复后的代码
            print(Colors.system("  正在执行修复后的代码..."))
            fixed_result = self._extract_and_execute(fixed_response)
            
            # 检查修复是否成功（没有执行错误）
            has_error = "执行失败" in fixed_result or "执行错误" in fixed_result or "Traceback" in fixed_result
            # 检查是否有实际输出
            has_output = fixed_result and fixed_result.strip() and "代码执行完成，无输出" not in fixed_result
            
            if has_error:
                print(Colors.system("  ✗ 自动修复后仍有错误，返回原始错误"))
                return f"【原始错误】\n{error_message}\n\n【自动修复尝试失败】\n{fixed_result}"
            elif not has_output:
                print(Colors.system("  ⚠ 修复后代码执行成功但无输出，尝试补充输出..."))
                # 再次请求LLM补充输出
                output_prompt = f"""之前的代码执行成功但没有输出。请在代码末尾添加print()语句输出分析结果。

当前代码：
```python
{fixed_response}
```

用户请求：{user_input}

请在代码末尾添加适当的print()语句输出关键分析结果，然后输出完整的代码。"""
                try:
                    output_response = self.llm.generate(prompt=output_prompt)
                    final_result = self._extract_and_execute(output_response)
                    if final_result and final_result.strip() and "代码执行完成，无输出" not in final_result:
                        print(Colors.system("  ✓ 补充输出成功！"))
                        return f"【代码已自动修复并执行成功】\n{final_result}"
                    else:
                        return f"【代码执行成功但无输出】\n{fixed_result}"
                except Exception as e:
                    return f"【代码执行成功但无输出】\n{fixed_result}"
            else:
                print(Colors.system("  ✓ 自动修复成功！"))
                return f"【代码已自动修复并执行成功】\n{fixed_result}"
                
        except Exception as e:
            print(Colors.system(f"  ✗ 自动修复过程出错: {e}"))
            return f"【原始错误】\n{error_message}\n\n【自动修复失败】\n{e}"
    
    def _build_prompt(self, user_input: str) -> str:
        """构建Prompt"""
        parts = []
        
        # 系统指令
        parts.append(self._get_system_prompt())
        
        # 当前分析上下文（关键修复：保持上下文连贯）
        if self.current_context['file_path']:
            parts.append("=" * 60)
            parts.append(f"【当前分析文件】")
            parts.append(f"文件路径: {self.current_context['file_path']}")
            if self.current_context['data_info']:
                parts.append(f"数据信息: {self.current_context['data_info']}")
            parts.append("=" * 60)
            parts.append("")
        
        # 加载的历史记忆
        if self.loaded_memory:
            parts.append("=" * 60)
            parts.append(f"【参考历史任务：{self.loaded_memory.name}】")
            parts.append("已验证有效的方法：")
            for i, record in enumerate(self.loaded_memory.records[:3], 1):
                parts.append(f"{i}. {record.summary}")
                parts.append(f"   方法：{record.algorithm}")
            parts.append("=" * 60)
            parts.append("")
        
        # 当前工作记忆
        if self.working_memory and self.working_memory.records:
            parts.append("【当前任务已记录的方法】")
            for record in self.working_memory.records[-2:]:
                parts.append(f"- {record.summary}")
            parts.append("")
        
        # 用户输入
        parts.append(f"用户请求: {user_input}")
        parts.append("")
        
        # 根据是否有上下文，给出不同的代码要求
        if self.current_context['file_path']:
            # 将路径中的反斜杠替换为正斜杠，避免Prompt中的路径格式问题
            file_path_for_prompt = self.current_context['file_path'].replace('\\', '/')
            parts.append("【重要】继续使用当前文件进行分析：")
            parts.append(f"file_path = '{file_path_for_prompt}'")
            parts.append("【输出格式要求】")
            parts.append("1. 首先给出分析结论和关键发现（用文字说明）")
            parts.append("2. 然后提供Python代码用于执行分析")
            parts.append("3. 代码要求：")
            parts.append(f"   - 必须使用 file_path = '{file_path_for_prompt}' 这个变量读取文件")
            parts.append("   - 使用 smart_read_csv(file_path) 读取文件（已自动处理编码）")
            parts.append("   - 不要使用 pd.read_csv() 或指定 encoding 参数")
            parts.append("   - 禁止从用户输入中解析文件路径，必须使用上面指定的file_path")
            parts.append("   - 使用pandas处理数据")
            parts.append("   - 如果文件不存在，报错并停止，不要创建假数据")
            parts.append("   - 输出关键结果用print()")
            parts.append("4. 【重要】先查看实际列名再分析：")
            parts.append("   - 先用 df.columns 查看实际列名")
            parts.append("   - 根据实际列名编写分析代码")
            parts.append("   - 支付宝流水常见列名：'交易创建时间', '交易对方信息', '金额（元）', '收/支', '类型'")
        else:
            parts.append("【输出格式要求】")
            parts.append("1. 首先给出分析结论和关键发现（用文字说明）")
            parts.append("2. 然后提供Python代码用于执行分析")
            parts.append("3. 代码要求：")
            parts.append("   - 使用 smart_read_csv(file_path) 读取文件（已自动处理编码）")
            parts.append("   - 不要使用 pd.read_csv() 或指定 encoding 参数")
            parts.append("   - 使用pandas处理数据")
            parts.append("   - 如果文件不存在，报错并停止，不要创建假数据")
            parts.append("   - 输出关键结果用print()")
            parts.append("4. 【重要】先查看实际列名再分析：")
            parts.append("   - 先用 df.columns 查看实际列名")
            parts.append("   - 根据实际列名编写分析代码")
        
        return "\n".join(parts)
    
    def _extract_file_path(self, user_input: str) -> Optional[str]:
        """从用户输入中提取文件名（十拿九稳版）"""
        import re
        import os
        
        # 步骤1：找所有可能的文件后缀位置
        extensions = ['.csv', '.xlsx', '.json', '.txt', '.pdf']
        
        for ext in extensions:
            # 找后缀在输入中的位置
            pos = user_input.lower().find(ext)
            if pos == -1:
                continue
            
            # 从后缀位置往前找，直到遇到空格或中文标点
            start = pos
            while start > 0:
                char = user_input[start - 1]
                # 遇到这些字符就停止
                if char in ' \t\n，。！？；：""''（）【】/\\':
                    break
                start -= 1
            
            # 提取文件名
            file_name = user_input[start:pos + len(ext)]
            
            # 清理文件名：去掉前后的中文和标点
            file_name = file_name.strip(' \t\n，。！？；：""''（）【】')
            
            # 去掉常见的中文连接词（在开头）
            prefixes_to_remove = ['的', '下', '中', '里', '是']
            for prefix in prefixes_to_remove:
                if file_name.startswith(prefix):
                    file_name = file_name[len(prefix):]
                    break
            
            # 去掉常见的中文后缀（在结尾）
            suffixes_to_remove = ['的', '下', '中', '里', '是', '文件']
            for suffix in suffixes_to_remove:
                if file_name.endswith(suffix):
                    file_name = file_name[:-len(suffix)]
                    break
            
            # 再次清理前后
            file_name = file_name.strip(' \t\n，。！？；：""''（）【】的下里中是')
            
            if file_name and len(file_name) > len(ext):
                return file_name
        
        return None
    
    def _get_system_prompt(self) -> str:
        """获取系统指令"""
        return """你是Mini-Claw智能分析助手，专门帮助用户分析数据文件。

工作记忆系统说明：
- 当用户说"记下来"时，保存当前分析方法到工作记忆
- 工作记忆会在后续对话中作为参考

代码生成要求：
- 生成完整的Python代码
- 使用pandas进行数据分析
- 使用 smart_read_csv(file_path) 读取CSV文件（已自动处理编码）
- 不要使用 pd.read_csv() 或指定 encoding 参数
- 代码必须执行实际的文件分析，不能只是定义函数
- 必须使用print()输出分析结果（不能只是定义函数不执行）
- 代码必须可以直接执行并产生输出

当前任务信息：
- 对话轮数: {round_count}
- 工作记忆记录数: {record_count}
""".format(
            round_count=self.round_count,
            record_count=len(self.working_memory.records) if self.working_memory else 0
        )
    
    def _extract_and_execute(self, llm_response: str) -> str:
        """
        从LLM响应中提取代码并执行
        只返回执行结果，不返回代码本身
        """
        # 提取Python代码
        print(Colors.system("    正在提取代码块..."))
        code_pattern = r'```python\n(.*?)\n```'
        matches = re.findall(code_pattern, llm_response, re.DOTALL)
        
        if not matches:
            # 尝试找其他代码块
            code_pattern = r'```\n(.*?)\n```'
            matches = re.findall(code_pattern, llm_response, re.DOTALL)
        
        # 如果没有代码块，直接返回LLM的文本回复（适用于简单问答）
        if not matches:
            print(Colors.system("    未找到代码块，返回文本回答"))
            clean_response = re.sub(r'```.*?\n', '', llm_response)
            clean_response = clean_response.replace('```', '')
            return clean_response.strip()
        
        print(Colors.system(f"    找到 {len(matches)} 个代码块"))
        
        # 执行所有代码块，只收集结果
        all_outputs = []
        for i, code in enumerate(matches, 1):
            print(Colors.system(f"    正在执行代码块 {i}/{len(matches)}..."))
            try:
                # 添加编码处理逻辑到代码中
                enhanced_code = self._enhance_code_with_encoding(code)
                result = self.python_executor.execute(enhanced_code)
                
                # 只收集输出，不显示代码
                if result.success:
                    print(Colors.system(f"    ✓ 代码块 {i} 执行成功"))
                    if result.stdout:
                        all_outputs.append(result.stdout)
                    if result.stderr:
                        all_outputs.append(f"[警告]: {result.stderr}")
                else:
                    print(Colors.system(f"    ✗ 代码块 {i} 执行失败"))
                    error_msg = f"执行失败: {result.stderr}"
                    all_outputs.append(error_msg)
                    
            except Exception as e:
                print(Colors.system(f"    ✗ 代码块 {i} 执行出错: {e}"))
                all_outputs.append(f"执行错误: {e}")
        
        # 返回合并的执行结果
        return "\n".join(all_outputs) if all_outputs else "代码执行完成，无输出"
    
    def _enhance_code_with_encoding(self, code: str) -> str:
        """
        增强代码，添加编码处理逻辑
        关键：确保使用正确的文件路径，不创建假数据
        """
        # 获取文件路径
        file_path = self.current_context.get('file_path') or 'data.csv'
        # 使用项目根目录作为基础
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        
        # 确保路径使用正斜杠（避免Windows反斜杠问题）
        base_dir_escaped = base_dir.replace('\\', '/')
        file_path_escaped = file_path.replace('\\', '/')
        
        # 检查代码是否已经包含编码处理
        # 注意：即使包含 smart_read_csv，也要检查并修复路径格式
        has_smart_read = 'smart_read_csv' in code
        
        # 构建增强代码头部（始终添加，因为可能用到）
        header = f'''import pandas as pd
import os
import sys
import io

# 设置stdout编码为utf-8（解决Windows终端问题）
try:
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
except:
    pass

# 智能编码检测和读取
def smart_read_csv(file_path):
    """智能读取CSV，尝试多种编码"""
    # 尝试多个可能的路径
    base_dir = "{base_dir_escaped}"
    paths_to_try = [
        file_path,
        os.path.join(base_dir, file_path),
        os.path.abspath(file_path),
    ]
    
    actual_path = None
    for path in paths_to_try:
        if os.path.exists(path):
            actual_path = path
            break
    
    if not actual_path:
        print("[X] 文件不存在")
        print(f"   当前工作目录: {{os.getcwd()}}")
        print("   尝试的路径:")
        for p in paths_to_try:
            print(f"     - {{p}} (存在: {{os.path.exists(p)}})")
        raise FileNotFoundError(f"文件不存在: {{file_path}}")
    
    encodings = ['gbk', 'utf-8', 'gb18030', 'latin1']
    for enc in encodings:
        try:
            df = pd.read_csv(actual_path, encoding=enc)
            print(f"[OK] 成功使用 {{enc}} 编码读取文件")
            print(f"   文件路径: {{actual_path}}")
            print(f"   数据形状: {{df.shape}}")
            return df
        except UnicodeDecodeError:
            continue
        except Exception as e:
            print(f"[X] 使用 {{enc}} 编码失败: {{e}}")
            continue
    
    raise Exception(f"无法读取文件 {{actual_path}}，尝试了所有编码")

# 使用正确的文件路径（使用正斜杠避免转义问题）
file_path = "{file_path_escaped}"

'''
        
        # 如果代码中包含pd.read_csv，替换为smart_read_csv
        if 'pd.read_csv' in code:
            code = code.replace('pd.read_csv(', 'smart_read_csv(')
        
        # 如果代码中已经有 smart_read_csv，只添加文件路径变量，不重复添加函数定义
        if has_smart_read:
            # 只添加文件路径定义（放在代码开头）
            path_line = f'file_path = "{file_path_escaped}"\n'
            # 检查代码中是否已经有 file_path 定义
            if 'file_path =' not in code:
                code = path_line + code
            else:
                # 替换已有的 file_path 定义
                import re
                code = re.sub(r"file_path\s*=\s*['\"].*?['\"]", f'file_path = "{file_path_escaped}"', code)
            return code
        
        return header + code
    
    def _check_special_commands(self, user_input: str) -> Optional[str]:
        """检查特殊命令"""
        # 记忆相关命令
        if re.search(r"记下来|记住", user_input):
            return self._handle_save_memory(user_input)
        
        if re.search(r"生成.*skill", user_input, re.IGNORECASE):
            return self._handle_generate_skill(user_input)
        
        if re.search(r"查看.*记忆", user_input):
            return self._handle_show_memory()
        
        if re.search(r"查看.*历史", user_input):
            return self._handle_list_memories()
        
        if re.search(r"加载.*记忆", user_input):
            return self._handle_load_memory(user_input)
        
        if re.search(r"^new$|^新任务$|^开新任务$", user_input, re.IGNORECASE):
            return self._handle_new_task()
        
        return None
    
    def _handle_new_task(self) -> str:
        """处理new命令"""
        if not self.working_memory or not self.working_memory.has_records():
            self._create_working_memory()
            self.round_count = 0
            self.recent_turns = []
            return "✅ 新任务已开启"
        
        return """开启新任务，当前工作记忆如何处理？
1. 保留工作记忆（继续积累）
2. 命名并保存（可复用）
3. 自动归档（不命名）
4. 清空（丢弃）

请回复选项编号（1/2/3/4）"""
    
    def _handle_save_memory(self, user_input: str) -> str:
        """处理'记下来'命令"""
        if not self.working_memory:
            return "❌ 没有活动的工作记忆"
        
        # 从最近对话中提取
        recent_context = self._extract_context_from_turns()
        
        record = MemoryRecord(
            id=generate_memory_id(),
            timestamp=time.time(),
            round_num=self.round_count,
            user_command=user_input,
            summary=recent_context.get('summary', f'第{self.round_count}轮记录'),
            category="algorithm",
            algorithm=recent_context.get('algorithm', ''),
            code=recent_context.get('code', ''),
            result=recent_context.get('result', ''),
            context={},
            related_data_type="",
            tags=[]
        )
        
        self.working_memory.add_record(record)
        self.working_memory_manager._save_active_memory()
        
        return f"✅ 已记录：{record.summary}"
    
    def _handle_generate_skill(self, user_input: str) -> str:
        """处理生成Skill命令"""
        if not self.working_memory or not self.working_memory.has_records():
            return "❌ 没有记录可生成Skill"
        
        # 简化实现：返回提示
        return f"✅ 基于{len(self.working_memory.records)}条记录生成Skill\n（完整实现需要调用LLM生成代码）"
    
    def _handle_show_memory(self) -> str:
        """处理查看记忆命令"""
        if not self.working_memory or not self.working_memory.has_records():
            return "📝 当前工作记忆为空"
        
        lines = [f"【工作记忆: {self.working_memory.name or '未命名'}】"]
        lines.append(f"记录数: {len(self.working_memory.records)}")
        lines.append("已记录的方法：")
        for i, record in enumerate(self.working_memory.records, 1):
            lines.append(f"{i}. {record.summary}")
        
        return "\n".join(lines)
    
    def _handle_list_memories(self) -> str:
        """处理查看历史任务命令"""
        memories = self.working_memory_manager.list_memories()
        
        if not memories:
            return "📝 没有保存的历史任务"
        
        lines = ["【历史任务列表】"]
        for i, memory in enumerate(memories[:10], 1):
            lines.append(f"{i}. {memory['name']}")
        
        return "\n".join(lines)
    
    def _handle_load_memory(self, user_input: str) -> str:
        """处理加载记忆命令"""
        match = re.search(r'["\']([^"\']+)["\']', user_input)
        if match:
            name = match.group(1)
        else:
            parts = user_input.split()
            name = parts[-1] if len(parts) > 1 else ""
        
        if not name:
            return "❌ 请指定要加载的记忆名称"
        
        memory = self.working_memory_manager.load_memory(name)
        if memory:
            self.loaded_memory = memory
            return f"✅ 已加载工作记忆: {memory.name}\n包含 {len(memory.records)} 条记录"
        else:
            return f"❌ 未找到工作记忆: {name}"
    
    def _extract_context_from_turns(self) -> Dict:
        """从最近对话中提取上下文"""
        context = {
            'summary': '',
            'algorithm': '',
            'code': '',
            'result': ''
        }
        
        if self.recent_turns:
            last_turn = self.recent_turns[-1]
            # 尝试提取代码
            code_match = re.search(r'```python\n(.*?)\n```', last_turn['agent'], re.DOTALL)
            if code_match:
                context['code'] = code_match.group(1)[:200]  # 只取前200字符
        
        return context
    
    def _record_turn(self, user_input: str, agent_response: str) -> None:
        """记录本轮对话"""
        self.recent_turns.append({
            'user': user_input,
            'agent': agent_response,
            'timestamp': time.time()
        })
        
        # 只保留最近3轮
        if len(self.recent_turns) > 3:
            self.recent_turns.pop(0)

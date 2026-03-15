"""
Mini-Claw 增强版命令行接口 - 集成工作记忆系统

新增功能：
- 工作记忆管理（"记下来", "生成skill"）
- 命名和保存工作记忆
- 加载历史记忆（跨任务复用）
- 渐进式Skill生成
"""

import argparse
import sys
from pathlib import Path

from mini_claw.config.settings import ensure_directories


class EnhancedCLI:
    """增强版命令行接口

    新增命令：
    - claw chat --enhanced  : 进入增强交互模式（支持工作记忆）
    """

    VERSION = "0.2.0"

    def __init__(self):
        ensure_directories()
        self.parser = self._create_parser()

    def _create_parser(self) -> argparse.ArgumentParser:
        """创建参数解析器"""
        parser = argparse.ArgumentParser(
            prog="claw",
            description="Mini-Claw - 单机 CLI AI Agent（增强版）",
            formatter_class=argparse.RawDescriptionHelpFormatter,
            epilog="""
示例:
  claw task "分析 data.csv 文件并生成报告"
  claw chat                    # 标准交互模式
  claw chat --enhanced         # 增强交互模式（支持工作记忆）
  claw chat --verbose

增强模式命令:
  记下来 [描述]               - 保存当前分析到工作记忆
  生成skill                   - 基于工作记忆生成Skill
  查看记忆                    - 列出当前工作记忆
  查看历史任务                - 列出所有命名的工作记忆
  加载记忆 <名称>             - 加载指定的历史工作记忆
  new                         - 开启新任务
            """,
        )

        parser.add_argument(
            "--version",
            action="version",
            version=f"%(prog)s {self.VERSION}",
        )

        subparsers = parser.add_subparsers(dest="command", help="可用命令")

        # task 命令（保持原有实现）
        task_parser = subparsers.add_parser(
            "task",
            help="执行单次任务",
            description="让 Agent 执行一个具体的任务",
        )
        task_parser.add_argument(
            "goal",
            type=str,
            help="任务描述",
        )
        task_parser.add_argument(
            "--max-steps",
            type=int,
            default=50,
            help="最大执行步数 (默认: 50)",
        )
        task_parser.add_argument(
            "--verbose",
            action="store_true",
            help="显示详细输出（包括思考过程）",
        )

        # chat 命令（增强版）
        chat_parser = subparsers.add_parser(
            "chat",
            help="进入交互模式",
            description="与 Agent 进行交互式对话",
        )
        chat_parser.add_argument(
            "--verbose",
            action="store_true",
            help="显示详细输出（包括思考过程）",
        )
        chat_parser.add_argument(
            "--enhanced",
            action="store_true",
            help="使用增强模式（支持工作记忆系统）",
        )

        return parser

    def run(self, args: list[str] | None = None) -> int:
        """运行 CLI

        Args:
            args: 命令行参数，默认为 sys.argv[1:]

        Returns:
            退出码 (0 表示成功)
        """
        parsed_args = self.parser.parse_args(args)

        if not parsed_args.command:
            self.parser.print_help()
            return 0

        try:
            if parsed_args.command == "task":
                return self._run_task(parsed_args)
            elif parsed_args.command == "chat":
                if parsed_args.enhanced:
                    return self._run_enhanced_chat(parsed_args)
                else:
                    return self._run_standard_chat(parsed_args)
            else:
                self.parser.print_help()
                return 0
        except KeyboardInterrupt:
            print("\n\n操作已取消")
            return 130
        except Exception as e:
            print(f"\n错误: {e}", file=sys.stderr)
            import traceback
            traceback.print_exc()
            return 1

    def _run_task(self, args: argparse.Namespace) -> int:
        """运行任务模式（使用原有Router实现）"""
        import time
        from mini_claw.router import TaskRouter, SimpleExecutor, ScriptExecutor, SkillExecutor
        from mini_claw.agent.agent_loop import AgentLoop
        from mini_claw.skills import SkillManager
        from mini_claw.tools.workspace_tools import WorkspaceTools
        from mini_claw.tools.file_tools import FileTools
        from mini_claw.tools.shell_executor import ShellExecutor
        from mini_claw.tools.python_executor import PythonExecutor
        from mini_claw.llm.deepseek_client import DeepSeekClient
        from mini_claw.config.settings import WORKSPACE_DIR

        if args.verbose:
            print(f"🚀 启动任务: {args.goal}")
            print(f"📊 最大步数: {args.max_steps}")
            print("-" * 50)

        try:
            start_time = time.time()
            
            # 1. 初始化 Router
            router = TaskRouter()
            
            # 2. 判断任务类型
            route_result = router.route(args.goal)
            
            # 3. 根据类型执行
            if route_result.task_type == 'simple':
                print("⚡ 简单任务，直接执行...")
                
                workspace_tools = WorkspaceTools()
                file_tools = FileTools(workspace_tools)
                shell_executor = ShellExecutor()
                
                executor = SimpleExecutor(workspace_tools, file_tools, shell_executor)
                result = executor.run(args.goal)
                
            elif route_result.task_type == 'script':
                print("📝 脚本任务，生成并执行代码...")
                
                llm = DeepSeekClient()
                python_executor = PythonExecutor(workspace_dir=WORKSPACE_DIR)
                
                executor = ScriptExecutor(llm, python_executor)
                result = executor.run(args.goal)
                
            elif route_result.task_type == 'skill':
                print("🔧 Skill 任务，执行技能...")
                
                skill_manager = SkillManager()
                executor = SkillExecutor(skill_manager)
                result = executor.run(args.goal)
                
            else:
                print("🤖 复杂任务，使用 Agent...")
                
                agent = AgentLoop(max_steps=args.max_steps, verbose=args.verbose)
                result = agent.run(args.goal)
            
            elapsed = time.time() - start_time
            
            # 4. 输出结果
            if args.verbose:
                print("\n" + "=" * 50)
            
            if result.success:
                print(f"\n✅ 任务完成 ({elapsed:.2f}秒)")
                print(f"📝 结果:\n{result.result}")
                if args.verbose:
                    print(f"📊 执行步数: {result.total_steps}")
            else:
                print(f"\n❌ 任务失败")
                print(f"📝 错误: {result.error}")
                return 1

        except Exception as e:
            print(f"\n❌ 执行错误: {e}")
            import traceback
            traceback.print_exc()
            return 1

        return 0

    def _run_standard_chat(self, args: argparse.Namespace) -> int:
        """运行标准交互模式（使用Router路由）"""
        print("🤖 Mini-Claw 交互模式")
        print("输入 'exit' 或 'quit' 退出")
        if args.verbose:
            print("📢 详细模式已开启")
        print("-" * 50)

        while True:
            try:
                user_input = input("\n👤 You: ").strip()

                if not user_input:
                    continue

                if user_input.lower() in ("exit", "quit", "q"):
                    print("\n👋 再见!")
                    break

                # 使用Router判断任务类型并执行
                from mini_claw.router.router import TaskRouter
                from mini_claw.agent.agent_loop import AgentLoop
                
                router = TaskRouter()
                route_result = router.route(user_input)
                
                if route_result.task_type == 'simple':
                    # 简单任务直接回答
                    print(f"\n🤖 Agent: 我是Mini-Claw，一个AI助手。")
                    print(f"   你可以让我分析数据文件、生成报告等。")
                else:
                    # 复杂任务使用AgentLoop
                    agent = AgentLoop(verbose=args.verbose)
                    result = agent.run(user_input)

                    if result.success:
                        print(f"\n✅ 任务完成: {result.result}")
                    else:
                        print(f"\n❌ 任务失败: {result.error}")

            except EOFError:
                break
            except KeyboardInterrupt:
                print("\n\n操作已取消")
                return 130
            except Exception as e:
                print(f"\n❌ 错误: {e}")

        return 0

    def _run_enhanced_chat(self, args: argparse.Namespace) -> int:
        """
        运行增强交互模式（支持工作记忆系统）
        
        使用V2版本，支持颜色区分和进度提示
        """
        from mini_claw.agent.enhanced_agent_loop_v2 import EnhancedAgentLoopV2, Colors

        print("🤖 Mini-Claw 增强交互模式")
        print("=" * 60)
        print("✨ 工作记忆系统已启用")
        print("\n可用命令:")
        print("  记下来 [描述]          - 保存当前分析到工作记忆")
        print("  生成skill              - 基于工作记忆生成Skill")
        print("  查看记忆               - 列出当前工作记忆")
        print("  查看历史任务           - 列出所有命名的工作记忆")
        print("  加载记忆 <名称>        - 加载指定的历史工作记忆")
        print("  new                    - 开启新任务")
        print("  exit / quit            - 退出")
        print("=" * 60)

        if args.verbose:
            print("📢 详细模式已开启")

        # 初始化增强版Agent（V2）
        agent = EnhancedAgentLoopV2(verbose=args.verbose)
        print(f"\n{Colors.system('当前任务ID:')} {agent.working_memory.task_id}")
        print("-" * 60)

        while True:
            try:
                # 使用颜色区分用户输入
                user_input = input(f"\n{Colors.user('You')}: ").strip()

                if not user_input:
                    continue

                if user_input.lower() in ("exit", "quit", "q"):
                    print(f"\n{Colors.agent('再见!')}")
                    # 询问是否保存当前工作记忆
                    if agent.working_memory and agent.working_memory.has_records():
                        print(f"\n{Colors.system('提示: 当前工作记忆中有记录，可以使用 new 命令命名保存')}")
                    break

                # 使用增强版Agent处理输入
                response = agent.run(user_input)
                
                # 输出响应（使用颜色区分AI回复）
                print(f"\n{Colors.agent('Agent')}: {response}")

            except EOFError:
                break
            except KeyboardInterrupt:
                print(f"\n\n{Colors.error('操作已取消')}")
                return 130
            except Exception as e:
                print(f"\n{Colors.error(f'错误: {e}')}")
                import traceback
                traceback.print_exc()

        return 0

    def show_version(self) -> None:
        """显示版本信息"""
        print(f"Mini-Claw v{self.VERSION}")

    def show_help(self) -> None:
        """显示帮助信息"""
        self.parser.print_help()


def main():
    """程序入口"""
    cli = EnhancedCLI()
    sys.exit(cli.run())


if __name__ == "__main__":
    main()

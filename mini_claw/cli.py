"""Mini-Claw 命令行接口"""

import argparse
import sys
from pathlib import Path

from mini_claw.config.settings import ensure_directories


class CLI:
    """命令行接口

    支持命令：
    - claw task "描述"  : 执行单次任务
    - claw chat        : 进入交互模式
    - claw --version   : 显示版本
    - claw --help      : 显示帮助
    """

    VERSION = "0.1.0"

    def __init__(self):
        ensure_directories()
        self.parser = self._create_parser()

    def _create_parser(self) -> argparse.ArgumentParser:
        """创建参数解析器"""
        parser = argparse.ArgumentParser(
            prog="claw",
            description="Mini-Claw - 单机 CLI AI Agent",
            formatter_class=argparse.RawDescriptionHelpFormatter,
            epilog="""
示例:
  claw task "分析 data.csv 文件并生成报告"
  claw task "列出工作区文件" --verbose
  claw chat
  claw chat --verbose
            """,
        )

        parser.add_argument(
            "--version",
            action="version",
            version=f"%(prog)s {self.VERSION}",
        )

        subparsers = parser.add_subparsers(dest="command", help="可用命令")

        # task 命令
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

        # chat 命令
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
                return self._run_chat(parsed_args)
            else:
                self.parser.print_help()
                return 0
        except KeyboardInterrupt:
            print("\n\n操作已取消")
            return 130
        except Exception as e:
            print(f"\n错误: {e}", file=sys.stderr)
            return 1

    def _run_task(self, args: argparse.Namespace) -> int:
        """运行任务模式（使用 Router 分流）

        Args:
            args: 解析后的参数

        Returns:
            退出码
        """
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
            
            # 1. 初始化 Router（先使用正则模式，模型加载后可切换到 LLM 模式）
            router = TaskRouter()
            
            # 2. 判断任务类型
            route_result = router.route(args.goal)
            
            # 3. 根据类型执行
            if route_result.task_type == 'simple':
                # 简单任务：直接执行工具
                print("⚡ 简单任务，直接执行...")
                
                workspace_tools = WorkspaceTools()
                file_tools = FileTools(workspace_tools)
                shell_executor = ShellExecutor()
                
                executor = SimpleExecutor(workspace_tools, file_tools, shell_executor)
                result = executor.run(args.goal)
                
            elif route_result.task_type == 'script':
                # 脚本任务：LLM 生成代码 + 执行
                print("📝 脚本任务，生成并执行代码...")
                
                llm = DeepSeekClient()
                python_executor = PythonExecutor(workspace_dir=WORKSPACE_DIR)
                
                executor = ScriptExecutor(llm, python_executor)
                result = executor.run(args.goal)
                
            elif route_result.task_type == 'skill':
                # Skill 任务：调用预定义技能
                print("🔧 Skill 任务，执行技能...")
                
                skill_manager = SkillManager()
                executor = SkillExecutor(skill_manager)
                result = executor.run(args.goal)
                
            else:
                # 复杂任务：交给 Agent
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

    def _run_chat(self, args: argparse.Namespace) -> int:
        """运行交互模式

        Args:
            args: 解析后的参数

        Returns:
            退出码
        """
        print("🤖 Mini-Claw 交互模式")
        print("输入 'exit' 或 'quit' 退出")
        print("输入 'smart' 切换到智能模式（自动选择）")
        print("输入 'code' 切换到代码生成模式")
        print("输入 'react' 切换到 ReAct 模式")
        if args.verbose:
            print("📢 详细模式已开启")
        print("-" * 50)

        # 默认使用智能模式
        mode = "smart"
        print("当前模式: 智能模式（自动选择最佳方式）")

        while True:
            try:
                user_input = input("\n👤 You: ").strip()

                if not user_input:
                    continue

                if user_input.lower() in ("exit", "quit", "q"):
                    print("\n👋 再见!")
                    break

                # 切换模式
                if user_input.lower() == "smart":
                    mode = "smart"
                    print("🔄 切换到智能模式")
                    continue

                if user_input.lower() == "code":
                    mode = "code"
                    print("🔄 切换到代码生成模式")
                    continue

                if user_input.lower() == "react":
                    mode = "react"
                    print("🔄 切换到 ReAct 模式")
                    continue

                # 根据模式执行
                if mode == "smart":
                    from mini_claw.agent.smart_agent import SmartAgent
                    agent = SmartAgent(verbose=args.verbose)
                    result = agent.run(user_input)

                    if result.success:
                        print(f"\n✅ 任务完成: {result.result}")
                    else:
                        print(f"\n❌ 任务失败: {result.error}")

                elif mode == "code":
                    from mini_claw.agent.code_agent import CodeAgent
                    agent = CodeAgent()
                    result = agent.run(user_input)

                    if result.success:
                        print(f"\n✅ 任务完成:\n{result.result}")
                    else:
                        print(f"\n❌ 任务失败: {result.error}")
                else:
                    from mini_claw.agent.agent_loop import AgentLoop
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

    def show_version(self) -> None:
        """显示版本信息"""
        print(f"Mini-Claw v{self.VERSION}")

    def show_help(self) -> None:
        """显示帮助信息"""
        self.parser.print_help()


def main():
    """程序入口"""
    cli = CLI()
    sys.exit(cli.run())


if __name__ == "__main__":
    main()

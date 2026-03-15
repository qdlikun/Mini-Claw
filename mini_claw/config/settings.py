"""Mini-Claw 全局配置"""

import os
import platform
from pathlib import Path

# 项目根目录
PROJECT_ROOT = Path(__file__).parent.parent.parent

# 加载 .env 文件
ENV_FILE = PROJECT_ROOT / ".env"
if ENV_FILE.exists():
    with open(ENV_FILE, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip())

# 版本
VERSION = "0.1.0"

# Workspace 目录
WORKSPACE_DIR = PROJECT_ROOT / "workspace"
DATA_DIR = WORKSPACE_DIR / "data"
OUTPUT_DIR = WORKSPACE_DIR / "output"
TEMP_CODE_DIR = WORKSPACE_DIR / "temp_code"
SKILLS_DIR = WORKSPACE_DIR / "skills"

# 任务和日志目录
TASKS_DIR = PROJECT_ROOT / "tasks"
LOGS_DIR = PROJECT_ROOT / "logs"

# LLM 配置
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_MODEL = "deepseek-chat"
DEEPSEEK_BASE_URL = "https://api.deepseek.com"
DEEPSEEK_TIMEOUT = 120

# Agent 限制
MAX_STEPS = 50
SHORT_TERM_MEMORY_LIMIT = 10
PYTHON_EXEC_TIMEOUT = 30
SHELL_EXEC_TIMEOUT = 30
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB

# 检测操作系统
IS_WINDOWS = platform.system() == "Windows"
IS_MACOS = platform.system() == "Darwin"
IS_LINUX = platform.system() == "Linux"

# 允许的 Shell 命令（根据操作系统）
if IS_WINDOWS:
    # Windows 环境
    ALLOWED_SHELL_COMMANDS = ["python", "pip", "ls", "cat", "grep", "dir", "findstr"]
else:
    # Linux/macOS 环境
    ALLOWED_SHELL_COMMANDS = ["python", "pip", "ls", "cat", "grep", "find", "pwd", "echo"]

# 禁止的 Shell 命令
FORBIDDEN_SHELL_COMMANDS = ["rm", "shutdown", "dd", "mkfs", "sudo", "chmod", "chown", "del", "format"]


def ensure_directories():
    """确保所有必要的目录存在"""
    directories = [
        WORKSPACE_DIR,
        DATA_DIR,
        OUTPUT_DIR,
        TEMP_CODE_DIR,
        TASKS_DIR,
        LOGS_DIR,
    ]
    for directory in directories:
        directory.mkdir(parents=True, exist_ok=True)

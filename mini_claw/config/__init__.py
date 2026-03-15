"""配置模块"""

from mini_claw.config.settings import (
    PROJECT_ROOT,
    WORKSPACE_DIR,
    DATA_DIR,
    OUTPUT_DIR,
    TEMP_CODE_DIR,
    TASKS_DIR,
    LOGS_DIR,
    DEEPSEEK_API_KEY,
    DEEPSEEK_MODEL,
    MAX_STEPS,
    SHORT_TERM_MEMORY_LIMIT,
    ALLOWED_SHELL_COMMANDS,
    ensure_directories,
)

__all__ = [
    "PROJECT_ROOT",
    "WORKSPACE_DIR",
    "DATA_DIR",
    "OUTPUT_DIR",
    "TEMP_CODE_DIR",
    "TASKS_DIR",
    "LOGS_DIR",
    "DEEPSEEK_API_KEY",
    "DEEPSEEK_MODEL",
    "MAX_STEPS",
    "SHORT_TERM_MEMORY_LIMIT",
    "ALLOWED_SHELL_COMMANDS",
    "ensure_directories",
]

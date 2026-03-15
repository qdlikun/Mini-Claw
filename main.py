#!/usr/bin/env python3
"""Mini-Claw 程序入口"""

import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from mini_claw.cli import main

if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Mini-Claw 程序入口"""

import sys
from pathlib import Path

project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from mini_claw.cli_v3 import main

if __name__ == "__main__":
    main()

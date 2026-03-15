#!/usr/bin/env python
"""测试 skill 解析"""

import re

task = "使用文件操作skill读取data/701888564_账户明细d2_20251013151824_part1.csv"

# 方法：按 skill 分割，取后半部分
task_lower = task.lower()
if 'skill' in task_lower:
    parts = task_lower.split('skill', 1)
    clean_task = parts[1] if len(parts) > 1 else task
    print(f"分割后: '{clean_task}'")

# 匹配路径 - 需要跳过"读取"这样的动词
# 匹配 data/xxx.csv 格式
path_match = re.search(r'data/[\w\-]+\.\w+', clean_task)
if path_match:
    print(f"匹配到的路径: {path_match.group(0)}")
else:
    # 尝试匹配任何路径格式
    path_match = re.search(r'[\w\-]+/[\w\-]+\.\w+', clean_task)
    if path_match:
        print(f"匹配到的路径(2): {path_match.group(0)}")
    else:
        print("未匹配到路径")

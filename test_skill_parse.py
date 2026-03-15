#!/usr/bin/env python
"""测试 skill 解析"""

import re

task = "使用文件操作skill读取data/701888564_账户明细d2_20251013151824_part1.csv"

# 方法1: 匹配 "使用 xxx skill" 或 "使用 xxxx skill"（支持2-4个字符）
clean_task = re.sub(r'使用\s+[\w\u4e00-\u9fa5]{2,4}\s+skill', '', task)
print(f"方法1 - 移除 skill 部分后: '{clean_task}'")

# 方法2: 直接分割
task_lower = task.lower()
if 'skill' in task_lower:
    parts = task_lower.split('skill', 1)
    clean_task2 = parts[1] if len(parts) > 1 else task
    print(f"方法2 - 移除 skill 部分后: '{clean_task2}'")

# 匹配路径
path_match = re.search(r'(?:[\w\-]+/)*[\w\-]+\.\w+', clean_task)
if path_match:
    print(f"匹配到的路径: {path_match.group(0)}")
else:
    print("未匹配到路径")

"""Skill: 创建Skill

智能创建数据分析技能：
1. 自动分析数据文件格式和内容
2. 根据分析目标生成针对性代码
3. 支持 HTML 格式报告输出

修改记录：
- 2026-03-15 03:37:00 - 创建
- 2026-03-15 03:45:00 - 改进：支持数据格式分析、HTML报告
"""

import os
import json
import pandas as pd
from datetime import datetime
from typing import Dict, Any, Optional, List

SKILLS_DIR = "workspace/skills"


def smart_read_csv(file_path: str) -> Optional[pd.DataFrame]:
    """智能读取CSV文件"""
    if not os.path.exists(file_path):
        print(f"[ERROR] 文件不存在: {file_path}")
        return None
    
    encodings = ['gbk', 'utf-8', 'gb18030', 'latin1']
    for enc in encodings:
        try:
            df = pd.read_csv(file_path, encoding=enc, nrows=100)
            df_full = pd.read_csv(file_path, encoding=enc)
            print(f"[OK] 使用 {enc} 编码读取文件")
            print(f"     数据形状: {df_full.shape}")
            return df_full
        except:
            continue
    
    print(f"[ERROR] 无法读取文件: {file_path}")
    return None


def analyze_data_structure(df: pd.DataFrame) -> Dict[str, Any]:
    """分析数据结构"""
    analysis = {
        "columns": list(df.columns),
        "shape": df.shape,
        "dtypes": {col: str(df[col].dtype) for col in df.columns},
        "sample_values": {},
        "null_counts": df.isnull().sum().to_dict(),
        "unique_counts": {col: df[col].nunique() for col in df.columns}
    }
    
    for col in df.columns[:10]:
        sample = df[col].dropna().head(3).tolist()
        analysis["sample_values"][col] = sample
    
    return analysis


def identify_column_types(df: pd.DataFrame) -> Dict[str, List[str]]:
    """识别列类型"""
    column_types = {
        "time_columns": [],
        "amount_columns": [],
        "user_columns": [],
        "counterparty_columns": [],
        "type_columns": [],
        "other_columns": []
    }
    
    time_keywords = ['时间', '日期', 'time', 'date', '创建', '修改']
    amount_keywords = ['金额', 'amount', 'money', '元', '价格']
    user_keywords = ['用户', '付款', '账户', 'user', '账户']
    counterparty_keywords = ['对方', '对手', '收款', 'counterparty']
    type_keywords = ['类型', 'type', '状态', 'status', '收/支']
    
    for col in df.columns:
        col_lower = col.lower()
        if any(kw in col_lower for kw in time_keywords):
            column_types["time_columns"].append(col)
        elif any(kw in col_lower for kw in amount_keywords):
            column_types["amount_columns"].append(col)
        elif any(kw in col_lower for kw in user_keywords):
            column_types["user_columns"].append(col)
        elif any(kw in col_lower for kw in counterparty_keywords):
            column_types["counterparty_columns"].append(col)
        elif any(kw in col_lower for kw in type_keywords):
            column_types["type_columns"].append(col)
        else:
            column_types["other_columns"].append(col)
    
    return column_types


def generate_skill_code(
    skill_name: str,
    description: str,
    column_types: Dict[str, List[str]],
    analysis_goal: str,
    output_format: str = "html"
) -> str:
    """生成 skill 代码"""
    
    date_str = datetime.now().strftime("%Y-%m-%d")
    
    time_col = column_types["time_columns"][0] if column_types["time_columns"] else "交易时间"
    amount_col = column_types["amount_columns"][0] if column_types["amount_columns"] else "金额（元）"
    user_col = column_types["user_columns"][0] if column_types["user_columns"] else "用户信息"
    counterparty_col = column_types["counterparty_columns"][0] if column_types["counterparty_columns"] else "交易对方信息"
    
    code = f'''"""Skill: {skill_name}

{description}

自动生成时间: {date_str}
分析目标: {analysis_goal}
"""

import pandas as pd
import numpy as np
import os
from datetime import datetime
from typing import Optional, Dict, Any, List

def smart_read_csv(file_path: str) -> Optional[pd.DataFrame]:
    """智能读取CSV文件"""
    if not os.path.exists(file_path):
        print(f"[ERROR] 文件不存在: {{file_path}}")
        return None
    
    encodings = ['gbk', 'utf-8', 'gb18030', 'latin1']
    for enc in encodings:
        try:
            df = pd.read_csv(file_path, encoding=enc)
            print(f"[OK] 使用 {{enc}} 编码读取文件")
            print(f"     数据形状: {{df.shape}}")
            return df
        except:
            continue
    return None


def analyze_{skill_name.replace("-", "_").lower()}(df: pd.DataFrame, params: Dict[str, Any] = None) -> Dict[str, Any]:
    """执行分析
    
    分析目标: {analysis_goal}
    """
    results = {{
        "total_records": len(df),
        "analysis_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "data": {{}}
    }}
    
    # 时间列
    time_col = "{time_col}"
    # 金额列
    amount_col = "{amount_col}"
    # 用户列
    user_col = "{user_col}"
    # 对方列
    counterparty_col = "{counterparty_col}"
    
    # 转换时间列
    if time_col in df.columns:
        df['分析时间'] = pd.to_datetime(df[time_col], errors='coerce')
    
    # 转换金额列
    if amount_col in df.columns:
        df['分析金额'] = pd.to_numeric(df[amount_col], errors='coerce')
    
    # TODO: 根据分析目标添加具体分析逻辑
    # {analysis_goal}
    
    # 示例：按用户统计
    if user_col in df.columns:
        user_stats = df.groupby(df[user_col].astype(str).str.extract(r'\\((.+?)\\)')[0]).agg({{
            '分析金额': ['count', 'sum', 'mean']
        }}).round(2)
        user_stats.columns = ['交易次数', '交易总额', '平均金额']
        results['data']['user_stats'] = user_stats.to_dict()
    
    return results


def generate_html_report(results: Dict[str, Any], skill_name: str) -> str:
    """生成 HTML 报告"""
    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <title>{{skill_name}} - 分析报告</title>
    <style>
        body {{ font-family: 'Microsoft YaHei', sans-serif; margin: 20px; background: #f5f5f5; }}
        .container {{ max-width: 1200px; margin: 0 auto; background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
        h1 {{ color: #333; border-bottom: 2px solid #4CAF50; padding-bottom: 10px; }}
        h2 {{ color: #555; margin-top: 30px; }}
        .summary {{ background: #e8f5e9; padding: 15px; border-radius: 5px; margin: 20px 0; }}
        .summary span {{ margin-right: 20px; }}
        table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
        th, td {{ border: 1px solid #ddd; padding: 12px; text-align: left; }}
        th {{ background: #4CAF50; color: white; }}
        tr:nth-child(even) {{ background: #f9f9f9; }}
        tr:hover {{ background: #f1f1f1; }}
        .footer {{ margin-top: 30px; padding-top: 20px; border-top: 1px solid #ddd; color: #666; font-size: 12px; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>📊 {{skill_name}} 分析报告</h1>
        <div class="summary">
            <span>📈 总记录数: {{results['total_records']:,}}</span>
            <span>🕐 分析时间: {{results['analysis_time']}}</span>
        </div>
        
        <h2>📋 分析结果</h2>
        <p>分析目标: {analysis_goal}</p>
        
        <div class="footer">
            <p>报告生成时间: {{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}}</p>
            <p>Mini-Claw 自动生成</p>
        </div>
    </div>
</body>
</html>"""
    return html


def run(file_path: str = None, **kwargs):
    """执行技能"""
    if not file_path:
        print("[ERROR] 请提供文件路径")
        return
    
    df = smart_read_csv(file_path)
    if df is None:
        return
    
    print(f"\\n[INFO] 列名: {{df.columns.tolist()}}")
    
    # 执行分析
    results = analyze_{skill_name.replace("-", "_").lower()}(df, kwargs)
    
    # 输出格式
    output_format = kwargs.get('output_format', 'html')
    
    if output_format == 'html':
        html = generate_html_report(results, "{skill_name}")
        output_file = f"workspace/{skill_name}_report.html"
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(html)
        print(f"\\n[OK] HTML 报告已生成: {{output_file}}")
    else:
        print(f"\\n[结果] {{results}}")
    
    return results


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description='{skill_name}')
    parser.add_argument('--file', dest='file_path', help='数据文件路径')
    parser.add_argument('--output_format', default='html', help='输出格式')
    args = parser.parse_args()
    
    if args.file_path:
        run(file_path=args.file_path, output_format=args.output_format)
    else:
        print("[ERROR] 请通过 --file 参数指定文件路径")
'''
    
    return code


def create_skill(
    skill_name: str,
    file_path: str = None,
    analysis_goal: str = None,
    output_format: str = "html"
):
    """创建新的 skill
    
    Args:
        skill_name: 技能名称
        file_path: 数据文件路径（用于分析格式）
        analysis_goal: 分析目标
        output_format: 输出格式
    """
    # 分析数据结构
    column_types = {
        "time_columns": [],
        "amount_columns": [],
        "user_columns": [],
        "counterparty_columns": [],
        "type_columns": [],
        "other_columns": []
    }
    
    if file_path and os.path.exists(file_path):
        print(f"[INFO] 分析数据文件: {file_path}")
        df = smart_read_csv(file_path)
        if df is not None:
            column_types = identify_column_types(df)
            print(f"[INFO] 识别的列类型:")
            for col_type, cols in column_types.items():
                if cols:
                    print(f"       {col_type}: {cols}")
    
    # 创建 skill 目录
    skill_dir = os.path.join(SKILLS_DIR, skill_name)
    if os.path.exists(skill_dir):
        print(f"[WARNING] Skill '{skill_name}' 已存在，将覆盖")
    
    os.makedirs(skill_dir, exist_ok=True)
    
    # 生成描述
    description = analysis_goal or f"{skill_name} 分析"
    
    # 创建 skill.json
    skill_json = {
        "name": skill_name,
        "description": description,
        "when_to_use": f"当用户需要{description}时使用",
        "parameters": [
            {"name": "file_path", "type": "string", "description": "数据文件路径"},
            {"name": "output_format", "type": "string", "description": "输出格式（text/html）", "default": "html"}
        ]
    }
    
    with open(os.path.join(skill_dir, "skill.json"), "w", encoding="utf-8") as f:
        json.dump(skill_json, f, ensure_ascii=False, indent=2)
    
    # 生成 run.py
    code = generate_skill_code(
        skill_name=skill_name,
        description=description,
        column_types=column_types,
        analysis_goal=analysis_goal or "数据分析",
        output_format=output_format
    )
    
    with open(os.path.join(skill_dir, "run.py"), "w", encoding="utf-8") as f:
        f.write(code)
    
    print(f"\n[OK] Skill '{skill_name}' 创建成功!")
    print(f"     目录: {skill_dir}")
    print(f"     文件: skill.json, run.py")
    print(f"\n[提示] 请根据分析目标修改 run.py 中的 TODO 部分")


def run(file_path=None, **kwargs):
    """执行创建 skill 技能"""
    skill_name = kwargs.get('skill_name')
    data_file = kwargs.get('file_path') or file_path
    analysis_goal = kwargs.get('analysis_goal')
    output_format = kwargs.get('output_format', 'html')
    
    if not skill_name:
        print("[ERROR] 请提供 skill_name 参数")
        print("[INFO] 示例: skill_name='快进快出分析'")
        return
    
    create_skill(
        skill_name=skill_name,
        file_path=data_file,
        analysis_goal=analysis_goal,
        output_format=output_format
    )


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description='智能创建 Skill')
    parser.add_argument('--skill_name', required=True, help='技能名称')
    parser.add_argument('--file_path', help='数据文件路径（用于分析格式）')
    parser.add_argument('--analysis_goal', help='分析目标')
    parser.add_argument('--output_format', default='html', help='输出格式')
    args = parser.parse_args()
    
    run(
        skill_name=args.skill_name,
        file_path=args.file_path,
        analysis_goal=args.analysis_goal,
        output_format=args.output_format
    )

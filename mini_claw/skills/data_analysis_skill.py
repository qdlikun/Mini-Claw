"""数据分析 Skill - 快速分析 CSV/Excel 文件

使用场景:
- 读取 CSV/Excel 文件
- 数据汇总统计
- 生成报表
"""

import pandas as pd
from pathlib import Path


def analyze_csv(file_path: str, encoding: str = 'utf-8') -> dict:
    """分析 CSV 文件
    
    Args:
        file_path: CSV 文件路径（相对 workspace）
        encoding: 文件编码，默认 utf-8，中文文件常用 gbk
        
    Returns:
        分析结果字典
    """
    try:
        # 尝试读取文件
        df = pd.read_csv(file_path, encoding=encoding)
    except UnicodeDecodeError:
        # 编码错误，尝试 gbk
        df = pd.read_csv(file_path, encoding='gbk')
    except Exception as e:
        return {"error": f"读取文件失败: {e}"}
    
    # 基础信息
    result = {
        "文件路径": file_path,
        "数据形状": f"{df.shape[0]} 行 x {df.shape[1]} 列",
        "列名": df.columns.tolist(),
        "前5行": df.head().to_string(),
    }
    
    # 数值列统计
    numeric_cols = df.select_dtypes(include=['number']).columns.tolist()
    if numeric_cols:
        result["数值列统计"] = df[numeric_cols].describe().to_string()
    
    return result


def groupby_analysis(file_path: str, group_col: str, value_col: str, 
                     agg_func: str = 'sum', top_n: int = 10, encoding: str = 'utf-8') -> dict:
    """按列分组汇总分析
    
    Args:
        file_path: CSV 文件路径
        group_col: 分组列名
        value_col: 汇总列名
        agg_func: 汇总函数 (sum, mean, count, max, min)
        top_n: 显示前 N 条
        encoding: 文件编码
        
    Returns:
        分析结果
    """
    try:
        df = pd.read_csv(file_path, encoding=encoding)
    except UnicodeDecodeError:
        df = pd.read_csv(file_path, encoding='gbk')
    
    # 执行分组汇总
    agg_result = df.groupby(group_col)[value_col].agg(agg_func).reset_index()
    agg_result.columns = [group_col, f'{agg_func}_{value_col}']
    agg_result = agg_result.sort_values(f'{agg_func}_{value_col}', ascending=False).head(top_n)
    
    return {
        "分组列": group_col,
        "汇总列": value_col,
        "汇总函数": agg_func,
        f"前{top_n}名结果": agg_result.to_string(index=False),
        "总计": agg_result[f'{agg_func}_{value_col}'].sum()
    }


if __name__ == "__main__":
    # 测试
    result = analyze_csv("data/701888564_账户明细d2_20251013151824_part1.csv", encoding='gbk')
    print(result)

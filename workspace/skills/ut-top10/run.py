"""Skill: ut-top10

流出top10汇总
分析银行账户明细中的流出交易，按用户分组统计每个用户流出金额最高的前10个交易对方
"""

import pandas as pd
import numpy as np
import os

def smart_read_csv(file_path):
    """智能读取CSV文件，处理编码问题"""
    try:
        # 尝试常见编码
        encodings = ['utf-8', 'gbk', 'gb2312', 'latin1']
        for encoding in encodings:
            try:
                df = pd.read_csv(file_path, encoding=encoding)
                print(f"[INFO] 成功读取文件，使用编码: {encoding}")
                return df
            except UnicodeDecodeError:
                continue
        # 如果常见编码都失败，使用错误处理
        df = pd.read_csv(file_path, encoding='utf-8', errors='replace')
        print("[INFO] 使用错误处理模式读取文件")
        return df
    except FileNotFoundError:
        print(f"[ERROR] 文件不存在: {file_path}")
        raise
    except Exception as e:
        print(f"[ERROR] 读取文件时出错: {e}")
        raise

def run(file_path=None, **kwargs):
    """执行技能：流出top10汇总分析
    
    Args:
        file_path: 数据文件路径
        **kwargs: 其他参数
        
    Returns:
        None (结果通过 print 输出)
    """
    # 检查文件
    if file_path is None:
        print("[ERROR] 请提供文件路径参数")
        return
    
    if not os.path.exists(file_path):
        print(f"[ERROR] 文件不存在: {file_path}")
        return
    
    try:
        # 读取数据
        df = smart_read_csv(file_path)
        
        # 查看数据结构
        print(f"[INFO] 数据形状: {df.shape}")
        print(f"[INFO] 列名: {list(df.columns)}")
        
        # 数据清洗
        # 去除列名和字符串数据中的空白字符
        df.columns = df.columns.str.strip()
        for col in df.select_dtypes(include=['object']).columns:
            df[col] = df[col].astype(str).str.strip()
        
        # 检查必要列是否存在
        required_columns = ['收/支', '金额（元）', '用户信息', '交易对方信息', '交易号']
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            print(f"[ERROR] 缺少必要列: {missing_columns}")
            print(f"[INFO] 可用列: {list(df.columns)}")
            return
        
        # 转换金额列为数值类型
        df['金额（元）'] = pd.to_numeric(df['金额（元）'], errors='coerce')
        
        # 筛选流出交易（支出）
        outflow_df = df[df['收/支'] == '支出'].copy()
        
        if outflow_df.empty:
            print("[INFO] 数据中没有流出交易记录")
            return
        
        # 按用户信息分组，对每个用户找出top10交易对方
        results = []
        
        # 获取所有唯一的用户信息
        unique_users = outflow_df['用户信息'].unique()
        
        print(f"\n[INFO] 开始分析，共发现 {len(unique_users)} 个用户")
        
        for user in unique_users:
            user_data = outflow_df[outflow_df['用户信息'] == user]
            
            # 按交易对方信息分组汇总
            grouped = user_data.groupby('交易对方信息').agg({
                '金额（元）': 'sum',
                '交易号': 'count'
            }).rename(columns={'交易号': '笔数'})
            
            # 按金额降序排序，取前10
            top10 = grouped.sort_values('金额（元）', ascending=False).head(10)
            
            # 重置索引以便输出
            top10_reset = top10.reset_index()
            
            # 添加到结果列表
            results.append({
                '用户信息': user,
                'top10交易对方': top10_reset
            })
        
        # 输出结果
        print("\n" + "=" * 80)
        print("流出TOP10汇总分析结果")
        print("=" * 80)
        
        for result in results:
            print(f"\n用户信息: {result['用户信息']}")
            print("-" * 60)
            
            if result['top10交易对方'].empty:
                print("该用户无流出交易记录")
            else:
                # 格式化输出表格
                df_output = result['top10交易对方'].copy()
                df_output['金额（元）'] = df_output['金额（元）'].round(2)
                
                # 输出表头
                print(f"{'序号':<5} {'交易对方信息':<30} {'金额（元）':>15} {'笔数':>10}")
                print("-" * 60)
                
                # 输出每一行数据
                for idx, row in df_output.iterrows():
                    counter_name = str(row['交易对方信息'])[:30]
                    print(f"{idx+1:<5} {counter_name:<30} {row['金额（元）']:>15.2f} {row['笔数']:>10}")
            
            print("-" * 60)
        
        # 输出统计摘要
        print("\n" + "=" * 80)
        print("统计摘要")
        print("=" * 80)
        print(f"总用户数: {len(unique_users)}")
        print(f"有流出交易的用户数: {len([r for r in results if not r['top10交易对方'].empty])}")
        print(f"总流出交易笔数: {len(outflow_df)}")
        print(f"总流出金额: {outflow_df['金额（元）'].sum():.2f} 元")
        
        # 计算平均每笔流出金额
        if len(outflow_df) > 0:
            avg_amount = outflow_df['金额（元）'].mean()
            print(f"平均每笔流出金额: {avg_amount:.2f} 元")
        
        print("=" * 80)
        print("[INFO] 分析完成")
        
    except Exception as e:
        print(f"[ERROR] 分析过程中出错: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description='ut-top10')
    parser.add_argument('--file', dest='file_path', help='数据文件路径')
    args = parser.parse_args()
    
    if args.file_path:
        run(file_path=args.file_path)
    else:
        print("[ERROR] 请通过 --file 参数指定文件路径")
        print("[INFO] 示例: python run.py --file your_file.csv")
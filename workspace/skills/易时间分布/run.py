"""Skill: 交易时间分布

分析两个交易方之间的交易时间分布特征，包括按小时、日期、星期的交易频次统计，
以及交易金额的汇总分析。

注意：此 skill 分析的是两个交易方之间的双向交易（A转给B 和 B转给A）
"""

import pandas as pd
import numpy as np
import os
import argparse

def smart_read_csv(file_path):
    """智能读取CSV文件，自动尝试多种编码"""
    if not os.path.exists(file_path):
        print(f"[ERROR] 文件不存在: {file_path}")
        raise FileNotFoundError(f"文件不存在: {file_path}")
    
    encodings = ['gbk', 'utf-8', 'gb18030', 'latin1']
    for enc in encodings:
        try:
            df = pd.read_csv(file_path, encoding=enc)
            print(f"[OK] 使用 {enc} 编码读取文件")
            print(f"     数据形状: {df.shape}")
            return df
        except UnicodeDecodeError:
            continue
        except Exception as e:
            continue
    
    raise Exception(f"无法读取文件 {file_path}")

def find_columns_by_keywords(df, keywords):
    """根据关键词查找列"""
    matched_columns = []
    for col in df.columns:
        col_str = str(col)
        if any(keyword in col_str for keyword in keywords):
            matched_columns.append(col)
    return matched_columns

def analyze_transactions(file_path, target_parties=None):
    """分析两个交易方之间的交易时间分布
    
    Args:
        file_path: 数据文件路径
        target_parties: 目标交易方列表 [A, B]，分析A和B之间的双向交易
        
    Returns:
        分析结果
    """
    if target_parties is None or len(target_parties) < 2:
        print("[ERROR] 请提供两个交易方，例如: target_parties=['苏州硕博', '廖祖波']")
        return None
    
    party_a, party_b = target_parties[0], target_parties[1]
    print(f"\n[INFO] 分析 {party_a} 和 {party_b} 之间的交易")
    
    try:
        df = smart_read_csv(file_path)
        
        print(f"\n[INFO] 列名: {df.columns.tolist()}")
        
        user_keywords = ['用户信息', '用户', '付款人', '账户']
        counterparty_keywords = ['交易对方', '对方', '对手', '收款人']
        time_keywords = ['交易时间', '时间', '日期']
        amount_keywords = ['金额']
        
        user_columns = find_columns_by_keywords(df, user_keywords)
        counterparty_columns = find_columns_by_keywords(df, counterparty_keywords)
        time_columns = find_columns_by_keywords(df, time_keywords)
        amount_columns = find_columns_by_keywords(df, amount_keywords)
        
        if not user_columns:
            user_columns = find_columns_by_keywords(df, ['信息'])
        
        if not counterparty_columns:
            counterparty_columns = find_columns_by_keywords(df, ['对方'])
        
        print(f"[INFO] 用户列: {user_columns}")
        print(f"[INFO] 对方列: {counterparty_columns}")
        print(f"[INFO] 时间列: {time_columns}")
        print(f"[INFO] 金额列: {amount_columns}")
        
        user_col = user_columns[0] if user_columns else None
        counterparty_col = counterparty_columns[0] if counterparty_columns else None
        time_col = time_columns[0] if time_columns else None
        amount_col = amount_columns[0] if amount_columns else None
        
        if not user_col or not counterparty_col:
            print("[ERROR] 无法识别用户列或对方列")
            return None
        
        import re
        
        party_a_escaped = re.escape(party_a)
        party_b_escaped = re.escape(party_b)
        
        mask_a_to_b = (
            df[user_col].astype(str).str.contains(party_a_escaped, na=False, regex=True) &
            df[counterparty_col].astype(str).str.contains(party_b_escaped, na=False, regex=True)
        )
        
        mask_b_to_a = (
            df[user_col].astype(str).str.contains(party_b_escaped, na=False, regex=True) &
            df[counterparty_col].astype(str).str.contains(party_a_escaped, na=False, regex=True)
        )
        
        df_a_to_b = df[mask_a_to_b].copy()
        df_a_to_b['交易方向'] = f'{party_a} → {party_b}'
        
        df_b_to_a = df[mask_b_to_a].copy()
        df_b_to_a['交易方向'] = f'{party_b} → {party_a}'
        
        all_transactions = pd.concat([df_a_to_b, df_b_to_a], ignore_index=True)
        
        if len(all_transactions) == 0:
            print(f"\n[WARNING] 未找到 {party_a} 和 {party_b} 之间的交易记录")
            print(f"[INFO] {party_a} → {party_b}: {len(df_a_to_b)} 条")
            print(f"[INFO] {party_b} → {party_a}: {len(df_b_to_a)} 条")
            return None
        
        print(f"\n[OK] 找到 {len(all_transactions)} 条交易记录")
        print(f"     {party_a} → {party_b}: {len(df_a_to_b)} 条")
        print(f"     {party_b} → {party_a}: {len(df_b_to_a)} 条")
        
        if time_col:
            all_transactions['交易时间'] = pd.to_datetime(all_transactions[time_col], errors='coerce')
            
            print("\n" + "="*60)
            print("交易时间分布分析")
            print("="*60)
            
            valid_time = all_transactions['交易时间'].notna()
            if valid_time.any():
                time_df = all_transactions[valid_time].copy()
                
                time_df['交易小时'] = time_df['交易时间'].dt.hour
                hourly_dist = time_df.groupby('交易小时').size().reset_index(name='交易次数')
                
                print("\n【按小时分布】")
                print("小时 | 交易次数 | 柱状图")
                print("-"*40)
                max_count = hourly_dist['交易次数'].max()
                for _, row in hourly_dist.iterrows():
                    bar_len = int(row['交易次数'] / max_count * 20) if max_count > 0 else 0
                    bar = '█' * bar_len
                    print(f"{row['交易小时']:4d} | {row['交易次数']:8d} | {bar}")
                
                time_df['交易日期'] = time_df['交易时间'].dt.date
                daily_dist = time_df.groupby('交易日期').size().reset_index(name='交易次数')
                
                print("\n【按日期分布】（前10天）")
                print("日期       | 交易次数")
                print("-"*25)
                for _, row in daily_dist.head(10).iterrows():
                    print(f"{row['交易日期']} | {row['交易次数']:8d}")
                if len(daily_dist) > 10:
                    print(f"... 共 {len(daily_dist)} 天")
                
                time_df['交易星期'] = time_df['交易时间'].dt.day_name()
                weekday_dist = time_df.groupby('交易星期').size().reset_index(name='交易次数')
                weekday_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
                weekday_dist['交易星期'] = pd.Categorical(weekday_dist['交易星期'], categories=weekday_order, ordered=True)
                weekday_dist = weekday_dist.sort_values('交易星期')
                
                print("\n【按星期分布】")
                print("星期     | 交易次数")
                print("-"*20)
                weekday_cn = {
                    'Monday': '周一', 'Tuesday': '周二', 'Wednesday': '周三',
                    'Thursday': '周四', 'Friday': '周五', 'Saturday': '周六', 'Sunday': '周日'
                }
                for _, row in weekday_dist.iterrows():
                    cn_name = weekday_cn.get(row['交易星期'], row['交易星期'])
                    print(f"{cn_name:8s} | {row['交易次数']:8d}")
        
        print("\n" + "="*60)
        print("交易统计汇总")
        print("="*60)
        print(f"总交易次数: {len(all_transactions)}")
        
        if time_col and '交易时间' in all_transactions.columns:
            valid_time = all_transactions['交易时间'].notna()
            if valid_time.any():
                print(f"交易时间范围: {all_transactions.loc[valid_time, '交易时间'].min()} 到 {all_transactions.loc[valid_time, '交易时间'].max()}")
        
        if amount_col:
            all_transactions['交易金额'] = pd.to_numeric(all_transactions[amount_col], errors='coerce')
            valid_amount = all_transactions['交易金额'].notna()
            
            if valid_amount.any():
                print(f"\n【金额统计】")
                print(f"总交易金额: {all_transactions.loc[valid_amount, '交易金额'].sum():,.2f} 元")
                print(f"平均交易金额: {all_transactions.loc[valid_amount, '交易金额'].mean():,.2f} 元")
                print(f"最大交易金额: {all_transactions.loc[valid_amount, '交易金额'].max():,.2f} 元")
                print(f"最小交易金额: {all_transactions.loc[valid_amount, '交易金额'].min():,.2f} 元")
                
                print(f"\n【按方向统计】")
                for direction in all_transactions['交易方向'].unique():
                    dir_df = all_transactions[all_transactions['交易方向'] == direction]
                    dir_amount = pd.to_numeric(dir_df[amount_col], errors='coerce')
                    valid = dir_amount.notna()
                    if valid.any():
                        print(f"{direction}: {len(dir_df)} 笔, 金额: {dir_amount[valid].sum():,.2f} 元")
        
        return all_transactions
        
    except Exception as e:
        print(f"[ERROR] 分析过程出错: {e}")
        import traceback
        traceback.print_exc()
        return None

def run(file_path=None, **kwargs):
    """执行技能"""
    if file_path is None:
        print("[ERROR] 请提供文件路径")
        return
    
    target_parties = kwargs.get('target_parties', None)
    analyze_transactions(file_path, target_parties)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='交易时间分布分析')
    parser.add_argument('--file', dest='file_path', help='数据文件路径')
    parser.add_argument('--target_parties', help='目标交易方（逗号分隔，如: 苏州硕博,廖祖波）')
    args = parser.parse_args()
    
    if args.file_path:
        target_parties = args.target_parties.split(',') if args.target_parties else None
        run(file_path=args.file_path, target_parties=target_parties)
    else:
        print("[ERROR] 请通过 --file 参数指定文件路径")
        print("[INFO] 示例: python run.py --file your_file.csv --target_parties 苏州硕博,廖祖波")

"""
支付宝流水刑侦分析工具
可以直接运行，生成分析报告
"""

import pandas as pd
import numpy as np
from datetime import datetime
import json

class AlipayForensicAnalyzer:
    """支付宝流水刑侦分析器"""
    
    def __init__(self, file_path):
        self.file_path = file_path
        self.df = None
        self.report = {}
        
    def load_data(self):
        """加载数据"""
        print("="*60)
        print("第一阶段：数据加载与清洗")
        print("="*60)
        
        # 尝试不同编码
        encodings = ['gbk', 'utf-8', 'gb18030']
        for enc in encodings:
            try:
                self.df = pd.read_csv(self.file_path, encoding=enc)
                print(f"✅ 成功加载文件（编码：{enc}）")
                break
            except:
                continue
        
        if self.df is None:
            raise Exception("无法读取文件")
        
        print(f"\n数据概览：")
        print(f"- 总行数：{len(self.df)}")
        print(f"- 总列数：{len(self.df.columns)}")
        print(f"\n列名：")
        for i, col in enumerate(self.df.columns, 1):
            print(f"  {i}. {col}")
        
        # 数据清洗
        self._clean_data()
        
        return self
    
    def _clean_data(self):
        """数据清洗"""
        # 处理时间字段
        if '交易创建时间' in self.df.columns:
            self.df['交易创建时间'] = pd.to_datetime(self.df['交易创建时间'])
            self.df['交易日期'] = self.df['交易创建时间'].dt.date
            self.df['交易小时'] = self.df['交易创建时间'].dt.hour
            self.df['星期几'] = self.df['交易创建时间'].dt.dayofweek
        
        # 处理金额字段
        if '金额（元）' in self.df.columns:
            self.df['金额（元）'] = pd.to_numeric(self.df['金额（元）'], errors='coerce')
        
        print(f"\n✅ 数据清洗完成")
    
    def analyze_fund_flow(self):
        """资金流向分析"""
        print("\n" + "="*60)
        print("第二阶段：资金流向分析")
        print("="*60)
        
        results = {}
        
        # 收支统计
        if '收/支' in self.df.columns and '金额（元）' in self.df.columns:
            income = self.df[self.df['收/支'] == '收入']['金额（元）'].sum()
            expense = self.df[self.df['收/支'] == '支出']['金额（元）'].sum()
            
            results['总收入'] = income
            results['总支出'] = expense
            results['净流入'] = income - expense
            
            print(f"\n资金流向：")
            print(f"- 总收入：{income:,.2f} 元")
            print(f"- 总支出：{expense:,.2f} 元")
            print(f"- 净流入：{income - expense:,.2f} 元")
        
        # Top 10交易对手
        if '交易对方信息' in self.df.columns:
            top_counterparties = self.df.groupby('交易对方信息')['金额（元）'].agg(['sum', 'count'])
            top_counterparties = top_counterparties.sort_values('sum', ascending=False).head(10)
            
            print(f"\nTop 10 交易对手（按金额）：")
            for idx, (name, row) in enumerate(top_counterparties.iterrows(), 1):
                print(f"  {idx}. {name}: {row['sum']:,.2f}元 ({row['count']}笔)")
            
            results['top_counterparties'] = top_counterparties.to_dict()
        
        self.report['fund_flow'] = results
        return self
    
    def detect_anomalies(self):
        """异常交易检测"""
        print("\n" + "="*60)
        print("第三阶段：异常交易检测")
        print("="*60)
        
        anomalies = []
        
        # 1. 深夜交易（23:00-5:00）
        if '交易小时' in self.df.columns:
            night_transactions = self.df[(self.df['交易小时'] >= 23) | (self.df['交易小时'] <= 5)]
            if len(night_transactions) > 0:
                print(f"\n🌙 深夜交易（23:00-5:00）：{len(night_transactions)}笔")
                print(f"   总金额：{night_transactions['金额（元）'].sum():,.2f}元")
                anomalies.append({
                    'type': '深夜交易',
                    'count': len(night_transactions),
                    'amount': night_transactions['金额（元）'].sum()
                })
        
        # 2. 大额交易（>5000元）
        if '金额（元）' in self.df.columns:
            large_transactions = self.df[self.df['金额（元）'] > 5000]
            if len(large_transactions) > 0:
                print(f"\n💰 大额交易（>5000元）：{len(large_transactions)}笔")
                print(f"   总金额：{large_transactions['金额（元）'].sum():,.2f}元")
                anomalies.append({
                    'type': '大额交易',
                    'count': len(large_transactions),
                    'amount': large_transactions['金额（元）'].sum()
                })
        
        # 3. 整数金额交易
        if '金额（元）' in self.df.columns:
            integer_transactions = self.df[self.df['金额（元）'] % 100 == 0]
            if len(integer_transactions) > 0:
                print(f"\n🔢 整数金额交易：{len(integer_transactions)}笔")
                print(f"   可能涉及：赌博、行贿、洗钱等")
                anomalies.append({
                    'type': '整数金额',
                    'count': len(integer_transactions),
                    'amount': integer_transactions['金额（元）'].sum()
                })
        
        # 4. 频繁交易（同一对手1天内>5次）
        if '交易对方信息' in self.df.columns and '交易日期' in self.df.columns:
            freq_transactions = self.df.groupby(['交易对方信息', '交易日期']).size()
            frequent = freq_transactions[freq_transactions > 5]
            if len(frequent) > 0:
                print(f"\n⚡ 频繁交易（同一对手1天内>5次）：{len(frequent)}组")
                anomalies.append({
                    'type': '频繁交易',
                    'count': len(frequent),
                    'amount': 0
                })
        
        self.report['anomalies'] = anomalies
        return self
    
    def analyze_counterparty(self):
        """交易对手分析"""
        print("\n" + "="*60)
        print("第四阶段：交易对手分析")
        print("="*60)
        
        if '交易对方信息' not in self.df.columns:
            print("无交易对手信息")
            return self
        
        # 统计每个对手
        counterparty_stats = self.df.groupby('交易对方信息').agg({
            '金额（元）': ['sum', 'mean', 'count'],
            '交易创建时间': ['min', 'max']
        })
        
        print(f"\n交易对手统计：")
        print(f"- 总对手数：{len(counterparty_stats)}")
        
        # 高频对手
        high_freq = counterparty_stats[counterparty_stats[('金额（元）', 'count')] > 10]
        print(f"- 高频对手（>10次）：{len(high_freq)}个")
        
        # 大额对手
        high_amount = counterparty_stats[counterparty_stats[('金额（元）', 'sum')] > 10000]
        print(f"- 大额对手（>10000元）：{len(high_amount)}个")
        
        return self
    
    def generate_report(self):
        """生成分析报告"""
        print("\n" + "="*60)
        print("第五阶段：生成分析报告")
        print("="*60)
        
        report_file = f"alipay_forensic_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(self.report, f, ensure_ascii=False, indent=2)
        
        print(f"\n✅ 分析报告已保存：{report_file}")
        
        return self
    
    def run_full_analysis(self):
        """运行完整分析"""
        self.load_data()
        self.analyze_fund_flow()
        self.detect_anomalies()
        self.analyze_counterparty()
        self.generate_report()
        
        print("\n" + "="*60)
        print("分析完成！")
        print("="*60)
        
        return self


if __name__ == "__main__":
    # 使用示例
    import os
    # 获取当前脚本所在目录
    script_dir = os.path.dirname(os.path.abspath(__file__))
    file_path = os.path.join(script_dir, "data", "701888564_账户明细d2_20251013151824_part1.csv")
    
    print(f"分析文件: {file_path}")
    analyzer = AlipayForensicAnalyzer(file_path)
    analyzer.run_full_analysis()

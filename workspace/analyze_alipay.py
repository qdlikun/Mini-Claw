import pandas as pd

# 读取CSV文件
df = pd.read_csv('data/701888564_账户明细d2_20251013151824_part1.csv', encoding='gbk')

# 只筛选支出记录（用户作为付款方）
df_expense = df[df['收/支'] == '支出'].copy()

# 按收款方（交易对方信息）汇总
top10 = df_expense.groupby('交易对方信息')['金额（元）'].agg(['sum', 'count']).reset_index()
top10.columns = ['收款方信息', '总金额', '交易次数']
top10 = top10.sort_values('总金额', ascending=False).head(10)

print('收款方前十名（按金额汇总）：')
print('=' * 80)
for idx, row in top10.iterrows():
    print(f"{row.name+1:2d}. {row['收款方信息']:40s} 金额: {row['总金额']:>10.2f}元  次数: {int(row['交易次数']):>3d}")
print('=' * 80)
print(f"总计金额: {top10['总金额'].sum():.2f}元")

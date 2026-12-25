"""按用户、品类计算购买记录数和购买天数，再比较两种口径。"""
import argparse
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent
COUNTS = ROOT / 'data' / 'counts.csv'
RESULT = ROOT / 'results' / 'comparison.csv'


def aggregate(path, chunksize=300_000):
    columns = ['user_id', 'item_category', 'behavior_type', 'time']
    purchases = []
    for chunk in pd.read_csv(path, usecols=columns, chunksize=chunksize):
        purchases.append(chunk.loc[chunk.behavior_type.eq(4), ['user_id', 'item_category', 'time']])
    # 合并后再去重，避免同一个用户出现在不同分块时重复计数。
    events = pd.concat(purchases, ignore_index=True)
    if events.empty or events.isna().any().any():
        raise ValueError('未找到购买记录或购买记录存在缺失字段')
    events['day'] = pd.to_datetime(events.time, format='%Y-%m-%d %H').dt.normalize()
    buyers = events.groupby(['item_category', 'user_id']).day.agg(['size', 'nunique'])
    buyers['cross_day'] = buyers['nunique'].ge(2)
    buyers['same_day_only'] = buyers['size'].ge(2) & ~buyers.cross_day
    buyers['single'] = buyers['size'].eq(1)
    counts = buyers.groupby(level=0)[['single', 'same_day_only', 'cross_day']].sum()
    return counts.reset_index()


def compare(counts):
    df = counts.copy()
    df['buyers'] = df.single + df.same_day_only + df.cross_day
    df = df.sort_values(['buyers', 'item_category'], ascending=[False, True]).head(3).copy()
    df['multi'] = df.same_day_only + df.cross_day
    for key in ['multi', 'cross_day']:
        rate = df[key] / df.buyers
        df[key + '_pct'] = rate * 100
        df[key + '_rank'] = rate.rank(method='min', ascending=False).astype(int)
    df['gap_pp'] = 100 * df.same_day_only / df.buyers
    return df.sort_values('multi_rank').round(2)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--raw', type=Path, help='原始行为 CSV 路径，省略时使用汇总数据')
    args = parser.parse_args()
    if args.raw:
        counts = aggregate(args.raw)
        top = compare(counts)
        counts[counts.item_category.isin(top.item_category)].to_csv(COUNTS, index=False)
    else:
        top = compare(pd.read_csv(COUNTS))
    top.to_csv(RESULT, index=False)
    print(top.to_string(index=False))

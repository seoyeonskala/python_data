import pandas as pd
from pathlib import Path
from cleaning import clean_price, fill_missing, remove_outliers

BASE_DIR = Path(__file__).parent
df = pd.read_csv(BASE_DIR / 'sales_raw.csv')

print(df.shape)
print(df.info())
print(df.describe())
print(df.isna().sum())
print(df.head())

# 정제 파이프라인: 순서대로 함수 적용
df = clean_price(df, 'unit_price')
df = clean_price(df, 'quantity')
df['order_date'] = df['category'].astype('category')

print(df.dtypes)

df = fill_missing(df, 'unit_price', 'category')
print(df['unit_price'].isna().sum())

print('처리 전 max:', df['unit_price'].max())
df = remove_outliers(df, 'unit_price')
print('처리 후 max:', df['unit_price'].max())

df['amount'] = df['quantity'] * df['unit_price'] * (1 - df['discount'])

summary = df.groupby('category', observed=True).agg(
    건수=('unit_price', 'count'),
    평균가=('unit_price', 'mean'),
    중앙값=('unit_price', 'median'),
    총매출=('amount', 'sum'),
).round(1)
print(summary)

pivot = df.pivot_table(
    index='category',
    columns='region',
    values='amount',
    aggfunc='sum',
    fill_value=0,
)
print(pivot)

pd.options.mode.copy_on_write = True
df.loc[df['unit_price'] > 100, 'flag'] = 1
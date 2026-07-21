import pandas as pd
import polars as pl
import duckdb
import time
from pathlib import Path

BASE_DIR = Path(__file__).parent
FILE = BASE_DIR / 'events_large.csv'


# ── STEP 1: Pandas ──
start = time.perf_counter()
df = pd.read_csv(FILE)
res_pandas = (
    df.groupby('event_type')
    .agg(cnt=('amount', 'count'), avg=('amount', 'mean'))
    .sort_values('cnt', ascending=False)
    .reset_index()
)
t_pandas = (time.perf_counter() - start) * 1000
print(f'Pandas: {t_pandas:.0f} ms')
print(res_pandas.head())


# ── STEP 2: Polars Lazy ──
start = time.perf_counter()
res_polars = (
    pl.scan_csv(FILE)
    .group_by('event_type')
    .agg([
        pl.len().alias('cnt'),
        pl.col('amount').mean().alias('avg'),
    ])
    .sort('cnt', descending=True)
    .collect()
)
t_polars = (time.perf_counter() - start) * 1000
print(f'Polars: {t_polars:.0f} ms')
print(res_polars.head())


# ── STEP 3: DuckDB ──
start = time.perf_counter()
res_duck = duckdb.sql(f"""
    SELECT event_type,
           COUNT(amount) AS cnt,
           AVG(amount)   AS avg
    FROM '{FILE}'
    GROUP BY event_type
    ORDER BY cnt DESC
""").df()
t_duck = (time.perf_counter() - start) * 1000
print(f'DuckDB: {t_duck:.0f} ms')
print(res_duck.head())


# ── STEP 4: 결과 일치 검증 ──
a = res_pandas.sort_values('event_type').reset_index(drop=True)
b = res_polars.to_pandas().sort_values('event_type').reset_index(drop=True)
c = res_duck.sort_values('event_type').reset_index(drop=True)

pd.testing.assert_frame_equal(a, b, check_dtype=False, atol=1e-6)
pd.testing.assert_frame_equal(a, c, check_dtype=False, atol=1e-6)
print('✅ 세 엔진 결과 일치!')


# ── STEP 5: 벤치마크 표 ──
results = [
    ('Polars', t_polars),
    ('DuckDB', t_duck),
    ('Pandas', t_pandas),
]
base = t_pandas
print(f"\n{'엔진':<10}{'시간(ms)':>10}{'배속':>10}")
for name, t in sorted(results, key=lambda x: x[1]):
    print(f'{name:<10}{t:>10.0f}{base / t:>9.1f}x')
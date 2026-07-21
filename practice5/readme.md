# 📝 실습 5. Polars · DuckDB 성능 비교 (events_large.csv)

## 📌 실습 목표
동일한 집계 하나를 Pandas · Polars · DuckDB 세 엔진으로 각각 돌려 실행 시간을 비교하고, 세 엔진의 결과가 완전히 일치하는지 검증한다. 목적은 "어느 엔진이 우월한가"가 아니라, 상황에 맞는 도구를 고르는 안목과 "검증 없는 최적화는 버그"라는 감각을 기르는 것.

## ⚠️ 데이터 확인 (STEP 0)
가이드 예시는 `status`, `value` 컬럼을 전제로 했지만, 실제 `events_large.csv`(100만 행)의 컬럼은 다음과 같았음:
```
event_id, user_id, event_type, ts, amount
```
`status` 컬럼 자체가 없어 필터 조건을 제거하고, `value` → `amount`로 집계 대상을 맞춰 진행함.

## 비교할 질의 정의
> "event_type별로 묶어서, 건수와 amount 평균을 구한 뒤, 건수 내림차순으로 정렬한다"

## ✅ 구현 내용

### 1) Pandas (기준선)
```python
res_pandas = (
    df.groupby('event_type')
    .agg(cnt=('amount', 'count'), avg=('amount', 'mean'))
    .sort_values('cnt', ascending=False)
    .reset_index()
)
```

### 2) Polars (Lazy API)
```python
res_polars = (
    pl.scan_csv(FILE)          # scan = 지연 실행
    .group_by('event_type')
    .agg([
        pl.len().alias('cnt'),
        pl.col('amount').mean().alias('avg'),
    ])
    .sort('cnt', descending=True)
    .collect()                  # 여기서 실제 실행
)
```
`read_csv`가 아니라 `scan_csv` + `.collect()` 사용 — 계획을 먼저 세우고 최적화 후 실행하는 Lazy 방식.

### 3) DuckDB (SQL 직접 조회)
```python
res_duck = duckdb.sql(f"""
    SELECT event_type, COUNT(amount) AS cnt, AVG(amount) AS avg
    FROM '{FILE}'
    GROUP BY event_type
    ORDER BY cnt DESC
""").df()
```
CSV 파일을 별도 DB 적재 없이 SQL로 바로 조회.

### 4) 결과 일치 검증 (가장 중요한 단계)
```python
a = res_pandas.sort_values('event_type').reset_index(drop=True)
b = res_polars.to_pandas().sort_values('event_type').reset_index(drop=True)
c = res_duck.sort_values('event_type').reset_index(drop=True)

pd.testing.assert_frame_equal(a, b, check_dtype=False, atol=1e-6)
pd.testing.assert_frame_equal(a, c, check_dtype=False, atol=1e-6)
```
정렬 후 비교, 부동소수점 오차는 `atol`로 허용.

### 5) 벤치마크 표
```python
for name, t in sorted(results, key=lambda x: x[1]):
    print(f'{name:<10}{t:>10.0f}{base / t:>9.1f}x')
```

## 🔍 결과물 평가

**잘한 점**
- 가이드 예시 코드(`status`, `value`)를 그대로 베끼지 않고, 실제 CSV 컬럼(`event_type`, `amount`)을 먼저 확인한 뒤 그에 맞게 질의를 재정의한 점
- 성능 비교보다 "결과 일치 검증"을 먼저 수행해, 빠른 게 의미 있으려면 정확해야 한다는 원칙을 지킨 점
- `scan_csv`(Lazy) vs `read_csv`(Eager) 차이를 정확히 구분해 사용한 점

**아쉬운 점 / 개선하고 싶은 점**
- 첫 실행만 측정 시 캐시·초기화 비용이 섞일 수 있어, 가이드 권장대로 2~3회 반복 측정 후 안정된 값을 쓰는 것이 더 정확했을 것
- `amount` 값이 `event_type='view'`일 때 대부분 0으로 보여, 실제 유의미한 집계(구매 이벤트 등)로 필터링해 비교했다면 더 현실적인 벤치마크가 됐을 것

## 💡 배운 점
- 가이드나 예제 코드의 컬럼명을 맹신하지 않고, 실제 데이터를 먼저 열어 확인하는 습관의 중요성을 체감(컬럼명이 다르면 바로 `KeyError`)
- Lazy 실행이 빠른 이유는 "더 빨리 일해서"가 아니라 "쓸데없는 일을 안 해서"(predicate/projection pushdown)라는 점을 코드로 직접 확인
- 세 엔진의 파라미터 이름 차이(`header`/`has_header`, `names`/`new_columns`, `na_values`/`null_values`)를 실제로 겪으며, Pandas 문법을 Polars에 그대로 옮기면 안 된다는 것을 익힘

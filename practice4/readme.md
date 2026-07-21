# 📝 실습 4. Pandas 데이터 정제 (sales_raw.csv)

## 📌 실습 목표
결측치·이상치·타입 불일치가 섞인 현실적인 데이터(`sales_raw.csv`, 5,000행)를 정제한 뒤, 의미 있는 요약(그룹별 매출, 교차표)까지 만든다. 정제 규칙은 재사용 가능한 함수로 분리하고, pytest로 검증한다.

## ✅ 구현 내용

### 1) 진단 (STEP 0)
- `df.shape`, `df.info()`, `df.describe()`, `df.isna().sum()`, `df.head()`로 데이터 구조·타입·결측 현황 파악
- `unit_price` 최솟값이 `-299111`로 나오는 등 **이상치(음수 단가)** 사전 확인

### 2) 정제 함수 3종 (`cleaning.py`로 분리)

| 함수 | 역할 |
|---|---|
| `clean_price(df, col)` | 지정 컬럼을 `pd.to_numeric(errors='coerce')`로 숫자형 변환, 실패 값은 NaN |
| `fill_missing(df, col, group_col)` | `groupby(...).transform(lambda s: s.fillna(s.median()))`로 그룹별 중앙값 대치 |
| `remove_outliers(df, col, k=1.5)` | IQR 방식 윈저라이징(`clip(lower=low, upper=high)`)으로 극단값을 경계선까지 눌러줌 |

세 함수 모두 **입력만 받아 결과만 반환하는 순수 함수**로 설계 — 파일 저장이나 화면 출력 같은 부수효과 없음.

### 3) 파생 컬럼 계산
```python
df['amount'] = df['quantity'] * df['unit_price'] * (1 - df['discount'])
```
원본에 `amount` 컬럼이 없어, 수량·단가·할인율로 직접 계산해 추가.

### 4) 집계 3종
- **`groupby.agg` (named aggregation)**: 카테고리별 건수·평균가·중앙값·총매출
- **`pivot_table`**: 카테고리 × 지역 교차표(총매출 기준)
- **merge**: 합칠 다른 테이블이 이번 데이터엔 없어 생략(예시 코드로만 확인)

### 5) Copy-on-Write
```python
pd.options.mode.copy_on_write = True
df.loc[df['unit_price'] > 100, 'flag'] = 1
```
체인 인덱싱(`df[cond]['col'] = x`) 대신 `.loc`으로 안전하게 값 지정.

## 🧪 테스트 (`test_cleaning.py`)

| 테스트 | 검증 내용 |
|---|---|
| `test_clean_price_변환` | 문자열 숫자는 변환되고, 변환 불가한 값은 NaN이 되는지 |
| `test_fill_missing_그룹별_중앙값` | 그룹별 중앙값으로 결측이 정확히 채워지는지 |
| `test_remove_outliers_극단값_눌림` | 극단값이 경계선까지 눌리는지 |
| `test_remove_outliers_정상값_유지` | 이상치가 없으면 값이 그대로 유지되는지 |

```bash
pytest -v
```
4개 테스트 모두 PASSED 확인.

## 🔍 결과물 평가

**잘한 점**
- 정제 로직을 `cleaning.py`로 분리해, 다음 달 새 데이터가 와도 그대로 재사용 가능한 구조로 만든 점
- `dropna()`로 무작정 지우지 않고, 그룹별 중앙값 대치로 정보 손실을 최소화한 점
- 이상치를 삭제가 아니라 윈저라이징으로 처리해 행을 살리면서 왜곡만 제거한 점
- 각 함수에 pytest를 붙여 "정제 규칙이 여전히 맞게 동작하는지" 자동 검증 가능하게 만든 점

**아쉬운 점 / 개선하고 싶은 점**
- `merge` 단계는 합칠 테이블이 없어 생략됨 — 실제 다른 테이블(예: 상품 마스터)이 있었다면 `how` 옵션에 따라 행 수가 달라지는 것까지 검증했어야 함
- `remove_outliers`가 `unit_price`에만 적용됨 — `quantity`, `discount` 등 다른 수치형 컬럼에도 이상치가 있는지는 별도 확인 안 함

## 💡 배운 점
- `transform`은 `agg`와 달리 그룹 연산 결과를 원래 행 개수 그대로 돌려줘서, `fillna`에 바로 활용할 수 있다는 것을 익힘
- IQR 윈저라이징의 상한(`high`)이 실제 데이터 최댓값보다 크면, "처리 전후 max가 똑같이 나오는 것"이 정상이라는 걸 직접 확인(버그가 아니라 애초에 이상치가 없었던 것)
- 순수 함수로 정제 단계를 쪼개두면, 함수 하나당 테스트 하나씩 붙이는 리듬이 자연스럽게 생기고 이게 종합실습1(ETL 파이프라인)의 설계 원칙과 그대로 이어진다는 것을 체감

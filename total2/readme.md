# 📝 종합실습 2. EDA + 통계 + ML 파이프라인

## 📌 실습 목표
탐색(EDA) → 시각화 → 통계 검정 → 머신러닝 순서를 지켜, 데이터 분석의 전형적인 흐름을 처음부터 끝까지 경험한다. 두 데이터셋(Adult Census Income, telco_churn)으로 각각 진행.

## 데이터셋 1: Adult Census Income (`team` 폴더)

### ✅ Pandas + Polars 양쪽 로딩 및 비교
```python
df_pd = pd.read_csv(url, header=None, names=cols, na_values=" ?", skipinitialspace=True)
df_pl = pl.read_csv(url, has_header=False, new_columns=cols, null_values=" ?", schema=schema)
```
- Pandas와 Polars의 파라미터 이름 차이(`header`/`has_header`, `names`/`new_columns`) 확인 후 수정
- Polars에서 숫자 컬럼이 `String`으로 잘못 추론되는 문제 → `schema` 직접 지정으로 해결

### ✅ 숨겨진 결측치 발견
- `df.isna().sum()`으로는 전부 0으로 나왔으나, 실제로는 `?`라는 문자열로 결측치가 숨어 있었음
- `(df == '?').sum()`으로 발견: `workclass` 1,836 / `occupation` 1,843 / `native-country` 583
- `?` → NaN 변환 후 `dropna()`, `drop_duplicates()` 적용: 32,561행 → 30,139행 (결측 7.4%, 중복 24건)
- Pandas·Polars 양쪽 모두 동일하게 정제해 결과 일치 확인

### ✅ 시각화
- Seaborn 정적 차트: `age` 분포 히스토그램+KDE
- Plotly 인터랙티브 차트: `education`별 `income` 구간 비교 (그룹비교, HTML 저장)

### ✅ 통계 분석
- 기술통계: 수치형 컬럼 전체(`age`, `fnlwgt`, `education-num`, `capital-gain`, `capital-loss`, `hours-per-week`) 대상
- 상관계수 + 히트맵 저장
- t-검정: 소득 구간(`<=50K` vs `>50K`)별 나이 차이 → p≈0.0, 유의미. `<=50K` 평균 36.6세 vs `>50K` 평균 44.0세

### ✅ ML Pipeline
```python
preprocessor = ColumnTransformer([...])
pipe = Pipeline([('prep', preprocessor), ('model', RandomForestClassifier(...))])
```
- feature: `OneHotEncoder`(순서 없는 범주형) — 타깃: `(income == '>50K').astype(int)`로 직접 0/1 매핑
- 평가: Accuracy + ROC-AUC + classification_report (불균형 데이터라 정확도만으론 부족)
- `joblib.dump`로 전처리 포함 전체 파이프라인 저장 및 재로딩 검증

## 데이터셋 2: telco_churn.csv (`total2` 폴더)

### ⚠️ 컬럼명 확인
가이드 예시(`Churn`, `MonthlyCharges` 등 PascalCase)와 실제 CSV(`churn`, `monthly_charges` 등 snake_case)가 달라 컬럼명 전체를 실제 데이터에 맞게 수정. `churn`은 이미 0/1로 되어 있어 별도 변환 불필요.

### ✅ EDA
```python
df.group_by('churn').len()   # 0: 5,315 / 1: 1,685 → 이탈 24% (불균형)
```

### ✅ 시각화
- Plotly 박스플롯: 이탈 여부별 월 요금 분포 → HTML 저장

### ✅ 통계 검정
- t-검정: 이탈군 vs 잔류군 요금 차이 → p≈1.23e-20, 유의미
- 카이제곱: 계약 유형 × 이탈 여부 → p≈1.32e-70, 유의미

### ✅ ML Pipeline
- num_cols: `tenure_months`, `monthly_charges`, `total_charges`, `senior`, `num_services`
- cat_cols: `contract`, `payment_method`, `gender`
- `stratify=y`로 train/test 이탈 비율 동일하게 유지
- 결과: **ROC-AUC = 0.632** (가이드 예시값 0.66과는 다른 데이터셋이라 차이 있으나, 같은 해석 범주: "동전보다는 낫지만 개선 여지 있음")

## 🔍 결과물 평가

**잘한 점**
- 가이드 예시와 실제 데이터의 컬럼명·타입이 다를 때마다, 임의로 짐작하지 않고 직접 CSV를 열어 확인 후 코드에 반영한 점
- "결측치 0개"라는 1차 결과를 그대로 믿지 않고, `?` 같은 숨겨진 결측치를 능동적으로 의심하고 검증한 점
- Pipeline으로 전처리+모델을 묶어 데이터 누수를 구조적으로 방지한 점
- 불균형 데이터에서 정확도 대신 ROC-AUC를 지표로 사용한 이유를 이해하고 적용한 점

**아쉬운 점 / 개선하고 싶은 점**
- t-검정에서 "연관"과 "인과"를 구분해 해석 문구를 넣긴 했으나, 리포트 전반에 이 원칙을 더 명시적으로 강조할 수 있었음
- `fnlwgt`(인구조사 가중치)처럼 분석적으로 의미가 약한 컬럼을 상관계수/모델링에 그대로 포함시켜, 사전에 컬럼별 의미를 더 꼼꼼히 파악했으면 더 깔끔한 feature 선택이 가능했을 것

## 💡 배운 점
- EDA → 시각화 → 통계검정 → ML 순서를 지키는 이유를 체감: 바로 모델부터 돌렸다면 "왜 이 성능이 나왔는지" 설명이 불가능했을 것
- 같은 실습 가이드라도 실제 제공되는 데이터셋(컬럼명, 형태)은 매번 다를 수 있어, 가이드는 "접근 방식"으로 참고하고 데이터는 직접 확인하는 습관이 중요함을 재확인
- p-value가 작다고 곧바로 "인과"라고 서술하면 안 된다는 것, 그리고 이게 분석가로서 가장 흔히 저지르는 해석 오류라는 점을 새로 배움

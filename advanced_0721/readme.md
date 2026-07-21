# 📝 Advanced. 모델 성능 추적 + 데이터 드리프트 감지

## 📌 과제 목표
지금까지 배운 EDA/통계검정(종합2), ML Pipeline(종합2), 자동화 구조(종합3)를 하나로 엮어, "모델을 한 번 학습하고 끝"이 아니라 **매 실행마다 성능을 기록하고, 데이터 분포가 이전과 통계적으로 달라졌는지(드리프트) 자동으로 감지**하는 모니터링 시스템을 만든다.

## 🧠 왜 이런 과제인가
실무에서는 데이터가 계속 새로 들어오고, 시간이 지나면서 데이터의 특성이 바뀌어(데이터 드리프트) 예전엔 잘 맞던 모델이 점점 안 맞게 되는 경우가 흔하다. "성능이 왜 떨어졌지?"를 사후에 붙잡고 헤매지 않으려면, 실행할 때마다 자동으로 이상 여부를 기록해두는 구조가 필요하다.

## 📁 구성

```
advanced_0721/
├── config.py       # 불변 설정 (종합3 패턴 재사용)
├── monitor.py       # 배치 로드 → 드리프트 감지 → 학습 → 기록
├── telco_churn.csv
└── output/
    ├── history.json     # 실행마다 누적되는 성능·드리프트 기록
    ├── prev_batch.csv    # 다음 실행에서 비교할 "직전 배치"
    └── model_*.joblib
```

## ✅ 구현 내용

### 1) 새 데이터 배치 시뮬레이션
```python
def load_new_batch(cfg, sample_frac=0.7):
    df = pd.read_csv(cfg.data_path)
    return df.sample(frac=sample_frac).reset_index(drop=True)
```
매 실행마다 전체 데이터의 70%를 랜덤 샘플링해 "매번 조금씩 다른 새 데이터가 들어온다"는 상황을 흉내냄.

### 2) 드리프트 감지 (통계검정 재사용)
```python
def detect_drift(old_df, new_df, col='monthly_charges', threshold=0.05):
    t_stat, p_value = stats.ttest_ind(old_df[col], new_df[col], equal_var=False)
    drifted = bool(p_value < threshold)
    return {'drifted': drifted, 'p_value': float(round(p_value, 6)), 'reason': ...}
```
종합실습2에서 배운 t-검정을 "그룹 비교"가 아니라 **"이전 배치 vs 이번 배치 비교"**로 응용 — 최초 실행 시엔 비교 대상이 없어 `drifted: false`로 처리.

### 3) 모델 재학습 + 평가 (ML Pipeline 재사용)
```python
preprocessor = ColumnTransformer([...])
pipe = Pipeline([('prep', preprocessor), ('model', RandomForestClassifier(...))])
auc = roc_auc_score(y_te, pipe.predict_proba(X_te)[:, 1])
```
종합실습2의 Pipeline 구조를 그대로 재사용해 매 실행마다 새로 학습하고 ROC-AUC 산출.

### 4) 히스토리 기록/불러오기 (JSON)
```python
def save_history(cfg, history):
    cfg.history_path.write_text(json.dumps(history, ensure_ascii=False, indent=2), encoding='utf-8')
```
실행마다 `{timestamp, roc_auc, drift, n_rows}`를 리스트에 누적 저장 — 시계열로 추적 가능.

### 5) 전체 조율 — `run_once()`
```python
def run_once(cfg=CONFIG):
    old_df = pd.read_csv(PREV_BATCH_PATH) if PREV_BATCH_PATH.exists() else None
    new_df = load_new_batch(cfg)
    drift_result = detect_drift(old_df, new_df, threshold=cfg.drift_threshold)
    pipe, auc = train_and_evaluate(new_df)
    ...
    new_df.to_csv(PREV_BATCH_PATH, index=False)   # 다음 실행을 위해 배치 저장
```

## ⚠️ 겪은 문제 및 해결

### numpy 타입은 JSON으로 직렬화 안 됨
```
TypeError: Object of type bool is not JSON serializable
```
`scipy.stats` 계산 결과(`p_value < threshold`)가 `numpy.bool_`, `numpy.float64`로 나와 `json.dumps()`가 실패. `bool()`, `float()`로 명시적 형변환해 해결.

## 📊 실행 결과 (3회 반복)

| 실행 | ROC-AUC | p-value | drifted |
|---|---|---|---|
| 1 (최초) | 0.651 | - | false (비교 대상 없음) |
| 2 | 0.656 | 0.494 | false |
| 3 | 0.602 | 0.814 | false |

같은 원본 CSV에서 랜덤 샘플링만 했으므로, 데이터의 본질적 분포는 안 바뀌어 `drifted: false`가 일관되게 나온 것은 예상된 결과. ROC-AUC의 0.60~0.66 변동은 샘플링에 따른 정상적인 흔들림.

## 🔍 결과물 평가

**잘한 점**
- 서로 다른 실습(통계검정, ML Pipeline, 자동화)에서 배운 요소들을 하나의 파이프라인으로 자연스럽게 통합한 점
- "평소엔 조용히 정상이라고 알려주다가, 실제 이상이 생기면 감지하는" 실무형 모니터링 개념을 직접 구현한 점
- numpy 타입과 JSON 직렬화 충돌이라는, 실무에서도 흔히 겪는 문제를 직접 만나고 해결한 경험

**아쉬운 점 / 개선하고 싶은 점**
- 지금은 `monthly_charges` 한 컬럼만 드리프트 검정 대상으로 삼음 — 여러 컬럼을 동시에 감시하거나, 범주형 컬럼의 분포 변화(카이제곱)까지 포함하면 더 견고한 감지가 가능할 것
- 드리프트가 실제로 감지되는지는 아직 검증하지 못함 — 데이터를 의도적으로 왜곡(예: `monthly_charges`를 2배로)해 `drifted: true`가 뜨는지 확인하는 테스트가 필요

## 💡 배운 점
- 통계 검정이 "두 그룹 비교"뿐 아니라 "시간에 따른 데이터 변화 감지"에도 그대로 응용될 수 있다는 것을 체감 — 배운 도구를 다른 문제에 재적용하는 감각
- `numpy` 계산 결과는 겉보기엔 파이썬 기본 타입과 똑같아 보여도 실제로는 다른 타입(`numpy.bool_`, `numpy.float64`)일 수 있고, JSON 저장처럼 엄격한 타입 검사가 있는 곳에서 문제가 드러난다는 것을 실습으로 확인
- "매번 같은 결과가 나오면 오히려 이상하다"는 감각 — 랜덤 샘플링 기반 모니터링에서는 약간의 변동이 정상이고, 그 변동의 폭을 아는 것 자체가 모니터링의 기준선이 된다는 것을 배움

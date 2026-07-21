from pathlib import Path
import polars as pl
import pandas as pd
import plotly.express as px
from scipy import stats
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.impute import SimpleImputer
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score, classification_report
import joblib

BASE_DIR = Path(__file__).parent
OUT_DIR = BASE_DIR / 'output'
OUT_DIR.mkdir(exist_ok=True)


# ── STEP 0: EDA ──
df = pl.read_csv(BASE_DIR / 'telco_churn.csv')
print(df.shape)
print(df.columns)
print(df.head())
print(df.describe())

print(df.group_by('churn').len())   # 이탈 비율 확인


# ── STEP 1: 그룹 비교 ──
print(df.group_by('churn').agg([
    pl.col('monthly_charges').mean().alias('평균요금'),
    pl.col('tenure_months').mean().alias('평균가입기간'),
    pl.len().alias('인원'),
]))


# ── STEP 2: Plotly 시각화 ──
pdf = df.to_pandas()
fig = px.box(pdf, x='churn', y='monthly_charges', title='이탈 여부별 월 요금 분포')
fig.write_html(OUT_DIR / 'churn_charges.html')
print(f'Plotly 저장 완료: {OUT_DIR / "churn_charges.html"}')


# ── STEP 3: 통계 검정 ──
churn_yes = pdf[pdf['churn'] == 1]['monthly_charges']
churn_no = pdf[pdf['churn'] == 0]['monthly_charges']
t, p = stats.ttest_ind(churn_yes, churn_no, equal_var=False)
print(f'\nt-검정 p = {p:.2e}')
if p < 0.05:
    print('-> 이탈군과 잔류군의 요금 차이는 통계적으로 유의미합니다')

table = pd.crosstab(pdf['contract'], pdf['churn'])
chi2, p2, dof, expected = stats.chi2_contingency(table)
print(f'카이제곱 p = {p2:.2e}')
if p2 < 0.05:
    print('-> 계약 유형과 이탈 여부는 통계적으로 유의미한 연관이 있습니다')


# ── STEP 5: ColumnTransformer ──
num_cols = ['tenure_months', 'monthly_charges', 'total_charges', 'senior', 'num_services']
cat_cols = ['contract', 'payment_method', 'gender']

preprocessor = ColumnTransformer([
    ('num', Pipeline([
        ('imp', SimpleImputer(strategy='median')),
        ('sc', StandardScaler()),
    ]), num_cols),
    ('cat', OneHotEncoder(handle_unknown='ignore'), cat_cols),
])


# ── STEP 6: 모델 학습 ──
X = pdf.drop(columns=['churn', 'customer_id'])
y = pdf['churn'].astype(int)   # 이미 0/1이라 바로 사용 가능

X_tr, X_te, y_tr, y_te = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y,
)

pipe = Pipeline([
    ('prep', preprocessor),
    ('model', RandomForestClassifier(n_estimators=200, random_state=42, n_jobs=-1)),
])
pipe.fit(X_tr, y_tr)


# ── STEP 7: 평가 ──
proba = pipe.predict_proba(X_te)[:, 1]
auc = roc_auc_score(y_te, proba)
print(f'\nROC-AUC = {auc:.3f}')
print(classification_report(y_te, pipe.predict(X_te)))

joblib.dump(pipe, OUT_DIR / 'churn_model.joblib')
print(f'모델 저장 완료: {OUT_DIR / "churn_model.joblib"}')
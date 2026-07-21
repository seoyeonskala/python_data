import json
import pandas as pd
from datetime import datetime
from scipy import stats
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.impute import SimpleImputer
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score
import joblib

from config import CONFIG


def load_new_batch(cfg, sample_frac=0.7):
    """매번 실행할 때마다 전체 데이터 중 일부를 랜덤 샘플링해 '새 데이터'처럼 다룬다"""
    df = pd.read_csv(cfg.data_path)
    sample =  df.sample(frac=sample_frac).reset_index(drop=True)
    # 테스트용: 요금을 일부러 확 올려서 드리프트 유발
    # sample['monthly_charges'] = sample['monthly_charges'] * 2
    return sample


def detect_drift(old_df, new_df, col='monthly_charges', threshold=0.05):
    """이전 배치와 t-검정으로 비교해 분포가 유의미하게 바뀌었는지 확인"""
    if old_df is None:
        return {'drifted': False, 'p_value': None, 'reason': '이전 데이터 없음(최초 실행)'}

    t_stat, p_value = stats.ttest_ind(old_df[col], new_df[col], equal_var=False)
    drifted = bool(p_value < threshold)   # ← bool()로 명시적 변환

    return {
        'drifted': drifted,
        'p_value': float(round(p_value, 6)),   # ← float()로 명시적 변환
        'reason': f'{col} 분포가 유의미하게 변함' if drifted else '유의미한 변화 없음',
    }


def train_and_evaluate(df):
    """ColumnTransformer + RandomForest Pipeline으로 학습하고 ROC-AUC 반환"""
    num_cols = ['tenure_months', 'monthly_charges', 'total_charges', 'senior', 'num_services']
    cat_cols = ['contract', 'payment_method', 'gender']

    X = df[num_cols + cat_cols]
    y = df['churn'].astype(int)

    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)

    preprocessor = ColumnTransformer([
        ('num', Pipeline([('imp', SimpleImputer(strategy='median')), ('sc', StandardScaler())]), num_cols),
        ('cat', OneHotEncoder(handle_unknown='ignore'), cat_cols),
    ])
    pipe = Pipeline([
        ('prep', preprocessor),
        ('model', RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1)),
    ])
    pipe.fit(X_tr, y_tr)

    auc = roc_auc_score(y_te, pipe.predict_proba(X_te)[:, 1])
    return pipe, auc


def load_history(cfg):
    if cfg.history_path.exists():
        return json.loads(cfg.history_path.read_text(encoding='utf-8'))
    return []


def save_history(cfg, history):
    cfg.output_dir.mkdir(parents=True, exist_ok=True)
    cfg.history_path.write_text(json.dumps(history, ensure_ascii=False, indent=2), encoding='utf-8')


# 이전 배치를 기억해두기 위한 전역 변수용 파일
PREV_BATCH_PATH = CONFIG.output_dir / 'prev_batch.csv'


def run_once(cfg=CONFIG):
    """전체 파이프라인을 한 번 실행: 새 데이터 로드 -> 드리프트 감지 -> 학습 -> 기록"""
    cfg.output_dir.mkdir(parents=True, exist_ok=True)
    history = load_history(cfg)

    old_df = pd.read_csv(PREV_BATCH_PATH) if PREV_BATCH_PATH.exists() else None
    new_df = load_new_batch(cfg)

    drift_result = detect_drift(old_df, new_df, threshold=cfg.drift_threshold)

    pipe, auc = train_and_evaluate(new_df)

    record = {
        'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'roc_auc': float(round(auc, 3)),
        'drift': drift_result,
        'n_rows': len(new_df),
    }
    history.append(record)
    save_history(cfg, history)

    # 다음 실행을 위해 이번 배치를 저장해둠
    new_df.to_csv(PREV_BATCH_PATH, index=False)

    model_path = cfg.output_dir / f'model_{datetime.now().strftime("%Y%m%d_%H%M%S")}.joblib'
    joblib.dump(pipe, model_path)

    print(f"실행 완료 — ROC-AUC: {auc:.3f} / 드리프트: {drift_result['drifted']} ({drift_result['reason']})")
    return record


if __name__ == '__main__':
    run_once()
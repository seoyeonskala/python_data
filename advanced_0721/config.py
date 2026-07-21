from dataclasses import dataclass
from pathlib import Path

BASE_DIR = Path(__file__).parent

@dataclass(frozen=True)
class Config:
    data_path: Path = BASE_DIR / 'telco_churn.csv'
    output_dir: Path = BASE_DIR / 'output'
    template_dir: Path = BASE_DIR / 'templates'
    history_path: Path = BASE_DIR / 'output' / 'history.json'
    drift_threshold: float = 0.05   # p-value가 이보다 작으면 드리프트로 판단

CONFIG = Config()
from dataclasses import dataclass
from pathlib import Path

BASE_DIR = Path(__file__).parent


@dataclass(frozen=True)
class Config:
    data_path: Path = BASE_DIR / 'sales_raw.csv'
    output_dir: Path = BASE_DIR / 'output'
    template_dir: Path = BASE_DIR / 'templates'
    title: str = '일일 매출 리포트'
    top_n: int = 10


CONFIG = Config()
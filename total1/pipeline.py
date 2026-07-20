import asyncio
import pandas as pd
from pathlib import Path
from pydantic import ValidationError
from models import Product


# ── Extract ──
async def fetch(item_id):
    """(임시) 실제 API 호출 대신 sleep으로 흉내. 나중에 진짜 API로 교체."""
    await asyncio.sleep(0.1)
    return {
        "id": item_id,
        "name": f"Product{item_id}",
        "category": "food",
        "price": 10.0,
    }


async def extract(ids: list[int], max_concurrent: int = 10) -> list[dict]:
    sem = asyncio.Semaphore(max_concurrent)  # 백프레셔

    async def one(i):
        async with sem:
            for attempt in range(3):  # 재시도
                try:
                    return await fetch(i)
                except Exception:
                    if attempt == 2:
                        raise
                    await asyncio.sleep(2**attempt)

    results = await asyncio.gather(*[one(i) for i in ids], return_exceptions=True)
    return [r for r in results if not isinstance(r, Exception)]


# ── Transform ──
def transform(raw: list[dict]) -> tuple[list, list]:
    valid, invalid = [], []
    for row in raw:
        try:
            valid.append(Product(**row))
        except ValidationError as e:
            invalid.append({"data": row, "errors": e.errors()})
    return valid, invalid


# ── Load ──
def load(valid: list, out_dir: str = "output") -> pd.DataFrame:
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame([v.model_dump() for v in valid])
    df.to_csv(f"{out_dir}/products.csv", index=False)
    df.to_parquet(f"{out_dir}/products.parquet", index=False)
    return df


# ── Orchestrate ──
async def run(ids: list[int]) -> dict:
    raw = await extract(ids)  # E
    valid, invalid = transform(raw)  # T
    df = load(valid)  # L
    return {
        "total": len(raw),
        "valid": len(valid),
        "invalid": len(invalid),
        "rows_saved": len(df),
    }


if __name__ == "__main__":
    summary = asyncio.run(run(list(range(60))))
    print(summary)

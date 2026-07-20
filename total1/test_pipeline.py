import pandas as pd
from pipeline import transform


def test_카테고리_소문자화():
    valid, _ = transform([{"id": 1, "name": "A", "category": " FOOD ", "price": 10}])
    assert valid[0].category == "food"


def test_음수_가격_거부():
    valid, invalid = transform(
        [{"id": 1, "name": "A", "category": "food", "price": -5}]
    )
    assert len(valid) == 0
    assert len(invalid) == 1


def test_유효_무효_건수_일치():
    rows = [
        {"id": 1, "name": "A", "category": "food", "price": 10},
        {"id": 2, "name": "B", "category": "drink", "price": 20},
        {"id": 3, "name": "C", "category": "food", "price": -5},
    ]
    valid, invalid = transform(rows)
    assert len(valid) + len(invalid) == len(rows)


def test_parquet_라운드트립(tmp_path):
    df = pd.DataFrame({"id": [1, 2], "price": [10.5, 20.0]})
    p = tmp_path / "test.parquet"
    df.to_parquet(p, index=False)
    back = pd.read_parquet(p)
    pd.testing.assert_frame_equal(df, back)


def test_이름_필드_존재():
    valid, _ = transform([{"id": 1, "name": "Widget", "category": "food", "price": 10}])
    assert valid[0].name == "Widget"


def test_카테고리_공백_제거():
    valid, _ = transform([{"id": 1, "name": "A", "category": "  Drink  ", "price": 5}])
    assert valid[0].category == "drink"

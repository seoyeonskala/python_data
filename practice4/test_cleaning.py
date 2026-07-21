import pandas as pd
from cleaning import clean_price, fill_missing, remove_outliers


def test_clean_price_변환():
    df = pd.DataFrame({'unit_price': ['100', '200', 'abc']})
    result = clean_price(df, 'unit_price')
    assert result['unit_price'].iloc[0] == 100
    assert result['unit_price'].iloc[1] == 200
    assert pd.isna(result['unit_price'].iloc[2])  # 'abc'는 NaN이 되어야 함


def test_fill_missing_그룹별_중앙값():
    df = pd.DataFrame({
        'category': ['A', 'A', 'A', 'B', 'B'],
        'unit_price': [100, 200, None, 50, 150],
    })
    result = fill_missing(df, 'unit_price', 'category')
    assert result['unit_price'].isna().sum() == 0
    assert result.loc[2, 'unit_price'] == 150  # A그룹 중앙값(100,200)의 중앙값


def test_remove_outliers_극단값_눌림():
    df = pd.DataFrame({'unit_price': [10, 12, 11, 13, 1000]})  # 1000이 극단값
    result = remove_outliers(df, 'unit_price')
    assert result['unit_price'].max() < 1000  # 극단값이 경계선까지 눌려야 함


def test_remove_outliers_정상값_유지():
    df = pd.DataFrame({'unit_price': [10, 20, 30, 40, 50]})  # 극단값 없음
    result = remove_outliers(df, 'unit_price')
    assert result['unit_price'].max() == 50  # 눌릴 게 없으니 그대로 유지
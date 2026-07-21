import pandas as pd


def clean_price(df, col='unit_price'):
    """
    지정한 컬럼을 숫자형으로 변환한다. 변환 실패 값은 NaN 처리.

    Args:
        df (pd.DataFrame): 원본 데이터프레임
        col (str): 숫자로 변환할 컬럼명

    Returns:
        pd.DataFrame: col이 숫자형으로 변환된 데이터프레임 (원본 복사본)
    """
    df = df.copy()
    df[col] = pd.to_numeric(df[col], errors='coerce')
    return df


def fill_missing(df, col='unit_price', group_col='category'):
    """
    group_col 기준으로 그룹별 중앙값을 계산해 col의 결측치를 채운다.

    Args:
        df (pd.DataFrame): 원본 데이터프레임
        col (str): 결측치를 채울 컬럼명
        group_col (str): 그룹 기준이 되는 컬럼명

    Returns:
        pd.DataFrame: col의 결측치가 채워진 데이터프레임 (원본 복사본)
    """
    df = df.copy()
    df[col] = df.groupby(group_col, observed=True)[col].transform(
        lambda s: s.fillna(s.median())
    )
    return df


def remove_outliers(df, col='unit_price', k=1.5):
    """
    IQR 방식(윈저라이징)으로 col의 극단값을 경계선까지 눌러준다.

    Args:
        df (pd.DataFrame): 원본 데이터프레임
        col (str): 이상치를 처리할 컬럼명
        k (float): IQR 배수 (기본 1.5)

    Returns:
        pd.DataFrame: col이 윈저라이징된 데이터프레임 (원본 복사본)
    """
    df = df.copy()
    q1, q3 = df[col].quantile(0.25), df[col].quantile(0.75)
    iqr = q3 - q1
    low, high = q1 - k * iqr, q3 + k * iqr
    df[col] = df[col].clip(lower=low, upper=high)
    return df
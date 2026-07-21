import pandas as pd
from datetime import datetime
from jinja2 import Environment, FileSystemLoader
from config import CONFIG
from pathlib import Path
import plotly.express as px
import os
import requests
from dotenv import load_dotenv
import time as time_module

load_dotenv()

def aggregate(df: pd.DataFrame, top_n: int = 10) -> dict:
    """데이터를 집계해 리포트에 넣을 값들을 만든다."""
    return {
        'kpi': {
            '총매출': int(df['amount'].sum()),
            '주문수': len(df),
            '평균주문액': round(df['amount'].mean(), 1),
        },
        'by_category': (
            df.groupby('category', observed=True)['amount']
            .sum()
            .sort_values(ascending=False)
            .head(top_n)
            .reset_index()
            .to_dict('records')
        ),
    }


def make_chart_html(df: pd.DataFrame) -> str:
    """카테고리별 매출 막대 차트를 HTML 조각으로 반환한다."""
    chart_data = (
        df.groupby('category', observed=True)['amount']
        .sum()
        .reset_index()
        .sort_values('amount', ascending=False)
    )
    fig = px.bar(chart_data, x='category', y='amount', title='카테고리별 총매출')
    return fig.to_html(full_html=False, include_plotlyjs='cdn')


def render(data: dict, chart_html: str, cfg) -> Path:
    """집계 데이터 + 차트를 Jinja2 템플릿에 부어넣어 HTML 파일로 저장한다."""
    env = Environment(loader=FileSystemLoader(str(cfg.template_dir)))
    tpl = env.get_template('report.html')

    html = tpl.render(
        title=cfg.title,
        generated_at=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        chart_html=chart_html,
        **data,
    )

    cfg.output_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    out = cfg.output_dir / f'report_{stamp}.html'
    out.write_text(html, encoding='utf-8')
    return out


def run_once():
    """전체 파이프라인을 한 번 실행한다."""
    df = pd.read_csv(CONFIG.data_path)

    if 'amount' not in df.columns:
        df['amount'] = df['quantity'] * df['unit_price'] * (1 - df['discount'])

    data = aggregate(df, CONFIG.top_n)
    chart_html = make_chart_html(df)
    path = render(data, chart_html, CONFIG)
    print(f'리포트 생성: {path}')
    notify_slack(path)

def run_once_with_retry(max_retries=3):
    """
    run_once()를 실행하되, 실패 시 지수 백오프(1→2→4초)로 재시도한다.
    데이터 파일이 아직 준비 안 됐거나, 일시적 오류가 있을 때를 대비.
    """
    for attempt in range(max_retries):
        try:
            run_once()
            return   # 성공하면 즉시 종료
        except FileNotFoundError as e:
            if attempt == max_retries - 1:
                print(f'[최종 실패] 데이터 파일을 끝내 찾지 못했습니다: {e}')
                return
            wait = 2 ** attempt
            print(f'데이터 파일 없음, {wait}초 후 재시도... ({attempt + 1}/{max_retries})')
            time_module.sleep(wait)
        except Exception as e:
            if attempt == max_retries - 1:
                print(f'[최종 실패] {e}')
                return
            wait = 2 ** attempt
            print(f'오류 발생({e}), {wait}초 후 재시도...')
            time_module.sleep(wait)



def notify_slack(report_path: Path):
    """
    리포트 생성 완료를 슬랙으로 알린다.
    웹훅 URL이 설정 안 되어 있으면 콘솔에만 메시지를 출력한다.
    """
    webhook_url = os.getenv('SLACK_WEBHOOK_URL')
    message = f'📊 새 리포트가 생성되었습니다: {report_path}'

    if not webhook_url:
        print(f'[알림 생략] SLACK_WEBHOOK_URL 미설정. 메시지: {message}')
        return

    try:
        response = requests.post(webhook_url, json={'text': message}, timeout=5)
        if response.status_code == 200:
            print('Slack 알림 전송 완료')
        else:
            print(f'Slack 알림 실패: status={response.status_code}')
    except Exception as e:
        print(f'Slack 알림 중 오류: {e}')


if __name__ == '__main__':
    run_once_with_retry()   # run_once() 대신 이걸로 교체
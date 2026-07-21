# 📝 종합실습 3. 분석 자동화 · 리포트 생성

## 📌 실습 목표
설정만 바꾸면 리포트가 알아서 만들어지고, 정해진 시각에 자동으로 실행되는 시스템을 만든다. 진짜 주제는 자동화 자체가 아니라 "코드를 어떻게 나눌 것인가(관심사의 분리)".

## 📁 모듈 구성

| 파일 | 역할 |
|---|---|
| `config.py` | 불변 설정 (`frozen=True` dataclass) |
| `report.py` | 집계 + Jinja2 렌더링 + 알림 + 재시도 (실제 일을 하는 곳) |
| `run_scheduler.py` | 주기 실행 조율 (언제 부를지만 결정) |
| `templates/report.html` | HTML 템플릿 (디자인과 데이터 분리) |

## ✅ 구현 내용

### 1) config.py — 불변 설정
```python
@dataclass(frozen=True)
class Config:
    data_path: Path = BASE_DIR / 'sales_raw.csv'
    output_dir: Path = BASE_DIR / 'output'
    title: str = '일일 매출 리포트'
    top_n: int = 10

CONFIG = Config()
```
`frozen=True`로 실행 중 설정값이 몰래 바뀌는 버그를 원천 차단.

### 2) report.py — 순수 함수로 집계
```python
def aggregate(df: pd.DataFrame, top_n: int = 10) -> dict:
    """데이터 → 리포트에 넣을 값들. 파일은 안 건드림"""
    return {'kpi': {...}, 'by_category': [...]}
```
파일 입출력과 계산 로직을 분리 — `aggregate()`는 파일을 건드리지 않는 순수 함수.

### 3) Jinja2 템플릿 렌더링
```python
def render(data: dict, chart_html: str, cfg) -> Path:
    tpl = env.get_template('report.html')
    html = tpl.render(title=cfg.title, generated_at=..., chart_html=chart_html, **data)
    out = cfg.output_dir / f'report_{stamp}.html'   # 타임스탬프로 이력 보존
    out.write_text(html, encoding='utf-8')
    return out
```
HTML을 문자열로 조립하지 않고 템플릿 파일로 분리, 파일명에 타임스탬프를 넣어 이전 리포트가 덮어써지지 않도록 함.

### 4) run_scheduler.py — 세 실행 방식이 모두 같은 함수를 호출
```python
def main():
    if args.interval == 0:
        run_once_with_retry(); return
    while True:
        run_once_with_retry()
        time.sleep(args.interval)
```
`--interval` 옵션으로 1회 실행/반복 실행 선택. `Ctrl+C`로 중지.

## 🚀 확장 과제 3종

### ① Plotly 임베드
```python
def make_chart_html(df):
    fig = px.bar(chart_data, x='category', y='amount')
    return fig.to_html(full_html=False, include_plotlyjs='cdn')
```
카테고리별 매출 막대 차트를 HTML 조각으로 만들어 템플릿에 `{{ chart_html | safe }}`로 삽입 — 리포트 안에 인터랙티브 차트 포함.

### ② Slack 알림
```python
def notify_slack(report_path):
    webhook_url = os.getenv('SLACK_WEBHOOK_URL')
    if not webhook_url:
        print(f'[알림 생략] ...')
        return
    requests.post(webhook_url, json={'text': message}, timeout=5)
```
`.env`(`.gitignore` 처리)로 웹훅 URL 관리. URL 미설정 시에도 에러 없이 콘솔 출력으로 대체 — "만들어놓고 아무도 안 보는 리포트"를 막는 장치.

### ③ 실패 재시도 (지수 백오프)
```python
def run_once_with_retry(max_retries=3):
    for attempt in range(max_retries):
        try:
            run_once(); return
        except Exception as e:
            if attempt == max_retries - 1:
                print(f'[최종 실패] {e}'); return
            wait = 2 ** attempt
            time.sleep(wait)
```
실습3(비동기 수집)에서 만든 지수 백오프 패턴을 그대로 재사용 — 데이터 파일이 아직 준비 안 됐을 때 대응.

## ✅ 성공 판정 확인

- `python report.py` → 타임스탬프 붙은 HTML 리포트가 `output/`에 생성됨 ✅
- 리포트를 브라우저로 열면 KPI, 카테고리별 매출표, Plotly 차트가 렌더링됨 ✅
- `python run_scheduler.py --interval 60` → 60초마다 새 리포트 생성, `Ctrl+C`로 중지 확인 ✅
- 루프 방식(경량 loop)이 `run_once_with_retry()` 하나만 호출하도록 설계 — schedule/cron 방식도 동일 함수를 부르는 구조로 확장 가능 ✅

## 🔍 결과물 평가

**잘한 점**
- config·로직·실행을 세 파일로 완전히 분리해, 리포트 제목을 바꾸고 싶으면 `config.py`만, 집계 로직을 바꾸고 싶으면 `report.py`만 건드리면 되는 구조를 만든 점
- 실습 3의 재시도 패턴을 그대로 재사용해, "배운 것이 다시 돌아오는" 경험을 직접 함
- Slack 웹훅이 없는 상황도 에러 없이 처리되도록(콘솔 대체 출력) 방어적으로 설계한 점

**아쉬운 점 / 개선하고 싶은 점**
- `schedule` 라이브러리 버전과 실제 OS `cron` 등록은 구조적으로는 대응 가능하지만 실제로 만들어보진 않음 — 세 실행 방식이 진짜로 동일 결과를 내는지는 경량 루프 방식으로만 확인함
- Plotly 차트가 정적 이미지가 아니라 매번 새로 렌더링되는 방식이라, 리포트 파일 용량이 다소 커짐(CDN 방식으로 완화했으나 완전 오프라인 환경에서는 별도 고려 필요)

## 💡 배운 점
- `frozen=True` dataclass로 설정을 원천적으로 못 바꾸게 막는 것이, "설정이 실행 중 몰래 바뀌는" 버그를 코드 리뷰 없이도 방지하는 효과적인 장치라는 것을 체감
- 함수 정의 순서가 파일 안에서 중요하다는 것을 실수로 겪음 — `if __name__ == '__main__':` 실행부는 반드시 모든 함수 정의가 끝난 뒤(파일 맨 마지막)에 와야 함
- 세 가지 실행 방식(루프/schedule/cron)이 전부 `run_once()`라는 단일 진입점만 호출하도록 설계하면, "어디서 실행하든 결과가 동일하다"는 일관성을 구조적으로 보장할 수 있다는 설계 원칙을 익힘

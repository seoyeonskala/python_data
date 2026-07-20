import random
import asyncio
import time
from datetime import datetime
from collections import Counter

from models import Event
from pydantic import ValidationError


# ── STEP 0: 이벤트 생성기 ──
async def event_stream():
    """실제 서비스처럼 이벤트가 끊임없이 들어온다고 가정하는 비동기 제너레이터"""
    event_id = 0
    while True:
        event_id += 1
        yield {
            'id': event_id,
            'user_id': random.randint(1, 100),
            'amount': round(random.uniform(-10, 5000), 2),
            'category': random.choice(['food', 'FOOD', ' Drink ', 'electronics']),
            'timestamp': datetime.now().isoformat(),
        }
        await asyncio.sleep(0.05)


# ── STEP 2: 검증하며 소비 ── 
async def consume_validated(stream):
    """스트림을 순회하며 검증하고, valid/invalid를 나눠서 yield"""
    async for raw_event in stream:
        try:
            event = Event(**raw_event)
            yield ('valid', event)
        except ValidationError as e:
            yield ('invalid', {'data': raw_event, 'errors': e.errors()})


# ── STEP 3: 윈도우 집계 ──
async def windowed_aggregate(stream, window_sec=5):
    """window_sec 초마다 그동안 쌓인 걸 집계해서 리포트"""
    window_start = time.perf_counter()
    total = 0
    valid_count = 0
    invalid_count = 0
    by_category = Counter()

    async for kind, item in stream:
        total += 1
        if kind == 'valid':
            valid_count += 1
            by_category[item.category] += 1
        else:
            invalid_count += 1

        if time.perf_counter() - window_start >= window_sec:
            print(f'\n=== 지난 {window_sec}초 리포트 ===')
            print(f'전체 {total}건 (유효 {valid_count} / 오염 {invalid_count})')
            print(f'카테고리별: {dict(by_category)}')

            window_start = time.perf_counter()
            total = valid_count = invalid_count = 0
            by_category = Counter()


# ── STEP 4: 전체 연결 ──
async def main():
    stream = event_stream()
    validated = consume_validated(stream)
    await windowed_aggregate(validated, window_sec=5)


if __name__ == '__main__':
    asyncio.run(main())
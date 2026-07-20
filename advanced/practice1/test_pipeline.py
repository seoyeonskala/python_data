import pytest
from models import Event
from pydantic import ValidationError
from pipeline import consume_validated


# ── models.py 테스트 ──

def test_카테고리_소문자화():
    event = Event(id=1, user_id=1, amount=100, category=' FOOD ', timestamp='2024-01-01')
    assert event.category == 'food'


def test_음수_amount_거부():
    with pytest.raises(ValidationError):
        Event(id=1, user_id=1, amount=-50, category='food', timestamp='2024-01-01')


# ── pipeline.py의 consume_validated 테스트 ──

async def fake_stream(events):
    """실제 event_stream() 대신, 테스트용으로 정해진 이벤트 목록만 순회하는 가짜 스트림"""
    for e in events:
        yield e


@pytest.mark.asyncio
async def test_유효_이벤트_분리():
    events = [
        {'id': 1, 'user_id': 1, 'amount': 100, 'category': 'food', 'timestamp': '2024-01-01'},
    ]
    results = []
    async for kind, item in consume_validated(fake_stream(events)):
        results.append(kind)

    assert results == ['valid']


@pytest.mark.asyncio
async def test_오염_이벤트_분리():
    events = [
        {'id': 1, 'user_id': 1, 'amount': -100, 'category': 'food', 'timestamp': '2024-01-01'},  # amount 음수
    ]
    results = []
    async for kind, item in consume_validated(fake_stream(events)):
        results.append(kind)

    assert results == ['invalid']


@pytest.mark.asyncio
async def test_유효_오염_혼합_건수_일치():
    events = [
        {'id': 1, 'user_id': 1, 'amount': 100, 'category': 'food', 'timestamp': '2024-01-01'},   # valid
        {'id': 2, 'user_id': 1, 'amount': -50, 'category': 'food', 'timestamp': '2024-01-01'},   # invalid
        {'id': 3, 'user_id': 1, 'amount': 200, 'category': 'drink', 'timestamp': '2024-01-01'},  # valid
    ]
    valid_count = 0
    invalid_count = 0

    async for kind, item in consume_validated(fake_stream(events)):
        if kind == 'valid':
            valid_count += 1
        else:
            invalid_count += 1

    assert valid_count == 2
    assert invalid_count == 1
    assert valid_count + invalid_count == len(events)  # 하나도 안 새는지
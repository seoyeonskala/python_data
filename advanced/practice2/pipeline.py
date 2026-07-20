import asyncio
import random
import time
from metrics import Metrics

MAX_CONCURRENT = 10
sem = asyncio.Semaphore(MAX_CONCURRENT)


async def fetch_with_metrics(item_id: int, metrics: Metrics, max_retries=3, timeout_sec=3.0):
    """실습3의 재시도/타임아웃 로직 + 성공/실패를 metrics에 기록"""
    start = time.perf_counter()

    for attempt in range(max_retries):
        try:
            async with sem:
                async with asyncio.timeout(timeout_sec):
                    await asyncio.sleep(random.uniform(0.05, 0.15))  # 가짜 지연

                    # 테스트용: id가 7의 배수면 항상 실패 (재현 가능하게)
                    if item_id % 7 == 0:
                        raise ConnectionError("연결 실패 (테스트)")

                    latency = time.perf_counter() - start
                    metrics.record_success(latency)
                    return {'id': item_id, 'ok': True}

        except TimeoutError:
            if attempt == max_retries - 1:
                latency = time.perf_counter() - start
                metrics.record_failure(latency, 'timeout')
                return {'id': item_id, 'ok': False, 'reason': 'timeout'}
            await asyncio.sleep(2 ** attempt)

        except Exception as e:
            if attempt == max_retries - 1:
                latency = time.perf_counter() - start
                metrics.record_failure(latency, type(e).__name__)
                return {'id': item_id, 'ok': False, 'error': str(e)}
            await asyncio.sleep(2 ** attempt)


async def main():
    metrics = Metrics()
    tasks = [fetch_with_metrics(i, metrics) for i in range(100)]
    await asyncio.gather(*tasks)

    print("\n=== 관찰 가능성 리포트 ===")
    for k, v in metrics.summary().items():
        print(f'{k}: {v}')


if __name__ == '__main__':
    asyncio.run(main())
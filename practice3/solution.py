import time
import asyncio
import random
import json

MAX_CONCURRENT = 10
sem = asyncio.Semaphore(MAX_CONCURRENT)


async def fetch_retry(item_id, max_retries=3, timeout_sec=3.0):
    """
    세마포어로 동시 실행 수를 제한하고, 각 시도마다 타임아웃을 걸며,
    실패 시 지수 백오프(1→2→4초)로 재시도하는 요청 함수.
    """
    for attempt in range(max_retries):
        try:
            async with sem:
                async with asyncio.timeout(timeout_sec):

                    # ── 테스트 케이스 1: 타임아웃 테스트 ──
                    # id==3만 timeout_sec(3초)보다 오래 걸리게 해서 타임아웃 유도
                    if item_id == 3:
                        await asyncio.sleep(5.0)
                    else:
                        await asyncio.sleep(0.1)

                    # ── 테스트 케이스 2: 랜덤 30% 실패 ──
                    # if random.random() < 0.3:
                    #     raise ConnectionError(f"{item_id} 요청 실패 (테스트)")

                    # ── 테스트 케이스 3: 특정 id 고정 실패 (재시도해도 항상 실패) ──
                    # if item_id % 5 == 0:
                    #     raise ConnectionError(f"{item_id} 요청 실패 (테스트)")

                    return {'id': item_id, 'ok': True}
        except TimeoutError:
            if attempt == max_retries - 1:
                return {'id': item_id, 'ok': False, 'reason': 'timeout'}
            wait = 2 ** attempt
            print(f'{item_id} 타임아웃, {wait}초 후 재시도')
            await asyncio.sleep(wait)
        except Exception as e:
            if attempt == max_retries - 1:
                return {'id': item_id, 'ok': False, 'error': str(e)}
            wait = 2 ** attempt
            print(f'{item_id} 실패({e}), {wait}초 후 재시도')
            await asyncio.sleep(wait)


def save_dead_letters(fail_list, filepath='dead_letter.json'):
    """
    재시도까지 모두 실패한 항목들을 dead_letter.json에 저장한다.
    """
    if not fail_list:
        print("dead-letter 없음 (모두 성공)")
        return

    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            existing = json.load(f)
    except FileNotFoundError:
        existing = []

    existing.extend(fail_list)

    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(existing, f, ensure_ascii=False, indent=2)

    print(f"dead-letter {len(fail_list)}건을 {filepath}에 저장했습니다. (누적 {len(existing)}건)")


async def main():
    tasks = [fetch_retry(i) for i in range(60)]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    ok = [r for r in results if r.get('ok')]
    fail = [r for r in results if not r.get('ok')]

    print(f'성공 {len(ok)}건 / 실패 {len(fail)}건')

    save_dead_letters(fail)


start = time.perf_counter()
asyncio.run(main())
print(f'세마포어: {time.perf_counter() - start:.2f}초')
from collections import Counter, defaultdict
from functools import reduce
import tracemalloc

tracemalloc.start()

import csv
def read_logs(path):
    #한줄씩 읽어 dict로 흘리는 제너레이터
    with open(path, newline='', encoding='utf-8') as f:
        lines = f.readlines()  # 여기서 파일 전체가 한 번에 메모리에 올라감

    header = lines[0].strip().split(',')
    rows = []
    for line in lines[1:]:
        values = line.strip().split(',')
        row = dict(zip(header, values))
        rows.append(row)
    return rows

total = 0
by_status = Counter()
by_path = Counter()
by_hour = Counter()
by_ip = Counter()

for row in read_logs('skala/day_0720/python_data_0720_Day1/practice1/web_logs.csv'):
    total += 1
    by_status[row['status']]+=1
    by_path[row['path']]+=1
    by_ip[row['ip']]+=1
    hour = row['timestamp'][11:13]
    by_hour[hour]+=1

err_5xx = sum(c for s, c in by_status.items() if str(s).startswith('5'))
ratio = err_5xx / total * 100

def fold(acc, row):
    acc['total'] += 1
    acc['status'][row['status']] += 1
    return acc

init = {'total': 0, 'status': Counter()}
result = reduce(fold, read_logs('skala/day_0720/python_data_0720_Day1/practice1/web_logs.csv'), init)

print('=' * 40)
print(f'총 요청 수: {total:,}')
print(f'5xx 오류율: {ratio:.1f}%')
print('-- 인기경로 TOP5 --')
for path, cnt in by_path.most_common(5):
    print(f' {path:<20} {cnt:>7,}')
print('-- 접속 상위 IP TOP 5 --')
for ip, cnt in by_ip.most_common(5):
    print(f' {ip:<20} {cnt:>7,}')

current, peack = tracemalloc.get_traced_memory()
print(f'최대 메모리: {peack / 1024 / 1024:.2f} MB')
tracemalloc.stop()
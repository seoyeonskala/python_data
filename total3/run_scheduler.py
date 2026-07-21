import argparse
import time
from report import run_once


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--interval', type=int, default=0,
                     help='초 단위 반복. 0이면 1회만 실행')
    args = ap.parse_args()

    if args.interval == 0:
        run_once()
        return

    while True:
        run_once()
        time.sleep(args.interval)


if __name__ == '__main__':
    main()
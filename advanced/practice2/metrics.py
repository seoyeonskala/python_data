import time
from dataclasses import dataclass, field


@dataclass
class Metrics:
    """요청 성공/실패와 소요 시간을 누적 기록하는 순수 데이터 클래스"""
    latencies: list[float] = field(default_factory=list)
    success_count: int = 0
    fail_reasons: dict[str, int] = field(default_factory=dict)

    def record_success(self, latency: float):
        self.success_count += 1
        self.latencies.append(latency)

    def record_failure(self, latency: float, reason: str):
        self.fail_reasons[reason] = self.fail_reasons.get(reason, 0) + 1
        self.latencies.append(latency)

    @property
    def total_count(self) -> int:
        return self.success_count + sum(self.fail_reasons.values())

    @property
    def fail_count(self) -> int:
        return sum(self.fail_reasons.values())

    def percentile(self, p: float) -> float:
        """p=0.5 → 중앙값(p50), p=0.99 → p99"""
        if not self.latencies:
            return 0.0
        sorted_lat = sorted(self.latencies)
        idx = int(len(sorted_lat) * p)
        idx = min(idx, len(sorted_lat) - 1)  # 범위 벗어남 방지
        return sorted_lat[idx]

    def summary(self) -> dict:
        return {
            'total': self.total_count,
            'success': self.success_count,
            'fail': self.fail_count,
            'success_rate': round(self.success_count / self.total_count, 3) if self.total_count else 0,
            'fail_reasons': self.fail_reasons,
            'p50_latency_ms': round(self.percentile(0.5) * 1000, 1),
            'p99_latency_ms': round(self.percentile(0.99) * 1000, 1),
        }
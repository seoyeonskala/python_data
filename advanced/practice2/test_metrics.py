from metrics import Metrics


def test_성공_기록():
    m = Metrics()
    m.record_success(0.1)
    m.record_success(0.2)
    assert m.success_count == 2
    assert m.fail_count == 0


def test_실패_사유별_집계():
    m = Metrics()
    m.record_failure(0.1, 'timeout')
    m.record_failure(0.2, 'timeout')
    m.record_failure(0.15, 'ConnectionError')
    assert m.fail_reasons == {'timeout': 2, 'ConnectionError': 1}


def test_전체_건수_일치():
    m = Metrics()
    m.record_success(0.1)
    m.record_failure(0.2, 'timeout')
    m.record_failure(0.1, 'timeout')
    assert m.total_count == 3
    assert m.success_count + m.fail_count == m.total_count


def test_percentile_계산():
    m = Metrics()
    for lat in [0.1, 0.2, 0.3, 0.4, 0.5]:
        m.record_success(lat)
    assert m.percentile(0.5) == 0.3  # 5개 중 중앙값


def test_summary_성공률():
    m = Metrics()
    m.record_success(0.1)
    m.record_success(0.1)
    m.record_failure(0.1, 'timeout')
    summary = m.summary()
    assert summary['success_rate'] == round(2/3, 3)
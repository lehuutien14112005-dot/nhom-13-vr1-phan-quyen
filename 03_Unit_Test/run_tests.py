"""Chạy unittest, xuất kết quả thật và tạo báo cáo."""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import platform
import sys
import time
import unittest

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT.parent / '02_Source_Code'
if SOURCE.is_dir():
    sys.path.insert(0, str(SOURCE))


class RecordedResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.records = []

    def record(self, test, status, detail=''):
        self.records.append({'test': test.id(), 'description': test.shortDescription() or '',
                             'status': status, 'detail': detail})

    def addSuccess(self, test):
        self.record(test, 'PASS')
        super().addSuccess(test)

    def addFailure(self, test, err):
        self.record(test, 'FAIL', self._exc_info_to_string(err, test))
        super().addFailure(test, err)

    def addError(self, test, err):
        self.record(test, 'ERROR', self._exc_info_to_string(err, test))
        super().addError(test, err)

    def addSkip(self, test, reason):
        self.record(test, 'SKIP', reason)
        super().addSkip(test, reason)

    def addSubTest(self, test, subtest, err):
        if err is not None:
            status = 'FAIL' if issubclass(err[0], test.failureException) else 'ERROR'
            self.record(test, status, self._exc_info_to_string(err, test))
        super().addSubTest(test, subtest, err)


class Tee:
    def __init__(self, file):
        self.file = file

    def write(self, text):
        sys.stdout.write(text)
        self.file.write(text)

    def flush(self):
        sys.stdout.flush()
        self.file.flush()


def main():
    output = ROOT / 'results'
    output.mkdir(exist_ok=True)
    suite = unittest.defaultTestLoader.discover(str(ROOT / 'tests'), top_level_dir=str(ROOT))
    started = time.perf_counter()
    with (output / 'test_results.txt').open('w', encoding='utf-8') as file:
        result = unittest.TextTestRunner(stream=Tee(file), verbosity=2, resultclass=RecordedResult).run(suite)
    payload = {
        'generated_at': datetime.now(timezone(timedelta(hours=7))).isoformat(),
        'python': platform.python_version(), 'platform': platform.platform(),
        'command': 'python3 run_tests.py', 'total': result.testsRun,
        'failures': len(result.failures), 'errors': len(result.errors),
        'skipped': len(result.skipped), 'successful': result.wasSuccessful(),
        'duration_seconds': round(time.perf_counter() - started, 3), 'cases': result.records,
    }
    (output / 'test_results.json').write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')
    from make_report import build_report
    build_report(payload)
    return 0 if result.wasSuccessful() else 1


if __name__ == '__main__':
    sys.exit(main())

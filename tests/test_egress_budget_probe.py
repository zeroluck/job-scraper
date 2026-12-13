import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, Mock

SPEC = importlib.util.spec_from_file_location('probe', Path(__file__).resolve().parents[1] / 'scripts/egress_budget_probe.py')
probe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)


class ProbeTest(unittest.TestCase):
    def test_crossover_equal_time_and_request_budget(self):
        schedules = [probe.crossover_schedule(worker) for worker in (0, 1)]
        self.assertEqual(sum(u['send'] for s in schedules for u in s), 18)
        for schedule in schedules:
            self.assertEqual(sum(u['send'] for u in schedule), 9)
            self.assertEqual(sum(u['arm'] == 'serial' for u in schedule), 6)
            self.assertEqual(sum(u['arm'] == 'parallel' for u in schedule), 6)
            self.assertTrue(all(0 <= u['page'] * 25 < 250 for u in schedule))
        for slot in range(12):
            expected = 1 if slot % 2 == 0 else 2
            self.assertEqual(sum(s[slot]['send'] for s in schedules), expected)

    def run_probe(self, statuses, challenge=None):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / 'egress-probe'
            output.mkdir()
            (output / 'ready.json').write_text(json.dumps({'ip': '8.8.8.8'}))
            peer = {'registered_at': probe.now(), 'ip': '8.8.8.8'}
            responses = []
            for status in statuses:
                responses.append(Mock(status_code=status, headers={}, content=b'body',
                                      text='<div data-entity-urn="urn:li:jobPosting:123"></div>'))
            session = Mock()
            session.get.side_effect = responses
            with patch.dict(os.environ, {'RUNNER_TEMP': temp, 'GITHUB_RUN_ATTEMPT': '1', 'GITHUB_RUN_ID': 'test', 'GITHUB_SHA': 'abc'}), \
                 patch('sys.argv', ['probe', 'run', '--workers', '1', '--worker', '0', '--attempts', '2']), \
                 patch.object(probe, 'peers', return_value=[peer]), \
                 patch.object(probe, 'diagnostic', return_value={}), \
                 patch.object(probe, 'public_ip', return_value='8.8.8.8'), \
                 patch.object(probe, 'classifier', return_value=lambda _: challenge), \
                 patch.object(probe.time, 'sleep'), \
                 patch.object(probe.requests, 'Session', return_value=session):
                error = None
                try:
                    probe.main()
                except RuntimeError as exc:
                    error = str(exc)
            return json.loads((output / 'result.json').read_text()), session.get.call_count, error

    def test_attempt_cap_and_valid_yield(self):
        receipt, calls, error = self.run_probe([200, 200])
        self.assertIsNone(error)
        self.assertEqual(calls, 2)
        self.assertEqual(receipt['stop'], 'attempt_cap')
        self.assertEqual(receipt['records'][0]['job_ids'], ['urn:li:jobPosting:123'])

    def test_429_stops_without_retry(self):
        receipt, calls, error = self.run_probe([429, 200])
        self.assertIsNone(error)
        self.assertEqual(calls, 1)
        self.assertEqual(receipt['stop'], '429')

    def test_challenge_fails_for_matrix_cancellation(self):
        receipt, calls, error = self.run_probe([403, 200], challenge='http_status=403')
        self.assertEqual(calls, 1)
        self.assertIn('denial/challenge', error)
        self.assertEqual(receipt['records'][0]['challenge'], 'http_status=403')


if __name__ == '__main__':
    unittest.main()

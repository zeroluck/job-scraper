"""Summarize downloaded crossover receipts; never contacts a service."""
import argparse
from datetime import datetime
import json
from pathlib import Path


def summarize(receipts):
    if len(receipts) != 2 or {r['worker'] for r in receipts} != {0, 1}:
        raise ValueError('Exactly one receipt per worker is required')
    if any(r['design'] != 'crossover' for r in receipts):
        raise ValueError('Only crossover receipts can be compared')
    for key in ('run_id', 'sha', 'planned_start', 'planned_arm_seconds'):
        if receipts[0][key] != receipts[1][key]:
            raise ValueError(f'Mismatched receipt {key}')
    if len({r['ip'] for r in receipts}) != 2:
        raise ValueError('Two distinct observed IPs required')
    arms = {}
    for arm in ('serial', 'parallel'):
        records = [record for receipt in receipts for record in receipt['records'] if record['arm'] == arm]
        scheduled = sum(unit['send'] for receipt in receipts for unit in receipt['schedule'] if unit['arm'] == arm)
        seconds = receipts[0]['planned_arm_seconds'][arm]
        valid = [record for record in records if record.get('status') == 200 and record.get('valid_cards', 0) > 0]
        ids = {job for record in valid for job in record['job_ids']}
        arms[arm] = {
            'planned_window_seconds': seconds, 'scheduled_attempts': scheduled,
            'physical_attempts': len(records), 'unattempted_slots': scheduled - len(records),
            'http_200': sum(r.get('status') == 200 for r in records),
            'http_429': sum(r.get('status') == 429 for r in records),
            'valid_responses': len(valid), 'card_observations': sum(r['valid_cards'] for r in valid),
            'distinct_job_ids': len(ids), 'valid_responses_per_minute': len(valid) / (seconds / 60),
            'card_observations_per_minute': sum(r['valid_cards'] for r in valid) / (seconds / 60),
            'timing': [{'slot': r['slot'], 'delay_seconds': datetime.fromisoformat(r['started_at']).timestamp() - r['scheduled_at']} for r in records],
        }
    denominator = arms['serial']['valid_responses_per_minute']
    return {'run_id': receipts[0]['run_id'], 'arms': arms,
            'parallel_over_serial_valid_response_rate': arms['parallel']['valid_responses_per_minute'] / denominator if denominator else None,
            'workers': [{'worker': r['worker'], 'ip': r['ip'], 'stop': r.get('stop'), 'error': r.get('error')} for r in receipts],
            'interpretation': 'Fixed-window yield under first-429 stop policy; no full-day or canonical throughput extrapolation.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('receipts', nargs=2, type=Path)
    args = parser.parse_args()
    print(json.dumps(summarize([json.loads(path.read_text()) for path in args.receipts]), indent=2))

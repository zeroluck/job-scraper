"""Isolated, bounded egress experiment. No ingestion or database writes."""
import argparse
import ast
from datetime import datetime, timezone
import hashlib
import io
import ipaddress
import json
import os
from pathlib import Path
import subprocess
import time
import zipfile

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]


def now():
    return datetime.now(timezone.utc).isoformat()


def public_ip():
    with requests.Session() as session:
        session.trust_env = False
        session.verify = os.environ.get('REQUESTS_CA_BUNDLE', True)
        response = session.get('https://api.ipify.org', timeout=15)
    response.raise_for_status()
    address = ipaddress.ip_address(response.text.strip())
    if not address.is_global:
        raise RuntimeError('Nonpublic egress address')
    return str(address)


def diagnostic():
    response = requests.post(
        os.environ['JOB_DATA_API_URL'].rstrip('/') + '/rest/v1/rpc/linkedin_publication_diagnostics',
        headers={'Authorization': 'Bearer ' + os.environ['JOB_DATA_API_TOKEN'],
                 'apikey': os.environ['JOB_DATA_API_TOKEN']},
        json={'p_cycle_id': None}, timeout=30, allow_redirects=False)
    response.raise_for_status()
    result = response.json()
    if isinstance(result, list):
        result = result[0]
    policy = result['source_policy']
    if policy['circuit_state'] != 'closed':
        raise RuntimeError('Source circuit is not closed')
    for key in ('cooldown_until', 'next_allowed_at'):
        value = policy.get(key)
        if value and value not in ('-infinity', 'infinity'):
            delay = (datetime.fromisoformat(value.replace('Z', '+00:00')) - datetime.now(timezone.utc)).total_seconds()
            if delay > 0:
                raise RuntimeError(f'Source {key} active: {delay:.1f}s')
    return result


def classifier():
    namespace = {'BeautifulSoup': BeautifulSoup, 'Any': object, 'urlparse': __import__('urllib.parse', fromlist=['urlparse']).urlparse}
    tree = ast.parse((ROOT / 'linkedin_source_policy.py').read_text())
    node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'linkedin_challenge_evidence')
    exec(compile(ast.Module(body=[node], type_ignores=[]), '<original-challenge-classifier>', 'exec'), namespace)
    return namespace['linkedin_challenge_evidence']


def peers(count, deadline):
    repo = os.environ['GITHUB_REPOSITORY']
    run = os.environ['GITHUB_RUN_ID']
    while time.monotonic() < deadline:
        artifacts = json.loads(subprocess.check_output(['gh', 'api', f'repos/{repo}/actions/runs/{run}/artifacts'], text=True))['artifacts']
        ready = [a for a in artifacts if a['name'].startswith('egress-ready-')]
        if len(ready) == count:
            result = []
            for artifact in ready:
                data = subprocess.check_output(['gh', 'api', f"repos/{repo}/actions/artifacts/{artifact['id']}/zip"])
                with zipfile.ZipFile(io.BytesIO(data)) as archive:
                    result.append(json.loads(archive.read('ready.json')))
            if len({r['ip'] for r in result}) != count:
                raise RuntimeError('Runner IPs are not distinct; experiment is inconclusive')
            return result
        time.sleep(5)
    raise RuntimeError('Peer registration timed out')


def crossover_schedule(worker):
    """Equal six-minute arms on the same IP pair: shared-rate vs independent-rate.

    Serial slots alternate IP ownership. This is a shared aggregate-rate control,
    not a claim that one fixed IP sustains the serial rate.
    """
    return [
        {'slot': slot, 'arm': 'serial' if slot % 2 == 0 else 'parallel',
         'page': (slot * 2 + worker) % 10,
         'send': slot % 2 == 1 or (slot // 2) % 2 == worker}
        for slot in range(12)
    ]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('phase', choices=['register', 'run'])
    parser.add_argument('--workers', type=int, choices=[1, 2], required=True)
    parser.add_argument('--worker', type=int, choices=[0, 1], required=True)
    parser.add_argument('--attempts', type=int, choices=[2, 10], default=10)
    parser.add_argument('--design', choices=['simple', 'crossover'], default='simple')
    args = parser.parse_args()
    output = Path(os.environ['RUNNER_TEMP']) / 'egress-probe'
    output.mkdir(exist_ok=True)
    if args.worker >= args.workers:
        raise RuntimeError('Invalid worker index')
    if args.design == 'crossover' and (args.workers != 2 or args.attempts != 10):
        raise RuntimeError('Crossover requires exactly two workers and the ten-attempt ceiling')
    if os.environ.get('GITHUB_RUN_ATTEMPT') != '1':
        raise RuntimeError('Reruns are forbidden; use a newly authorized experiment')
    if args.phase == 'register':
        baseline = diagnostic()
        ready = {'ip': public_ip(), 'worker': args.worker, 'registered_at': now(),
                 'run_id': os.environ['GITHUB_RUN_ID'], 'sha': os.environ['GITHUB_SHA'],
                 'baseline': {key: baseline.get(key) for key in ('source_policy', 'coverage_debt_count', 'requirement_count', 'distinct_task_count')}}
        (output / 'ready.json').write_text(json.dumps(ready, indent=2))
        return
    ready = json.loads((output / 'ready.json').read_text())
    deadline = time.monotonic() + 900
    registered = peers(args.workers, time.monotonic() + 180)
    # Both runners derive the same start from the last registration, allowing
    # artifact upload and download without a mutable external coordination store.
    start = max(datetime.fromisoformat(r['registered_at']).timestamp() for r in registered) + 90
    if time.time() > start + 10:
        raise RuntimeError('Missed synchronized start; no source requests sent')
    challenge = classifier()
    session = requests.Session()
    session.trust_env = False
    # Preserve the configured CA for the public source if present.
    session.verify = os.environ.get('REQUESTS_CA_BUNDLE', True)
    records = []
    schedule = crossover_schedule(args.worker) if args.design == 'crossover' else [
        {'slot': index, 'arm': 'simple', 'send': True} for index in range(args.attempts)]
    receipt = {'worker': args.worker, 'workers': args.workers, 'ip': ready['ip'],
               'run_id': os.environ['GITHUB_RUN_ID'], 'sha': os.environ['GITHUB_SHA'],
               'planned_start': start, 'interval_seconds': 60, 'records': records,
               'design': args.design, 'schedule': schedule,
               'planned_arm_seconds': {'serial': 360, 'parallel': 360} if args.design == 'crossover' else None}
    path = output / 'result.json'
    last_source_start = None
    try:
        for index, unit in enumerate(schedule):
            if not unit['send']:
                continue
            due = start + index * 60
            time.sleep(max(0, due - time.time()))
            if time.monotonic() + 35 >= deadline:
                raise RuntimeError('Experiment runtime ceiling')
            diagnostic()  # Respect fresh production circuit/cooldown without mutating it.
            if public_ip() != ready['ip']:
                raise RuntimeError('Egress identity changed')
            if last_source_start is not None:
                time.sleep(max(0, last_source_start + 60 - time.monotonic()))
            # Crossover offsets stay below the known historical offset-250
            # boundary. Some repeat: this measures transport yield, not inventory.
            page = unit.get('page', index * args.workers + args.worker)
            record = {'index': index, 'page': page, 'started_at': now(), 'arm': unit['arm'],
                      'slot': unit['slot'], 'scheduled_at': due}
            records.append(record)
            path.write_text(json.dumps(receipt, indent=2))
            before = time.monotonic()
            last_source_start = before
            # Remove guest-cookie history as a changing between-arm variable.
            session.cookies.clear()
            try:
                response = session.get(
                    'https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search',
                    params={'keywords': 'software engineer', 'location': 'United States',
                            'f_TPR': 'r86400', 'start': page * 25},
                    headers={'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'},
                    timeout=25, allow_redirects=False)
            except requests.RequestException as exc:
                record.update(error=type(exc).__name__, elapsed=time.monotonic() - before)
                receipt['stop'] = 'transport_error'
                break
            record.update(status=response.status_code, elapsed=time.monotonic() - before,
                          headers={k: v for k, v in response.headers.items() if k.lower() in
                                   {'retry-after', 'date', 'server', 'x-li-uuid', 'x-li-fabric', 'content-type'}},
                          body_sha256=hashlib.sha256(response.content).hexdigest())
            evidence = challenge(response)
            if evidence:
                record['challenge'] = evidence
                raise RuntimeError('Source denial/challenge; fail-fast stops sibling')
            if response.status_code == 429:
                receipt['stop'] = '429'
                break
            if response.status_code != 200:
                receipt['stop'] = 'non_200'
                break
            soup = BeautifulSoup(response.text, 'html.parser')
            ids = sorted({n.get('data-entity-urn') for n in soup.select('[data-entity-urn]') if n.get('data-entity-urn', '').startswith('urn:li:jobPosting:')})
            record.update(job_ids=ids, valid_cards=len(ids))
            if not ids:
                receipt['stop'] = 'no_valid_cards'
                break
        else:
            receipt['stop'] = 'attempt_cap'
    except Exception as exc:
        receipt['error'] = str(exc)
        raise
    finally:
        receipt['finished_at'] = now()
        path.write_text(json.dumps(receipt, indent=2))
        print(json.dumps({'worker': args.worker, 'statuses': [r.get('status') for r in records],
                          'stop': receipt.get('stop'), 'error': receipt.get('error')}))


if __name__ == '__main__':
    main()

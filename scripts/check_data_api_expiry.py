"""Report credential lifetime without printing a bearer or other claims.

This is an expiry diagnostic, not signature verification or authorization.
Actual PostgREST requests remain responsible for authenticating the credential.
"""
import base64
import binascii
from datetime import datetime, timezone
import json
import os


def expiry_status(token, now=None):
    now = now or datetime.now(timezone.utc)
    try:
        parts = token.split('.')
        if len(parts) != 3 or len(parts[1]) > 16384:
            raise ValueError()
        payload = json.loads(base64.urlsafe_b64decode(parts[1] + '=' * (-len(parts[1]) % 4)))
        expiry = payload['exp']
        if type(expiry) not in (int, float):
            raise ValueError()
        expires_at = datetime.fromtimestamp(expiry, timezone.utc)
    except (ValueError, KeyError, TypeError, OverflowError, OSError, binascii.Error):
        raise ValueError('Data API credential has no usable expiry; credential contents suppressed') from None
    remaining = (expires_at - now).total_seconds()
    return {
        'expires_at': expires_at.isoformat(),
        'remaining_seconds': int(remaining),
        'status': 'expired' if remaining <= 0 else 'renew_soon' if remaining < 7 * 86400 else 'valid_lifetime',
    }


def main():
    try:
        result = expiry_status(os.environ.get('JOB_DATA_API_TOKEN', ''))
    except ValueError as error:
        print(f'::error::{error}')
        return 1
    print('Data API credential lifetime: ' + json.dumps(result))
    if result['status'] in {'expired', 'renew_soon'}:
        level = 'error' if result['status'] == 'expired' else 'warning'
        print(f"::{level}::Native job_runner credential {result['status']}; expiry={result['expires_at']}; renew JOB_DATA_API_TOKEN through the approved signer and verify SDK access")
    return int(result['status'] == 'expired')


if __name__ == '__main__':
    raise SystemExit(main())

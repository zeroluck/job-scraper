import base64
from datetime import datetime, timedelta, timezone
import json

import pytest

from scripts.check_data_api_expiry import expiry_status, main


def token(payload):
    return 'header.' + base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip('=') + '.signature'


@pytest.mark.parametrize('days,status', [(-1,'expired'),(1,'renew_soon'),(30,'valid_lifetime')])
def test_expiry_diagnostic_reports_no_secret_or_unrelated_claims(days,status):
    now=datetime(2026,12,5,tzinfo=timezone.utc)
    result=expiry_status(token({'exp':(now+timedelta(days=days)).timestamp(),'private':'never-print'}),now)
    assert result['status']==status
    assert 'never-print' not in json.dumps(result)


def test_expired_runner_fails_before_worker_and_suppresses_bearer(monkeypatch,capsys):
    value=token({'exp':1,'private':'never-print'})
    monkeypatch.setenv('JOB_DATA_API_TOKEN',value)
    assert main()==1
    output=capsys.readouterr().out
    assert 'expired' in output and 'JOB_DATA_API_TOKEN' in output
    assert value not in output and 'never-print' not in output


@pytest.mark.parametrize('payload',[{}, {'exp':True}, {'exp':'tomorrow'}])
def test_invalid_expiry_is_fail_closed(payload):
    with pytest.raises(ValueError,match='contents suppressed'):
        expiry_status(token(payload))

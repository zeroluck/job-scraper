from scripts.linkedin_execution_receipt import receipt


def test_receipt_does_not_include_credentials_or_infer_failure_from_outcome():
    env={'GITHUB_RUN_ID':'123','GITHUB_SHA':'a'*40,'JOB_DATA_API_TOKEN':'never-export',
         'EXECUTION_CYCLE_ID':'74','EXECUTION_SEQUENCE':'74','EXECUTION_OUTCOME':'rate_limited',
         'EXECUTION_STEP_OUTCOME':'failure'}
    result=receipt(env)
    assert result['source_retry_exhausted'] is False
    assert 'never-export' not in str(result)
    env['EXECUTION_RETRY_EXHAUSTED']='true'
    assert receipt(env)['source_retry_exhausted'] is True

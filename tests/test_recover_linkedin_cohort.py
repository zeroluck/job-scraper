"""Exact-cycle bounded continuation decisions; no live calls."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone

import pytest
import json
import subprocess
import os
import io
import zipfile
from types import SimpleNamespace

from scripts.recover_linkedin_cohort import decision, RecoveryBlocked
from scripts import recover_linkedin_cohort as recovery


def state():
    return {"configuration_revision":10,"eligible_total":637,
        "selected":{"cycle_id":70,"discovery_sequence":70,"search_status":"sealed"},
        "page_count":332,"diagnostic":{"search_status":"sealed","actionable_tasks":637,"leased_tasks":0,"requirement_count":1068,
            "classification":{"pending":0,"processing":0,"failed":0},
            "source_policy":{"circuit_state":"closed","cooldown_until":"-infinity"}}}


def test_recovery_waits_for_shared_cooldown_instead_of_spending_workflow_budget():
    now=datetime.now(timezone.utc)
    snapshot=state()
    snapshot["diagnostic"]["source_policy"]["cooldown_until"]=(now+timedelta(minutes=30)).isoformat()
    assert decision(snapshot,70,70,10,now)==("wait",60)
    snapshot["diagnostic"]["classification"]["pending"]=5
    assert decision(snapshot,70,70,10,now)==("classify",0)


def test_empty_ready_queue_is_not_completion_when_future_retries_remain():
    snapshot=state()
    snapshot["diagnostic"]["actionable_tasks"]=0
    assert decision(snapshot,70,70,10,datetime.now(timezone.utc))==("wait",30)
    snapshot["eligible_total"]=0
    with pytest.raises(RecoveryBlocked,match="unsatisfied requirements"):
        decision(snapshot,70,70,10,datetime.now(timezone.utc))
    snapshot["diagnostic"]["requirement_count"]=0
    snapshot["selected"]=None
    assert decision(snapshot,70,70,10,datetime.now(timezone.utc))==("complete",0)


def test_running_search_continues_even_before_new_detail_work_is_discovered():
    snapshot=state()
    snapshot['eligible_total']=0
    snapshot['diagnostic'].update(search_status='running',actionable_tasks=0,requirement_count=0)
    snapshot['selected']['search_status']='running'
    assert decision(snapshot,70,70,10,datetime.now(timezone.utc))==('source',0)


def test_stale_classification_claim_uses_supported_reclaim_instead_of_manual_reset():
    now=datetime.now(timezone.utc)
    snapshot=state()
    snapshot['diagnostic']['classification'].update(processing=1,oldest_claim_at=(now-timedelta(hours=2)).isoformat())
    assert decision(snapshot,70,70,10,now)==('classify',0)


@pytest.mark.parametrize("change",["cycle","sequence","revision","lease","circuit","classification_claim","classification_failure"])
def test_unsafe_state_stops_without_overrides(change):
    snapshot=deepcopy(state())
    if change=="cycle": snapshot["selected"]["cycle_id"]=71
    elif change=="sequence": snapshot["selected"]["discovery_sequence"]=71
    elif change=="revision": snapshot["configuration_revision"]=11
    elif change=="lease": snapshot["diagnostic"]["leased_tasks"]=1
    elif change=="circuit": snapshot["diagnostic"]["source_policy"]["circuit_state"]="open"
    elif change=="classification_claim": snapshot["diagnostic"]["classification"]["processing"]=1
    else: snapshot["diagnostic"]["classification"]["failed"]=1
    with pytest.raises(RecoveryBlocked):
        decision(snapshot,70,70,10,datetime.now(timezone.utc))


def test_failed_workflow_is_read_back_then_stops_without_a_second_dispatch(monkeypatch,tmp_path):
    states=[];dispatches=[]
    def read(_cycle):
        states.append(1)
        return state()
    monkeypatch.setattr(recovery,"busy",lambda:False)
    monkeypatch.setattr(recovery,"native_state",read)
    monkeypatch.setattr(recovery,"dispatch",lambda *args:dispatches.append(1) or "123")
    monkeypatch.setattr(recovery,"wait_run",lambda *args,**kwargs:{"conclusion":"failure"})
    args=SimpleNamespace(evidence_dir=str(tmp_path),dry_run=False,hours=1,max_runs=32,
        cycle_id=70,sequence=70,configuration_revision=10,ref="reviewed",sha="a"*40)
    assert recovery.run(args)==1
    record=json.loads((tmp_path/"status.json").read_text())
    assert len(states)==2 and dispatches==[1]
    assert record["status"]=="blocked" and record["source_runs"]==1
    assert not (tmp_path/"controller.lock").exists()


def test_transient_github_reads_retry_without_persisting_sensitive_stderr(monkeypatch):
    results = iter([
        SimpleNamespace(returncode=1, stderr="HTTP 502 secret-token-value", stdout=""),
        SimpleNamespace(returncode=0, stderr="", stdout='{"status":"completed"}'),
    ])
    sleeps = []
    monkeypatch.setattr(recovery.subprocess, "run", lambda *a, **k: next(results))
    monkeypatch.setattr(recovery.time, "sleep", sleeps.append)
    assert json.loads(recovery.gh("run", "view", "123"))["status"] == "completed"
    assert sleeps == [2]


@pytest.mark.parametrize("timeout", [False, True])
def test_uncertain_dispatch_is_never_retried(monkeypatch, timeout):
    calls = []
    def invoke(*args, **kwargs):
        calls.append(args)
        if timeout:
            raise subprocess.TimeoutExpired("gh", 60)
        return SimpleNamespace(returncode=1, stderr="HTTP 502 secret-token-value", stdout="")
    monkeypatch.setattr(recovery.subprocess, "run", invoke)
    with pytest.raises(RecoveryBlocked) as failure:
        recovery.gh("workflow", "run", "scrape_jobs.yml")
    assert len(calls) == 1 and "secret-token-value" not in str(failure.value)


def test_read_retry_ceiling_and_permanent_auth_failure(monkeypatch):
    calls = []
    def invoke(*args, **kwargs):
        calls.append(args)
        return SimpleNamespace(returncode=1, stderr="HTTP 503 bearer-secret", stdout="")
    monkeypatch.setattr(recovery.subprocess, "run", invoke)
    monkeypatch.setattr(recovery.time, "sleep", lambda _: None)
    with pytest.raises(RecoveryBlocked, match="run view"):
        recovery.gh("run", "view", "123")
    assert len(calls) == 3
    calls.clear()
    monkeypatch.setattr(recovery.subprocess, "run", lambda *a, **k: calls.append(1) or SimpleNamespace(
        returncode=1, stderr="HTTP 401 bearer-secret", stdout=""))
    with pytest.raises(RecoveryBlocked) as failure:
        recovery.gh("run", "view", "123")
    assert len(calls) == 1 and "bearer-secret" not in str(failure.value)
    assert "HTTP 401" in str(failure.value)


def resume_fixture(tmp_path):
    args = SimpleNamespace(evidence_dir=str(tmp_path), dry_run=False, resume=True,
        hours=24, max_runs=32, cycle_id=70, sequence=70, configuration_revision=10,
        ref="reviewed", sha="a"*40)
    record = {key: getattr(args, key) for key in (
        "cycle_id", "sequence", "configuration_revision", "ref", "sha", "max_runs")}
    record.update(source_runs=1, classification_runs=0, runs=[], no_progress=0,
        deadline_at=(datetime.now(timezone.utc)+timedelta(hours=1)).isoformat(),
        active_run_id="123", dispatch_pending={"action":"source", "index":1}, status="blocked")
    (tmp_path/"status.json").write_text(json.dumps(record))
    (tmp_path/"001-before.json").write_text(json.dumps(state()))
    return args, record


def test_resume_reconciles_active_run_without_duplicate_dispatch_or_extended_authority(monkeypatch, tmp_path):
    args, original = resume_fixture(tmp_path)
    after = state()
    after["eligible_total"] = 0
    after["diagnostic"].update(actionable_tasks=0, requirement_count=0)
    after["selected"] = None
    monkeypatch.setattr(recovery, "busy", lambda: False)
    monkeypatch.setattr(recovery, "native_state", lambda _: after)
    monkeypatch.setattr(recovery, "dispatch", lambda *a: pytest.fail("duplicate dispatch"))
    reconciled = []
    monkeypatch.setattr(recovery, "wait_run", lambda run_id, *a, **k:
        reconciled.append(run_id) or {"status":"completed", "conclusion":"success"})
    assert recovery.run(args) is None
    record = json.loads((tmp_path/"status.json").read_text())
    assert reconciled == ["123"] and len(record["runs"]) == 1
    assert record["source_runs"] == 1 and "active_run_id" not in record
    assert record["deadline_at"] == original["deadline_at"]
    assert record["status"] == "discovered_cohort_complete_publication_contract_unchanged"


@pytest.mark.parametrize("change", ["identity", "uncertain", "expired", "overwrite", "failed_run"])
def test_resume_refuses_changed_or_uncertain_authority_without_dispatch(monkeypatch, tmp_path, change):
    args, record = resume_fixture(tmp_path)
    if change == "identity": args.cycle_id = 71
    if change == "uncertain": record.pop("active_run_id")
    if change == "expired": record["deadline_at"] = (datetime.now(timezone.utc)-timedelta(seconds=1)).isoformat()
    if change == "overwrite": args.resume = False
    if change == "failed_run":
        record.pop("active_run_id")
        record.pop("dispatch_pending")
        record["runs"] = [{"conclusion":"failure"}]
    original = json.dumps(record)
    (tmp_path/"status.json").write_text(original)
    monkeypatch.setattr(recovery, "dispatch", lambda *a: pytest.fail("unsafe dispatch"))
    monkeypatch.setattr(recovery, "wait_run", lambda *a, **k: pytest.fail("expired polling"))
    if change == "expired":
        assert recovery.run(args) is None
        result = json.loads((tmp_path/"status.json").read_text())
        assert result["deadline_at"] == record["deadline_at"]
        assert result["active_run_id"] == "123"
        assert result["status"] == "bounded_recovery_time_window_finished"
    else:
        with pytest.raises(RecoveryBlocked):
            recovery.run(args)
        assert (tmp_path/"status.json").read_text() == original


def test_api_state_paginates_future_work_without_claims_or_mutating_rpcs(monkeypatch):
    import data_client
    calls=[]
    class DB:
        options=SimpleNamespace(headers={})
        def rpc(self,name,params=None,**kwargs):
            assert kwargs=={'get':True}
            calls.append(name)
            value={'get_scraper_configuration':{'revision':10},
                'get_resumable_linkedin_discovery_cycle':{'cycle_id':74,'discovery_sequence':74,
                    'search_status':'running','scopes':[{'scope_key':'scope','committed_page_count':46}]},
                'linkedin_publication_diagnostics':{'requested_cycle_id':74}}[name]
            return SimpleNamespace(execute=lambda:SimpleNamespace(data=value))
        def table(self,name):
            assert name=='linkedin_discovery_tasks'
            return self
        def select(self,*a): return self
        def in_(self,*a): return self
        def order(self,*a): return self
        def range(self,start,end):
            self.offset=start
            return self
        def execute(self):
            rows=([{'attempt_count':0,'max_attempts':5}]*500 if self.offset==0
                  else [{'attempt_count':5,'max_attempts':5},{'attempt_count':4,'max_attempts':5}])
            return SimpleNamespace(data=rows)
    db=DB()
    monkeypatch.setattr(data_client,'create_data_client',lambda:db)
    result=recovery.api_state(74)
    assert result['eligible_total']==501 and result['page_count']==46
    assert result['configuration_revision']==10 and result['selected']['cycle_id']==74
    assert db.options.headers['Prefer']=='tx=rollback'
    assert calls==['get_scraper_configuration','get_resumable_linkedin_discovery_cycle','linkedin_publication_diagnostics']


def test_supervisor_does_not_wait_on_itself_but_still_waits_for_workers(monkeypatch):
    monkeypatch.setenv('LINKEDIN_SUPERVISOR_RUN_ID','123')
    monkeypatch.setattr(recovery,'gh',lambda *a:json.dumps([{'databaseId':123}]))
    assert recovery.busy() is False
    monkeypatch.setattr(recovery,'gh',lambda *a:json.dumps([{'databaseId':123},{'databaseId':456}]))
    assert recovery.busy() is True


def test_direct_cli_api_mode_reaches_credential_guard_without_network(tmp_path):
    env={**os.environ,'LINKEDIN_RECOVERY_STATE_BACKEND':'data_api','JOB_DATA_API_URL':'',
         'JOB_DATA_API_TOKEN':'','PYTHON_DOTENV_DISABLED':'1'}
    result=subprocess.run([recovery.sys.executable,recovery.__file__,'--cycle-id','74',
        '--sequence','74','--configuration-revision','10','--ref','reviewed',
        '--sha','a'*40,'--dry-run','--evidence-dir',str(tmp_path)],
        env=env,text=True,capture_output=True)
    assert result.returncode!=0 and 'JOB_DATA_API_URL and JOB_DATA_API_TOKEN' in result.stderr
    assert 'ModuleNotFoundError' not in result.stderr


@pytest.mark.parametrize('damage',[None,'sha','run','cycle','untyped','not_exhausted','classifier','setup','artifact','lease'])
def test_backoff_requires_exact_typed_failure_and_healthy_readback(monkeypatch,damage):
    args=SimpleNamespace(cycle_id=70,sequence=70,configuration_revision=10,sha='a'*40)
    receipt={'format':'linkedin-execution-v1','run_id':'123','sha':args.sha,'cycle_id':'70',
             'sequence':'70','outcome':'rate_limited','step_outcome':'failure','source_retry_exhausted':True}
    if damage in ('sha','run','cycle'):
        receipt[{'sha':'sha','run':'run_id','cycle':'cycle_id'}[damage]]='changed'
    if damage=='untyped': receipt['outcome']='failed'
    if damage=='not_exhausted': receipt['source_retry_exhausted']=False
    jobs=[{'name':name,'conclusion':conclusion,'steps':[]} for name,conclusion in (
        ('scrape','failure'),('freehire_compat','success'),('publication_gate','failure'),('gate_watchdog','success'))]
    jobs[0]['steps']=[{'name':'Run scraper script','conclusion':'failure'}]
    if damage=='classifier': jobs[1]['conclusion']='failure'
    if damage=='setup': jobs[0]['steps'].append({'name':'Configure private data API','conclusion':'failure'})
    buffer=io.BytesIO()
    with zipfile.ZipFile(buffer,'w') as archive:
        archive.writestr('receipt.json',json.dumps(receipt))
    def gh(*parts,**kwargs):
        if parts[:2]==('run','view'): return json.dumps({'jobs':jobs})
        if parts[1].endswith('/artifacts'):
            return json.dumps({'artifacts':[] if damage=='artifact' else [
                {'id':1,'name':'linkedin-source-execution','expired':False,'size_in_bytes':500}]})
        assert kwargs=={'binary':True}
        return buffer.getvalue()
    monkeypatch.setattr(recovery,'gh',gh)
    after=state()
    if damage=='lease':
        after['diagnostic']['leased_tasks']=1
        with pytest.raises(RecoveryBlocked): recovery.qualified_source_backoff('123',args,after)
    else:
        assert recovery.qualified_source_backoff('123',args,after) is (damage is None)


def test_attested_failure_waits_instead_of_stopping_or_immediately_redispatching(monkeypatch,tmp_path):
    args=SimpleNamespace(evidence_dir=str(tmp_path),dry_run=False,hours=1,max_runs=10,
        cycle_id=70,sequence=70,configuration_revision=10,ref='reviewed',sha='a'*40,
        retry_source_rate_limits=True)
    dispatches=[];waits=[]
    monkeypatch.setattr(recovery,'busy',lambda:False)
    monkeypatch.setattr(recovery,'native_state',lambda _:state())
    monkeypatch.setattr(recovery,'dispatch',lambda *a:dispatches.append(1) or '123')
    monkeypatch.setattr(recovery,'wait_run',lambda *a,**k:{'conclusion':'failure'})
    monkeypatch.setattr(recovery,'qualified_source_backoff',lambda *a:True)
    def wait(seconds):
        waits.append(seconds)
        raise KeyboardInterrupt('end offline qualification')
    monkeypatch.setattr(recovery.time,'sleep',wait)
    assert recovery.run(args)==1
    record=json.loads((tmp_path/'status.json').read_text())
    assert dispatches==[1] and waits==[60]
    assert record['source_failures']==1 and record['runs'][0]['conclusion']=='failure'
    assert record['runs'][0]['qualified_source_backoff'] is True
    assert datetime.fromisoformat(record['retry_not_before'])-datetime.now(timezone.utc)>timedelta(minutes=29)
    assert record['no_progress']==1


def test_third_source_failure_stops_even_when_attestation_would_be_valid(monkeypatch,tmp_path):
    args,record=resume_fixture(tmp_path)
    args.retry_source_rate_limits=True
    record.update(retry_source_rate_limits=True,source_failures=2)
    (tmp_path/'status.json').write_text(json.dumps(record))
    monkeypatch.setattr(recovery,'native_state',lambda _:state())
    monkeypatch.setattr(recovery,'wait_run',lambda *a,**kw:{'conclusion':'failure'})
    monkeypatch.setattr(recovery,'dispatch',lambda *a:pytest.fail('no more dispatches'))
    monkeypatch.setattr(recovery,'qualified_source_backoff',lambda *a:pytest.fail('retry allowance exhausted'))
    assert recovery.run(args)==1
    result=json.loads((tmp_path/'status.json').read_text())
    assert result['source_failures']==2 and result['status']=='blocked'

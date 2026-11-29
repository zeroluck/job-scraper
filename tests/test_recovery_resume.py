import copy
import hashlib
import json
from datetime import datetime,timedelta,timezone
import pytest
import recovery_resume as r

@pytest.fixture
def authorized(monkeypatch):
    anchor=datetime(2026,1,20,tzinfo=timezone.utc)
    scopes=[{'scope_key':str(i),'scope_definition':{'query':str(i)},'request_anchor_at':anchor.isoformat(),'source_window_latest_at':anchor.isoformat(),'source_window_earliest_at':(anchor-timedelta(hours=336)).isoformat()} for i in range(13)]
    targets=[{'scope_key':s['scope_key'],'definition':s['scope_definition'],'original_gap_intervals':[{'earliest_at':(anchor-timedelta(hours=200)).isoformat(),'latest_at':anchor.isoformat()}]} for s in scopes]
    text=json.dumps(targets)
    monkeypatch.setenv('LINKEDIN_AUTHORIZED_RESUME_TARGETS_JSON',text)
    monkeypatch.setattr(r,'AUTHORIZED_TARGETS_SHA256',hashlib.sha256(json.dumps(targets,sort_keys=True,separators=(',',':')).encode()).hexdigest())
    cycle={'cycle_id':72,'discovery_sequence':72,'search_status':'running','scopes':scopes}
    fields=('scope_key','scope_definition','request_anchor_at','source_window_earliest_at','source_window_latest_at','expired_window_earliest_at','expired_window_latest_at','truncated_window_earliest_at','truncated_window_latest_at')
    approval={'cycle_id':72,'discovery_sequence':72,'scopes':sorted([{k:s.get(k) for k in fields} for s in scopes],key=lambda s:s['scope_key'])}
    monkeypatch.setenv('LINKEDIN_RECOVERY_RESUME_CYCLE_JSON',json.dumps(approval))
    return cycle

def test_scheduled_resume_honors_authorized_window_only(authorized):
    original=copy.deepcopy(authorized)
    assert r.resume_cap(authorized,168)==336
    assert authorized==original
    assert r.resume_cap(None,168)==168

def test_no_authorization_does_not_widen(authorized,monkeypatch):
    monkeypatch.delenv('LINKEDIN_AUTHORIZED_RESUME_TARGETS_JSON')
    with pytest.raises(RuntimeError):r.resume_cap(authorized,168)

def test_sealed_resume_and_shifted_window(authorized):
    authorized['search_status']='sealed'
    assert r.resume_cap(authorized,168)==336
    for s in authorized['scopes']:
        for k in ('request_anchor_at','source_window_latest_at','source_window_earliest_at'):
            s[k]=(datetime.fromisoformat(s[k])+timedelta(hours=24)).isoformat()
    with pytest.raises(RuntimeError):r.resume_cap(authorized,168)

@pytest.mark.parametrize('damage',['too_wide','definition','duplicate','lost_gap','anchor','identity','failed'])
def test_invalid_persisted_window_rejected(authorized,damage):
    s=authorized['scopes'][0]
    if damage=='too_wide':s['source_window_earliest_at']='2025-01-01T00:00:00+00:00'
    elif damage=='definition':s['scope_definition']={'query':'other'}
    elif damage=='duplicate':authorized['scopes'][1]=copy.deepcopy(s)
    elif damage=='lost_gap':s['source_window_earliest_at']='2026-01-19T00:00:00+00:00'
    elif damage=='anchor':s['request_anchor_at']='2026-02-20T00:00:00+00:00'
    elif damage=='identity':authorized['cycle_id']=0
    else:authorized['search_status']='failed'
    with pytest.raises(RuntimeError):r.resume_cap(authorized,168)

def test_real_page_boundary_accepts_only_qualified_cap(authorized,monkeypatch):
    import linkedin_discovery as discovery
    from tests.test_linkedin_discovery import _over_cap_gate
    scope=copy.deepcopy(authorized['scopes'][0])
    scope.update(query='test',location='Canada',job_type='F',work_types='1',next_page=1)
    cap=r.resume_cap(authorized,168)
    captured,finished={},[]
    gate=_over_cap_gate(monkeypatch,captured,finished)
    with pytest.raises(discovery.DiscoveryError,match='recovery cap'):
        discovery._request_page(scope,1,user_agent='test',gate=gate,parse_cards=lambda _:[],physical_attempts=[0],physical_limit=1,maximum_lookback_seconds=168*3600)
    page=discovery._request_page(scope,1,user_agent='test',gate=gate,parse_cards=lambda _:[],physical_attempts=[0],physical_limit=1,maximum_lookback_seconds=cap*3600)
    assert finished[-1]==('no_results',200)
    assert captured['url']

def test_entrypoint_checks_authorization_before_any_mutation(authorized,monkeypatch):
    from types import SimpleNamespace
    import linkedin_discovery as discovery
    monkeypatch.setattr(discovery.supabase_utils,'get_resumable_linkedin_discovery_cycle',lambda **_:authorized)
    def stop(cycle,cap):
        assert cycle is authorized and cap==168
        raise RuntimeError('authorization boundary')
    monkeypatch.setattr(r,'resume_cap',stop)
    with pytest.raises(RuntimeError,match='authorization boundary'):
        discovery.run_discovery(SimpleNamespace(settings=SimpleNamespace(max_pages_per_query=6,max_jobs_per_query=50,options={})),[],parse_cards=None,detail_fetch=None,save_details=None,partial=False)

@pytest.mark.parametrize('damage',['pair','reverse','naive','type','future','old_cycle'])
def test_even_matching_approval_cannot_authorize_invalid_metadata(authorized,monkeypatch,damage):
    s=authorized['scopes'][0]
    if damage=='pair':s['expired_window_earliest_at']='2026-01-08T00:00:00+00:00'
    elif damage=='reverse':s.update(expired_window_earliest_at='2026-01-09T00:00:00+00:00',expired_window_latest_at='2026-01-08T00:00:00+00:00')
    elif damage=='naive':s['request_anchor_at']='2026-01-20T00:00:00'
    elif damage=='type':s['source_window_earliest_at']=42
    elif damage=='future':s['source_window_latest_at']=s['request_anchor_at']='2999-01-20T00:00:00+00:00'
    else:authorized['cycle_id']=71
    approval=json.loads(__import__('os').environ['LINKEDIN_RECOVERY_RESUME_CYCLE_JSON'])
    approval['cycle_id']=authorized['cycle_id']
    for approved in approval['scopes']:
        original=next(z for z in authorized['scopes'] if z['scope_key']==approved['scope_key'])
        for k in approved:approved[k]=original.get(k)
    monkeypatch.setenv('LINKEDIN_RECOVERY_RESUME_CYCLE_JSON',json.dumps(approval))
    with pytest.raises(RuntimeError):r.resume_cap(authorized,168)

def test_missing_approval_stops_before_cycle_failure(authorized,monkeypatch):
    from types import SimpleNamespace
    import linkedin_discovery as discovery
    monkeypatch.delenv('LINKEDIN_RECOVERY_RESUME_CYCLE_JSON')
    monkeypatch.setattr(discovery.supabase_utils,'get_resumable_linkedin_discovery_cycle',lambda **_:authorized)
    monkeypatch.setattr(discovery.supabase_utils,'fail_linkedin_discovery_cycle',lambda *a:pytest.fail('must preserve running cycle'))
    with pytest.raises(RuntimeError,match='manifest rejected'):
        discovery.run_discovery(SimpleNamespace(settings=SimpleNamespace(max_pages_per_query=6,max_jobs_per_query=50,options={})),[],parse_cards=lambda _:[],detail_fetch=lambda:None,save_details=lambda *_:'',partial=False)

def test_changed_authorization_rejected(authorized,monkeypatch):
    monkeypatch.setenv('LINKEDIN_AUTHORIZED_RESUME_TARGETS_JSON','[]')
    with pytest.raises(RuntimeError):r.resume_cap(authorized,168)

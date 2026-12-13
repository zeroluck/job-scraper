from copy import deepcopy

import pytest

from linkedin_discovery import require_bounded_resume, DiscoveryError


def test_bounded_resume_caps_physical_attempts_without_changing_task_ceiling(monkeypatch):
    monkeypatch.setenv('LINKEDIN_RESUME_CYCLE_ID','73')
    monkeypatch.setenv('LINKEDIN_RESUME_SEQUENCE','73')
    monkeypatch.setenv('LINKEDIN_SOURCE_HTTP_LIMIT','50')
    options={'attempts':800,'detail_attempts':800,'detail':300}
    assert require_bounded_resume({'cycle_id':73,'discovery_sequence':73,'search_status':'running'},options,partial=False)==50
    assert options=={'attempts':50,'detail_attempts':50,'detail':300}


@pytest.mark.parametrize('cycle',[None,{'cycle_id':74,'discovery_sequence':74,'search_status':'running'},
                                {'cycle_id':73,'discovery_sequence':73,'search_status':'failed'}])
def test_obsolete_resume_cannot_start_another_cycle(monkeypatch,cycle):
    monkeypatch.setenv('LINKEDIN_RESUME_CYCLE_ID','73')
    monkeypatch.setenv('LINKEDIN_RESUME_SEQUENCE','73')
    monkeypatch.setenv('LINKEDIN_SOURCE_HTTP_LIMIT','50')
    options={'attempts':800,'detail_attempts':800,'detail':300}
    before=deepcopy(options)
    with pytest.raises(DiscoveryError,match='preflight'):
        require_bounded_resume(cycle,options,partial=False)
    assert options==before


def test_running_to_sealed_resume_shares_search_and_detail_physical_allowance(monkeypatch):
    import json
    import linkedin_discovery as discovery
    from test_lane_scraper_orchestration import configuration
    from scrape_configuration import build_search_executions
    configured=configuration()
    execution=build_search_executions(configured)[0]
    definition=discovery.scope_definition(execution,discovery.config.LINKEDIN_JOB_TYPE,discovery.config.LINKEDIN_F_WT)
    scope={'scope_key':discovery.scope_key(definition),'scope_definition':definition,'ingestion_run_id':'run',
           'query_scope':json.dumps({'query_id':execution.query.query_id}),'status':'running','next_page':1,
           'source_window_earliest_at':'2026-12-04T00:00:00Z','source_window_latest_at':'2026-12-05T00:00:00Z'}
    monkeypatch.setenv('LINKEDIN_RESUME_CYCLE_ID','73')
    monkeypatch.setenv('LINKEDIN_RESUME_SEQUENCE','73')
    monkeypatch.setenv('LINKEDIN_SOURCE_HTTP_LIMIT','50')
    monkeypatch.setattr(discovery.supabase_utils,'get_resumable_linkedin_discovery_cycle',lambda **kwargs:
        {'cycle_id':73,'discovery_sequence':73,'search_status':'running','pinned_user_agent':'ua','scopes':[scope]})
    def page(*args,**kwargs):
        assert kwargs['physical_limit']==50
        kwargs['physical_attempts'][0]+=2
        return {'kind':'no_results','cards':[]}
    monkeypatch.setattr(discovery,'_request_page',page)
    monkeypatch.setattr(discovery.supabase_utils,'commit_linkedin_discovery_page',lambda *args,**kwargs:{'new_workflow_source_ids':0})
    monkeypatch.setattr(discovery.supabase_utils,'finish_linkedin_discovery_scope',lambda *args,**kwargs:{})
    monkeypatch.setattr(discovery.supabase_utils,'seal_linkedin_discovery_cycle',lambda *args,**kwargs:{'watermark_advanced':False})
    monkeypatch.setattr(discovery.supabase_utils,'resolve_eligible_failed_linkedin_discovery_cycles',lambda *args:0)
    def drain(*args,**kwargs):
        assert kwargs['physical_limit']==48
        return discovery.DetailDrainResult()
    monkeypatch.setattr(discovery,'_drain_tasks',drain)
    result=discovery.run_discovery(configured,[execution],parse_cards=None,detail_fetch=None,save_details=None,partial=False)
    assert result.cycle_id==73


@pytest.mark.parametrize("search_used,detail_outcome,source_failure", [
    (2,"completed",False), (50,"budget_deferred",False), (2,"rate_limited",True),
])
def test_unsealed_search_services_committed_details_with_shared_budget(monkeypatch, search_used, detail_outcome, source_failure):
    import json
    import linkedin_discovery as discovery
    from test_lane_scraper_orchestration import configuration
    from scrape_configuration import build_search_executions
    configured=configuration()
    execution=build_search_executions(configured)[0]
    definition=discovery.scope_definition(execution,discovery.config.LINKEDIN_JOB_TYPE,discovery.config.LINKEDIN_F_WT)
    scope={'scope_key':discovery.scope_key(definition),'scope_definition':definition,'ingestion_run_id':'run',
           'query_scope':json.dumps({'query_id':execution.query.query_id}),'status':'running','next_page':1,
           'source_window_earliest_at':'2026-12-04T00:00:00Z','source_window_latest_at':'2026-12-05T00:00:00Z'}
    for name,value in {'LINKEDIN_RESUME_CYCLE_ID':'73','LINKEDIN_RESUME_SEQUENCE':'73','LINKEDIN_SOURCE_HTTP_LIMIT':'50'}.items():
        monkeypatch.setenv(name,value)
    monkeypatch.setattr(discovery.supabase_utils,'get_resumable_linkedin_discovery_cycle',lambda **kwargs:
        {'cycle_id':73,'discovery_sequence':73,'search_status':'running','pinned_user_agent':'ua','scopes':[scope]})
    def page(*args,**kwargs):
        kwargs['physical_attempts'][0]+=search_used
        raise discovery.DiscoveryBudgetDeferred('search allocation ended')
    monkeypatch.setattr(discovery,'_request_page',page)
    def forbidden(*args,**kwargs):
        pytest.fail('incomplete search must not create, fail, seal or advance a cycle')
    for name in ('create_linkedin_discovery_cycle','seal_linkedin_discovery_cycle',
                 'fail_linkedin_discovery_cycle','resolve_eligible_failed_linkedin_discovery_cycles'):
        monkeypatch.setattr(discovery.supabase_utils,name,forbidden)
    calls=[]
    def drain(cycle,limit,**kwargs):
        calls.append(kwargs)
        assert cycle==73 and limit<=300
        assert kwargs['physical_limit']==50-search_used
        return discovery.DetailDrainResult(['canonical'] if search_used<50 else [],
            outcome=detail_outcome,source_failure=source_failure)
    monkeypatch.setattr(discovery,'_drain_tasks',drain)
    result=discovery.run_discovery(configured,[execution],parse_cards=None,detail_fetch=None,save_details=None,partial=False)
    assert len(calls)==1 and result.advance_watermark is False
    assert result.canonical_job_ids==(('canonical',) if search_used<50 else ())
    assert result.outcome==('rate_limited' if detail_outcome=='rate_limited' else 'budget_deferred')
    assert result.source_failure is source_failure


@pytest.mark.parametrize('field', ['expired_window_earliest_at','expired_window_latest_at',
                                 'truncated_window_earliest_at','truncated_window_latest_at'])
def test_no_gap_preflight_rejects_loss_before_new_cycle_creation(monkeypatch,field):
    from types import SimpleNamespace
    import linkedin_discovery as discovery
    monkeypatch.setenv('LINKEDIN_REQUIRE_CONTIGUOUS_COVERAGE','true')
    monkeypatch.setattr(discovery.supabase_utils,'get_resumable_linkedin_discovery_cycle',lambda **kw:None)
    monkeypatch.setattr(discovery,'_scope_manifest',lambda *a:[{field:'2026-12-06T00:00:00Z'}])
    monkeypatch.setattr(discovery.supabase_utils,'create_linkedin_discovery_cycle',
        lambda **kw:pytest.fail('dropped interval must never become a new cycle'))
    configured=SimpleNamespace(settings=SimpleNamespace(max_pages_per_query=6,max_jobs_per_query=50,options={}))
    with pytest.raises(DiscoveryError,match='dropped source interval'):
        discovery.run_discovery(configured,[],parse_cards=None,detail_fetch=None,save_details=None,partial=False)


def test_no_gap_preflight_accepts_full_window_and_rejects_mistyped_enforcement(monkeypatch):
    from linkedin_discovery import require_contiguous_manifest
    monkeypatch.setenv('LINKEDIN_REQUIRE_CONTIGUOUS_COVERAGE','true')
    require_contiguous_manifest([{'expired_window_earliest_at':None,'truncated_window_latest_at':None}])
    monkeypatch.setenv('LINKEDIN_REQUIRE_CONTIGUOUS_COVERAGE','tru')
    with pytest.raises(DiscoveryError,match='expected true'):
        require_contiguous_manifest([{}])


@pytest.mark.parametrize('damage',[None,'identity','sequence','running','partial','scope','duplicate','incomplete',
                                 'cap','no_gap','resume','history','detail','limit','unicode'])
def test_explicit_successor_capture_cannot_override_a_running_or_changed_predecessor(monkeypatch,damage):
    from linkedin_discovery import require_contiguous_capture
    keys=[f'scope-{i}' for i in range(13)]
    cycle={'cycle_id':73,'discovery_sequence':73,'search_status':'sealed',
           'scopes':[{'scope_key':key,'status':'complete'} for key in keys]}
    options={'attempts':800,'detail_attempts':800,'detail':300}
    for name,value in {'LINKEDIN_CAPTURE_AFTER_CYCLE_ID':'73','LINKEDIN_CAPTURE_AFTER_SEQUENCE':'73',
                       'LINKEDIN_REQUIRE_CONTIGUOUS_COVERAGE':'true','LINKEDIN_CONTIGUOUS_RECOVERY_CAP_HOURS':'336'}.items():
        monkeypatch.setenv(name,value)
    partial=False
    if damage=='identity': cycle['cycle_id']=74
    elif damage=='sequence': monkeypatch.delenv('LINKEDIN_CAPTURE_AFTER_SEQUENCE')
    elif damage=='running': cycle['search_status']='running'
    elif damage=='partial': partial=True
    elif damage=='scope': cycle['scopes'][0]['scope_key']='changed'
    elif damage=='duplicate': keys[0]=keys[1]
    elif damage=='incomplete': cycle['scopes'][0]['status']='running'
    elif damage=='cap': monkeypatch.setenv('LINKEDIN_CONTIGUOUS_RECOVERY_CAP_HOURS','2160')
    elif damage=='no_gap': monkeypatch.delenv('LINKEDIN_REQUIRE_CONTIGUOUS_COVERAGE')
    elif damage=='resume': monkeypatch.setenv('LINKEDIN_RESUME_CYCLE_ID','73')
    elif damage=='history': monkeypatch.setenv('LINKEDIN_HISTORY_RECOVERY','new')
    elif damage=='detail': monkeypatch.setenv('LINKEDIN_DETAIL_ONLY_CYCLE_ID','73')
    elif damage=='limit': monkeypatch.setenv('LINKEDIN_SOURCE_HTTP_LIMIT','800')
    elif damage=='unicode': monkeypatch.setenv('LINKEDIN_CAPTURE_AFTER_CYCLE_ID','７３')
    if damage:
        with pytest.raises(DiscoveryError,match='exact sealed predecessor'):
            require_contiguous_capture(cycle,keys,options,partial=partial)
        assert options['attempts']==800 and options['detail_attempts']==800
    else:
        assert require_contiguous_capture(cycle,keys,options,partial=False)
        assert options=={'attempts':50,'detail_attempts':50,'detail':300}


def test_successor_capture_contains_stale_frontier_and_retains_combined_budget(monkeypatch):
    from datetime import datetime,timedelta,timezone
    from types import SimpleNamespace
    import linkedin_discovery as discovery
    from test_lane_scraper_orchestration import configuration
    from scrape_configuration import build_search_executions
    configured=configuration()
    configured=configured.model_copy(update={'settings':configured.settings.model_copy(update={
        'max_pages_per_query':6,'max_jobs_per_query':50})})
    example=build_search_executions(configured)[0]
    executions=[SimpleNamespace(lane=example.lane,geography=example.geography,
        query=SimpleNamespace(query=f'query-{i}',query_type=example.query.query_type,
            language='en',query_id=f'query-{i}')) for i in range(13)]
    keys=[discovery.scope_key(discovery.scope_definition(e,discovery.config.LINKEDIN_JOB_TYPE,discovery.config.LINKEDIN_F_WT)) for e in executions]
    now=datetime.now(timezone.utc)
    frontier=now-timedelta(days=8)
    predecessor={'cycle_id':73,'discovery_sequence':73,'search_status':'sealed',
        'scopes':[{'scope_key':key,'status':'complete'} for key in keys]}
    original=deepcopy(predecessor)
    for name,value in {'LINKEDIN_CAPTURE_AFTER_CYCLE_ID':'73','LINKEDIN_CAPTURE_AFTER_SEQUENCE':'73',
        'LINKEDIN_REQUIRE_CONTIGUOUS_COVERAGE':'true','LINKEDIN_CONTIGUOUS_RECOVERY_CAP_HOURS':'336',
        'LINKEDIN_SOURCE_HTTP_LIMIT':'50','LINKEDIN_SEARCH_SLICE_SECONDS':'360'}.items():
        monkeypatch.setenv(name,value)
    monkeypatch.setattr(discovery.supabase_utils,'get_resumable_linkedin_discovery_cycle',lambda **kw:predecessor)
    monkeypatch.setattr(discovery.supabase_utils,'supabase',SimpleNamespace(rpc=lambda *a,**kw:
        SimpleNamespace(execute=lambda:SimpleNamespace(data={
            'requested_cycle_id':73,'search_status':'sealed','leased_tasks':0,
            'classification':{'pending':0,'processing':0,'failed':0},'source_policy':{'circuit_state':'closed'}}))))
    monkeypatch.setattr(discovery.supabase_utils,'prepare_linkedin_discovery_scope_state',lambda *a:{
        'states':{key:{'last_covered_through_at':frontier.isoformat(),
                       'last_operational_success_at':now.isoformat()} for key in keys},'debt':{}})
    created=[]
    def create(**kwargs):
        created.append(kwargs)
        assert len(kwargs['scopes'])==13
        for scope in kwargs['scopes']:
            assert datetime.fromisoformat(scope['source_window_earliest_at'])<=frontier
            assert scope['expired_window_earliest_at'] is None
        return {'cycle_id':74,'discovery_sequence':74,'search_status':'running',
            'scopes':[{**scope,'ingestion_run_id':f'run-{i}','status':'running'}
                      for i,scope in enumerate(kwargs['scopes'])]}
    monkeypatch.setattr(discovery.supabase_utils,'create_linkedin_discovery_cycle',create)
    def page(*args,**kwargs):
        assert kwargs['physical_limit']==50 and kwargs['maximum_lookback_seconds']==336*3600
        assert 350<kwargs['deadline']-discovery.time.monotonic()<=360
        kwargs['physical_attempts'][0]+=1
        raise discovery.DiscoveryBudgetDeferred('search runtime allocation')
    monkeypatch.setattr(discovery,'_request_page',page)
    def drain(*args,**kwargs):
        assert kwargs['physical_limit']==49
        assert 1900<kwargs['deadline']-discovery.time.monotonic()<=1920
        return discovery.DetailDrainResult(['canonical'],outcome='budget_deferred')
    monkeypatch.setattr(discovery,'_drain_tasks',drain)
    for name in ('seal_linkedin_discovery_cycle','fail_linkedin_discovery_cycle','resolve_eligible_failed_linkedin_discovery_cycles'):
        monkeypatch.setattr(discovery.supabase_utils,name,lambda *a,**kw:pytest.fail('no fake coverage completion'))
    result=discovery.run_discovery(configured,executions,parse_cards=None,detail_fetch=None,save_details=None,partial=False)
    assert len(created)==1 and predecessor==original
    assert result.cycle_id==74 and result.advance_watermark is False
    assert result.canonical_job_ids==('canonical',)


@pytest.mark.parametrize('damage',['lease','pending','processing','failed','cycle','running','circuit','missing'])
def test_capture_execution_readback_refuses_live_or_unsettled_predecessor(damage):
    from linkedin_discovery import require_capture_idle
    diagnostic={'requested_cycle_id':73,'search_status':'sealed','leased_tasks':0,
        'classification':{'pending':0,'processing':0,'failed':0},'source_policy':{'circuit_state':'closed'}}
    require_capture_idle(diagnostic,73)
    if damage=='lease': diagnostic['leased_tasks']=1
    elif damage in ('pending','processing','failed'): diagnostic['classification'][damage]=1
    elif damage=='cycle': diagnostic['requested_cycle_id']=74
    elif damage=='running': diagnostic['search_status']='running'
    elif damage=='circuit': diagnostic['source_policy']['circuit_state']='open'
    else: diagnostic.pop('classification')
    with pytest.raises(DiscoveryError,match='idle leases'):
        require_capture_idle(diagnostic,73)

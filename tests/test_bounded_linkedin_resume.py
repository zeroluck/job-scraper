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

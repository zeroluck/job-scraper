"""Exact-cycle bounded continuation decisions; no live calls."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone

import pytest
import json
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

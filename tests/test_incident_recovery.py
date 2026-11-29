"""Incident-specific bounded horizon without changing historical defaults."""
import importlib.util
from pathlib import Path


def load():
    spec=importlib.util.spec_from_file_location('incident_history',Path(__file__).parents[1]/'history_recovery.py')
    assert spec is not None and spec.loader is not None
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_incident_export_changes_only_reviewed_336h_local_cap(monkeypatch):
    module=load()
    monkeypatch.setenv('LINKEDIN_HISTORY_CAP_HOURS','336')
    original={'revision':10,'settings':{'options':{},'lookback_days':2},'lanes':[{'keep':True}]}
    result=module.with_recovery_cap(original)
    assert result=={'revision':10,'settings':{'options':{'outage_recovery_cap_hours':336},'lookback_days':2},'lanes':[{'keep':True}]}
    assert original['settings']['options']=={}


def test_selection_supports_336h_with_all_guards_intact(monkeypatch, tmp_path):
    import json
    module=load()
    targets=[{'scope_key':str(i)} for i in range(13)]
    path=tmp_path/'targets.json'
    path.write_text(json.dumps(targets))
    for key,value in {'LINKEDIN_HISTORY_RECOVERY':'new','LINKEDIN_HISTORY_CAP_HOURS':'336','LINKEDIN_HISTORY_TARGETS':str(path),'SCRAPE_CONFIG_SOURCE':'file','LINKEDIN_RECOVERY_LOOKBACK_HOURS':'336'}.items():
        monkeypatch.setenv(key,value)
    options={'recovery_cap':336,'attempts':800,'detail_attempts':800,'detail':300,'search_runtime':1620,'detail_runtime':300}
    module.require_selection(None,options,partial=False,scope_keys=[t['scope_key'] for t in targets])
    import pytest
    for changed in ({'recovery_cap':168},{'attempts':801},{'detail':301}):
        with pytest.raises(RuntimeError):
            module.require_selection(None,{**options,**changed},partial=False,scope_keys=[t['scope_key'] for t in targets])
    monkeypatch.setenv('LINKEDIN_RECOVERY_LOOKBACK_HOURS','168')
    with pytest.raises(RuntimeError):
        module.require_selection(None,options,partial=False,scope_keys=[t['scope_key'] for t in targets])


def test_incident_workflow_uses_private_manifest_and_336h():
    import yaml
    workflow=yaml.safe_load((Path(__file__).parents[1]/'.github/workflows/history_recovery_manual.yml').read_text())
    env=workflow['jobs']['scrape']['env']
    assert env['LINKEDIN_HISTORY_CAP_HOURS']=='336'
    assert env['LINKEDIN_RECOVERY_LOOKBACK_HOURS']=='336'
    assert env['LINKEDIN_HISTORY_TARGETS']=='incident-targets.json'
    steps=workflow['jobs']['scrape']['steps']
    assert any(s.get('env',{}).get('INCIDENT_TARGETS_JSON')=='${{ secrets.LINKEDIN_INCIDENT_TARGETS_JSON }}' for s in steps)
    assert any('manifest digest mismatch' in s.get('run','') for s in steps)
    assert workflow['concurrency']=={'group':'linkedin-freehire-pipeline','cancel-in-progress':False}
    assert list(workflow['jobs'])==['scrape']


def test_unreviewed_horizons_fail_closed(monkeypatch):
    import pytest
    for value in ['168','337','0336','999999','0','-1','336.0','']:
        monkeypatch.setenv('LINKEDIN_HISTORY_CAP_HOURS',value)
        with pytest.raises(RuntimeError):load().with_recovery_cap({'settings':{'options':{}}})

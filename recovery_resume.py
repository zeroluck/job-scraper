"""Hash-bound resume compatibility; never changes new-cycle creation caps."""
import hashlib
import json
import os
from datetime import datetime, timedelta, timezone

AUTHORIZED_TARGETS_SHA256 = '3b01ac0a5ed15d048e860cc1b8ef62dbad05da23f2ca9628ba7618d8b60bdd7f'
AUTHORIZED_CAP_HOURS = 336


def resume_cap(cycle, ordinary_cap):
    """Validate persisted manifests before allowing an authorized resume cap."""
    if cycle is None:
        return ordinary_cap
    text = os.getenv('LINKEDIN_AUTHORIZED_RESUME_TARGETS_JSON')
    try:
        def timestamp(value):
            if not isinstance(value,str):
                raise ValueError('timestamp type')
            result = datetime.fromisoformat(value.replace('Z', '+00:00'))
            if result.tzinfo is None:
                raise ValueError('timezone')
            return result
        scopes = cycle['scopes']
        spans = [timestamp(s['source_window_latest_at']) - timestamp(s['source_window_earliest_at']) for s in scopes]
        if spans and all(timedelta(0) < span <= timedelta(hours=ordinary_cap) for span in spans):
            return ordinary_cap
        if not text:
            raise ValueError('wide resume lacks authorization')
        targets = json.loads(text)
        digest = hashlib.sha256(json.dumps(targets, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
        if digest != AUTHORIZED_TARGETS_SHA256:
            raise ValueError('authorization digest')
        approved = json.loads(os.environ['LINKEDIN_RECOVERY_RESUME_CYCLE_JSON'])
        fields = ('scope_key','scope_definition','request_anchor_at','source_window_earliest_at','source_window_latest_at','expired_window_earliest_at','expired_window_latest_at','truncated_window_earliest_at','truncated_window_latest_at')
        actual = {'cycle_id':cycle['cycle_id'],'discovery_sequence':cycle['discovery_sequence'],'scopes':sorted([{k:s.get(k) for k in fields} for s in scopes],key=lambda s:s['scope_key'])}
        if approved != actual:
            raise ValueError('exact approved identity/window mismatch')
        if (cycle['search_status'] not in {'running','sealed'}
                or any(type(cycle[k]) is not int or cycle[k] <= 71 for k in ('cycle_id', 'discovery_sequence'))
                or len(scopes) != 13 or len(targets) != 13):
            raise ValueError('recovery identity')
        by_key = {s['scope_key']: s for s in scopes}
        if len(by_key) != 13 or set(by_key) != {t['scope_key'] for t in targets}:
            raise ValueError('scope set')
        for target in targets:
            scope = by_key[target['scope_key']]
            earliest = timestamp(scope['source_window_earliest_at'])
            latest = timestamp(scope['source_window_latest_at'])
            anchor = timestamp(scope['request_anchor_at'])
            effective = earliest
            for prefix in ('expired_window','truncated_window'):
                lower,upper = scope.get(prefix+'_earliest_at'),scope.get(prefix+'_latest_at')
                if (lower is None) != (upper is None):
                    raise ValueError('unpaired window')
                if lower is not None:
                    left,right = timestamp(lower),timestamp(upper)
                    if not earliest <= left < right <= latest:
                        raise ValueError('invalid window subset')
                    effective = max(effective,right)
            if (scope['scope_definition'] != target['definition']
                    or not timedelta(0) < latest - earliest <= timedelta(hours=AUTHORIZED_CAP_HOURS)
                    or anchor != latest or latest > datetime.now(timezone.utc)):
                raise ValueError('scope definition/window')
            for gap in target['original_gap_intervals']:
                if effective > timestamp(gap['earliest_at']) or latest < timestamp(gap['latest_at']):
                    raise ValueError('original gap containment')
        import logging
        logging.info('Authorized recovery resume: cycle_id=%s sequence=%s cap_hours=%s manifest_sha256=%s',cycle['cycle_id'],cycle['discovery_sequence'],AUTHORIZED_CAP_HOURS,hashlib.sha256(json.dumps(actual,sort_keys=True,separators=(',',':')).encode()).hexdigest())
        return max(ordinary_cap, AUTHORIZED_CAP_HOURS)
    except (KeyError, TypeError, ValueError, OverflowError) as exc:
        raise RuntimeError('authorized recovery resume manifest rejected') from exc

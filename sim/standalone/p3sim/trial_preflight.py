"""Read-only preflight checks for one isolated, unchanged workcell trial batch."""
import ast
import json
import math
import re


CACHE = re.compile(r'\[(\d+\.\d+)\] \[m0609_arm\]: v2 계획 캐시: (\d+)/(\d+)칸 풀림,.*못 푼 칸 (\{.*\})')


def geometry_key(inventory):
    """Ignore dynamic presence, release and stamp, but retain every planning input."""
    cells = [{k: v for k, v in c.items() if k != 'present'} for c in inventory['cells']]
    data = {key: inventory[key] for key in ('v', 'scene', 'source', 'items', 'rail', 'targets', 'obstacles')}
    data['cells'] = sorted(cells, key=lambda c: c['cell'])
    return json.dumps(data, sort_keys=True, allow_nan=False)


def cache_ready(text, started_wall, inventory):
    """Require a complete summary from this launch, with three usable cylinders.

    The caller supplies the recorded node launch time, never a prior run's time.
    This is a launch-log guard, not a new ROS readiness/approval protocol.
    """
    if not math.isfinite(started_wall) or started_wall <= 0:
        raise ValueError('arm launch time must be a positive finite wall timestamp')
    matches = list(CACHE.finditer(text))
    if not matches:
        return False
    match = matches[-1]
    stamp, solved, total, failures = match.groups()
    if float(stamp) < started_wall or int(total) != len(inventory['cells']):
        return False
    # A later invalidation or node restart invalidates the old ready marker.
    tail = text[match.end():]
    if '계획 캐시를 비우고' in tail or 'scene v2 레일 고르기:' in tail:
        return False
    failed = ast.literal_eval(failures)
    ids = {cell['cell'] for cell in inventory['cells']}
    if (not isinstance(failed, dict) or not set(failed).issubset(ids)
            or int(solved)+len(failed) != int(total)):
        return False
    eligible = [c for c in inventory['cells'] if c['type'] == 'cylinder' and c['item'] == 'drug-amox'
                and c['present'] and c['cell'] not in failed]
    return len({c['shelf'] for c in eligible}) >= 3


def clock_problem(samples, publishers, now, last_advance_wall):
    """Samples are simulation seconds; freshness uses monotonic wall seconds."""
    if publishers != 1:
        return 'requires exactly one /clock publisher'
    if len(samples) < 2 or any(not math.isfinite(t) for t in samples):
        return 'requires finite live clock samples'
    if any(b < a for a, b in zip(samples, samples[1:], strict=False)):
        return 'simulation clock moved backwards'
    if samples[-1] <= samples[0] or last_advance_wall is None or now-last_advance_wall > 1.:
        return 'simulation clock stopped advancing'
    return None

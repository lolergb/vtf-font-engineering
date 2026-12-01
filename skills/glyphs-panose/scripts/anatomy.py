"""Measurements from reviewed anatomical landmarks, plus decision sensitivity.
No shape recognition: the reviewer must choose and illustrate the landmarks.
Only Python standard library and the bundled panose_rules are required.
"""
import argparse
import json
import math
from panose_rules import suggest


def point(value):
    if not isinstance(value, (list, tuple)) or len(value) != 2 or any(
        type(x) not in (int, float) or not math.isfinite(x) for x in value
    ):
        raise ValueError('A point needs two finite coordinates, not booleans')
    return value


def measure(landmarks):
    """All landmarks belong to one explicitly identified sample and coordinate system."""
    if not isinstance(landmarks, dict) or not isinstance(landmarks.get('sample'), str) or not landmarks['sample'].strip():
        raise ValueError('An explicit sample identifier is required')
    out = {}
    if 'cap_h' in landmarks:
        p = landmarks['cap_h']; a, b = point(p['lower']), point(p['upper'])
        if b[1] <= a[1]: raise ValueError('Cap upper must lie above lower')
        out['cap_height'] = b[1] - a[1]  # vertical height, not oblique stem length
        out['slant_from_baseline'] = math.degrees(math.atan2(b[1]-a[1], b[0]-a[0]))
    if 'e_stem' in landmarks:
        p = landmarks['e_stem']; a, b = point(p['left']), point(p['right'])
        c, d = point(p['axis_from']), point(p['axis_to'])
        dx, dy = d[0]-c[0], d[1]-c[1]; length = math.hypot(dx, dy)
        if length == 0: raise ValueError('E axis requires distinct points')
        width = abs((b[0]-a[0])*dy-(b[1]-a[1])*dx)/length
        if width == 0: raise ValueError('Stem endpoints cannot run along the axis')
        out['e_stem'] = width
    if 'x' in landmarks:
        p = landmarks['x']; upper = point(p['upper_left']); baseline = p['baseline']
        if type(baseline) not in (int,float) or not math.isfinite(baseline):
            raise ValueError('Baseline must be finite')
        height = upper[1]-baseline
        if height <= 0: raise ValueError('x upper-left must lie above baseline')
        out['x_height'] = height
    return out


def consensus(metric_sets):
    """Check every plausible anatomical reading, not only numerical resampling.
    None remains missing; disagreement becomes 0 Any with explicit alternatives.
    Family Kind=2 is an assumption, never a recognition result.
    """
    if not isinstance(metric_sets, list) or not metric_sets:
        raise ValueError('At least one reviewed metric set is required')
    proposals = [suggest(m)['values'] for m in metric_sets]
    values, unstable = [], []
    for i, column in enumerate(zip(*proposals)):
        alternatives = list(dict.fromkeys(column))
        if None in alternatives:
            values.append(None)
        elif len(alternatives) == 1:
            values.append(alternatives[0])
        else:
            values.append(0)
        if len(alternatives) > 1:
            unstable.append({'position':i+1, 'alternatives':alternatives,
                             'reason':'Plausible anatomical selections yield different classes'})
    return {'values':values, 'unstable':unstable, 'proposals':proposals,
            'family_assumption':2,
            'scope':'Agreement of supplied readings, not an accuracy or confidence estimate'}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--landmarks', help='JSON object with sample and reviewed landmarks')
    p.add_argument('--alternatives', help='JSON list of complete plausible Latin Text metric objects')
    args=p.parse_args()
    if bool(args.landmarks)==bool(args.alternatives): p.error('Choose one input mode')
    with open(args.landmarks or args.alternatives) as f: data=json.load(f)
    print(json.dumps(measure(data) if args.landmarks else consensus(data),indent=2,allow_nan=False))

if __name__=='__main__': main()

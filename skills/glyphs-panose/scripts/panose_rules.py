"""Offline PANOSE validation and calculations. Inputs are measured, not guessed.

Run with ordinary Python 3; no Glyphs, PDF or network dependency.
"""
import argparse
import json
import math
from decimal import Decimal
from pathlib import Path

SCHEMA = json.loads((Path(__file__).resolve().parents[1] / 'references/panose-schema.json').read_text())


def validate(values):
    if not isinstance(values, list) or len(values) != 10:
        raise ValueError('PANOSE must contain exactly ten integers')
    if any(type(x) is not int or not 0 <= x <= 255 for x in values):
        raise ValueError('PANOSE values must be integer bytes (not booleans)')
    kind = values[0]
    if kind in (0, 1):
        if any(values[1:]):
            raise ValueError('Unclassified family: use zero for the nine undefined fields')
        return ['Any' if kind == 0 else 'No Fit'] + ['Unspecified'] * 9
    if str(kind) not in SCHEMA:
        raise ValueError('Unsupported Family Kind; do not invent non-Latin categories')
    labels = []
    for field, value in zip(SCHEMA[str(kind)]['fields'], values):
        if str(value) not in field['values']:
            raise ValueError(f"Invalid {field['name']}={value} for family {kind}")
        labels.append(field['values'][str(value)])
    if kind == 2 and values[4] == 2 and values[5] not in (0, 2):
        raise ValueError('Latin Text: No Contrast requires No Variation (2), or unknown (0)')
    return labels


def positive(x, name):
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) or x <= 0:
        raise ValueError(f'{name} must be a positive finite measurement')
    return float(x)


def weight(cap_height, stem):
    ratio = round(positive(cap_height, 'cap_height') / positive(stem, 'stem'), 2)
    for boundary, value in [(35, 2), (18, 3), (10, 4), (7.5, 5), (5.5, 6),
                            (4.5, 7), (3.5, 8), (2.5, 9), (2, 10)]:
        if ratio >= boundary:
            return value
    return 11


def contrast(thin, thick):
    ratio = positive(thin, 'thin') / positive(thick, 'thick')
    if ratio > 1:
        raise ValueError('thin must not exceed thick; preserve stress separately')
    for boundary, value in [(0.8, 2), (0.65, 3), (0.48, 4), (0.3, 5),
                            (0.2, 6), (0.15, 7), (0.08, 8)]:
        if ratio > boundary:
            return value
    return 9


def proportion(o_ratio, width_ratio, mono):
    # Modern production safeguard: actual advances decide mono, not J/M alone.
    if type(mono) is not bool:
        raise ValueError('monospaced must be evidenced as true or false')
    if mono:
        return 9
    r = positive(o_ratio, 'O height/width')
    if r < 0.9: return 7
    if r <= 0.92: return 5
    if r >= 2.1: return 8
    if r > 1.27: return 6
    p = positive(width_ratio, '(E+S)/(O+H)')
    if p < 0.7: return 2
    if p < 0.83: return 3
    if p < 0.9: return 4
    return 1  # The historical normal-proportion ranges leave this case uncovered.


def letterform(out_curve_ratio, off_center_ratio, slant_from_baseline):
    r = positive(out_curve_ratio, 'outer curve ratio')
    z = off_center_ratio
    if type(z) not in (int,float) or not math.isfinite(z) or not 0 <= z <= 1:
        raise ValueError('off-center ratio must be between 0 and 1')
    if r > 1: raise ValueError('outer curve ratio cannot exceed 1')
    s = positive(slant_from_baseline, 'slant from baseline')
    if not 0 < s < 180: raise ValueError('slant must be between 0 and 180 degrees')
    oblique = s < 85 or s > 95
    if z < 0.44 or z > 0.56:
        base = 7
    else:
        base = 8
        for boundary, code in [(0.74,2),(0.77,3),(0.8,4),(0.83,5),(0.95,6)]:
            if r < boundary:
                base = code
                break
    return base + (7 if oblique else 0)


def stroke_variation(speed, stress, contrast_value):
    if contrast_value == 2: return 2
    speed = positive(speed, 'speed')
    if stress not in ('diagonal','transitional','vertical','horizontal'):
        raise ValueError('stress must be a classified direction, not an angle guessed from italicAngle')
    if speed >= .96:
        return {'diagonal':3,'transitional':4,'vertical':5,'horizontal':6}[stress]
    if stress in ('diagonal','transitional'): return 1
    if speed > .85: return 7 if stress == 'vertical' else 8
    return 9 if stress == 'vertical' else 10


def midline(cap_height, mid_e, mid_a, apex):
    h = positive(cap_height,'cap_height')
    e, a = positive(mid_e,'mid_e') / h, positive(mid_a,'mid_a') / h
    if apex not in ('trimmed','pointed','serifed'): raise ValueError('Unknown apex')
    # Signed difference is intentional: it is what the published metric specifies.
    # Subtract decimal inputs before division: .58-.50 must not fall below .08.
    constant = Decimal(str(mid_e))-Decimal(str(mid_a)) < Decimal('.08')*Decimal(str(cap_height))
    base = 8 if constant else 5 if e > .58 else 11 if e < .45 else 2
    return base + {'trimmed':0,'pointed':1,'serifed':2}[apex]


def xheight(cap_height, x_height, ducking):
    if type(ducking) is not bool: raise ValueError('ducking needs observed evidence')
    r = positive(x_height,'x_height') / positive(cap_height,'cap_height')
    return (2 if r <= .5 else 3 if r <= .66 else 4) + (3 if ducking else 0)


def suggest(m):
    """Return only computable Latin Text fields; None means missing evidence."""
    if not isinstance(m,dict): raise ValueError('Measurements must be a JSON object')
    result = [2, None, None, None, None, None, None, None, None, None]
    required = [
        (2, weight, ['cap_height','e_stem']),
        (3, proportion, ['o_ratio','width_ratio','monospaced']),
        (4, contrast, ['o_thin','o_thick']),
        (7, letterform, ['out_curve_ratio','off_center_ratio','slant_from_baseline']),
        (8, midline, ['cap_height','mid_e','mid_a','apex']),
        (9, xheight, ['cap_height','x_height','ducking']),
    ]
    for index, fn, keys in required:
        if all(k in m and m[k] is not None for k in keys):
            result[index] = fn(*(m[k] for k in keys))
    if m.get('monospaced') is True: result[3] = 9
    if result[4] == 2:
        result[5] = 2
    elif all(m.get(k) is not None for k in ('speed','stress')) and result[4] is not None:
        result[5] = stroke_variation(m['speed'],m['stress'],result[4])
    # Serif and arm topology need the agent's contour/visual judgment.
    return {'values':result, 'pending_positions':[i+1 for i,v in enumerate(result) if v is None],
            'note':'Candidates from supplied measurements, not an optical certification.'}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument('--validate', nargs=10, type=int, metavar='BYTE')
    g.add_argument('--measurements', type=Path)
    g.add_argument('--schema', type=int, choices=[2,3,4,5])
    a = p.parse_args()
    if a.validate is not None: value={'values':a.validate,'labels':validate(a.validate)}
    elif a.measurements: value=suggest(json.loads(a.measurements.read_text()))
    else: value=SCHEMA[str(a.schema)]
    print(json.dumps(value,ensure_ascii=False,indent=2))

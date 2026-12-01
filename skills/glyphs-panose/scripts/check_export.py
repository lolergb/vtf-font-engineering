"""Verify expected PANOSE and variable defaults in explicitly mapped binaries.

Usage: python3 check_export.py expectations.json [--out verification.json]
Requires fontTools; WOFF2 also needs its compression dependency.
"""
import argparse
import json
from pathlib import Path
from panose_rules import validate


def report_path(path,expectations,rows):
    path=Path(path)
    if path.suffix!='.json' or path.is_symlink(): raise ValueError('Use an independent .json report path')
    for protected in [Path(expectations)]+[Path(r['path']) for r in rows]:
        if path.resolve()==protected.resolve() or (path.exists() and protected.exists() and path.samefile(protected)):
            raise ValueError('Report would overwrite an input, including a hard link')
    return path

FIELDS=('bFamilyType','bSerifStyle','bWeight','bProportion','bContrast',
        'bStrokeVariation','bArmStyle','bLetterForm','bMidline','bXHeight')


def check(rows):
    from fontTools.ttLib import TTFont
    if not isinstance(rows,list) or not rows: raise ValueError('Expected a non-empty list of binary expectations')
    results=[];seen=set()
    for row in rows:
        path=Path(row['path']).resolve(strict=True)
        if str(path) in seen: raise ValueError('Duplicate binary in expectations')
        seen.add(str(path));expected=row['panose'];validate(expected)
        with TTFont(path,lazy=True) as font:
            if 'OS/2' not in font: raise ValueError('Missing OS/2: '+str(path))
            p=font['OS/2'].panose;actual=[int(getattr(p,k)) for k in FIELDS]
            defaults={a.axisTag:float(a.defaultValue) for a in font['fvar'].axes} if 'fvar' in font else None
            if defaults is not None and 'default_axes' not in row:
                raise ValueError('Variable binary requires explicit default_axes expectation: '+str(path))
            expected_defaults=row.get('default_axes')
            ok=actual==expected and defaults==expected_defaults
            results.append({'path':str(path),'actual':actual,'expected':expected,
                            'default_axes':defaults,'expected_default_axes':expected_defaults,'ok':ok})
    return {'ok':all(r['ok'] for r in results),'files':results}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('expectations',type=Path);parser.add_argument('--out',type=Path)
    args=parser.parse_args();rows=json.loads(args.expectations.read_text())
    if args.out: report_path(args.out,args.expectations,rows)
    result=check(rows)
    text=json.dumps(result,ensure_ascii=False,indent=2)
    if args.out: args.out.write_text(text+'\n')
    print(text)
    raise SystemExit(0 if result['ok'] else 1)

#!/usr/bin/env python3
"""Standalone visual PANOSE report. Python standard library; no fonts/PDF/network.

Renders captured native contours, never arbitrary SVG/HTML or external images.
Does not classify, measure, write a font, or certify an optical decision.
"""
import argparse
import hashlib
import html
import json
import math
from datetime import datetime, timezone
from pathlib import Path

from panose_rules import SCHEMA, validate


def esc(value):
    return html.escape(str(value), quote=True)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def text(value):
    return isinstance(value, str) and bool(value.strip())


def number(value):
    require(type(value) in (int, float) and math.isfinite(value), 'Non-finite coordinate')
    return float(value)


def fmt(value):
    return format(number(value), '.8g')


def file_hash(path):
    path = Path(path)
    if path.is_file():
        return hashlib.sha256(path.read_bytes()).hexdigest()
    require(path.is_dir(), 'Missing source/candidate: ' + str(path))
    entries = []
    for p in sorted(path.rglob('*')):
        require(not p.is_symlink(), 'Symlink inside source package')
        if p.is_file():
            entries.append([p.relative_to(path).as_posix(), hashlib.sha256(p.read_bytes()).hexdigest()])
    return hashlib.sha256(json.dumps(entries, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def read_json(path, schema):
    obj = json.loads(Path(path).read_text(encoding='utf-8'))
    require(obj.get('schema') == schema, 'Wrong schema: ' + str(path))
    return obj


def meaningful(value):
    if text(value):
        return True
    if type(value) in (int, float):
        return math.isfinite(value)
    if isinstance(value, dict):
        return any(meaningful(v) for v in value.values())
    if isinstance(value, list):
        return any(meaningful(v) for v in value)
    return False


def path_data(record):
    """Only the four native Bezier element types, finite numeric coordinates."""
    commands = []
    for kind, coords in record['elements']:
        require(type(kind) is int and kind in (0, 1, 2, 3), 'Invalid path command')
        require(len(coords) == (1, 1, 3, 0)[kind], 'Invalid path coordinates')
        for point in coords:
            require(len(point) == 2, 'Invalid point')
        commands.append('MLCZ'[kind] + ' '.join(','.join(fmt(x) for x in p) for p in coords))
    return ' '.join(commands)


def proof_svg(visual, sample, upm):
    glyphs = visual.get('glyphs')
    require(isinstance(glyphs, list) and 1 <= len(glyphs) <= 12
            and all(text(g) for g in glyphs), 'Each visual needs 1–12 explicit glyph names')
    require(len(set(glyphs)) == len(glyphs), 'Duplicate glyph in visual')
    records = []
    ymin, ymax = 0.0, 0.0
    for name in glyphs:
        require(name in sample['glyphs'], 'Glyph not captured: ' + name)
        r = sample['glyphs'][name]
        if not r.get('missing'):
            x, y, w, h = [number(n) for n in r['bounds']]
            require(w >= 0 and h >= 0, 'Invalid bounds')
            ymin, ymax = min(ymin, y), max(ymax, y+h)
        records.append((name, r))
    # Fit the selected ink while retaining the real baseline and a common scale.
    # A short symbol should not shrink into an otherwise empty em-square.
    ymax = max(ymax, ymin + upm*.25)
    pad = upm * .08
    top, bottom = -ymax - pad, -ymin + pad
    height, cursor, pieces, visible = bottom-top+pad*.7, pad, [], 0
    for name, r in records:
        if r.get('missing'):
            width, shift = upm * .65, 0
            pieces.append(f'<text x="{fmt(cursor)}" y="{fmt(top+height/2)}" font-size="{fmt(upm*.05)}" fill="#9a5d22">Glifo ausente</text>')
        else:
            x, y, w, h = [number(n) for n in r['bounds']]
            advance = number(r['advance'])
            left, right = min(0, x), max(advance, x+w)
            width = max(right-left, upm*.25)
            shift = cursor-left
            d = path_data(r)
            visible += bool(d and w > 0 and h > 0)
            pieces.append(f'<path d="M{fmt(cursor)},{fmt(0)}h{fmt(width)}" stroke="#d7cec1" stroke-width="2"/>')
            pieces.append(f'<path d="{d}" transform="translate({fmt(shift)},0) scale(1,-1)" fill="#241f20" fill-rule="nonzero"/>')
            if not d:
                pieces.append(f'<text x="{fmt(cursor)}" y="{fmt(-upm*.3)}" font-size="{fmt(upm*.045)}" fill="#736b67">Sin contorno · avance {fmt(advance)}</text>')
            for line in visual.get('lines', []):
                require(line.get('glyph') in glyphs, 'Annotation glyph outside visual')
                if line['glyph'] != name:
                    continue
                require(len(line['from']) == len(line['to']) == 2 and text(line.get('label')), 'Invalid annotation')
                x1, y1 = [number(v) for v in line['from']]
                x2, y2 = [number(v) for v in line['to']]
                require(left-pad <= min(x1,x2) <= max(x1,x2) <= right+pad
                        and ymin-pad <= min(y1,y2) <= max(y1,y2) <= ymax+pad, 'Annotation outside drawing area')
                pieces.append(f'<path d="M{fmt(shift+x1)},{fmt(-y1)}L{fmt(shift+x2)},{fmt(-y2)}" stroke="#b13b32" stroke-width="{fmt(upm*.004)}"/>')
                for xx, yy in [(x1,y1),(x2,y2)]:
                    pieces.append(f'<circle cx="{fmt(shift+xx)}" cy="{fmt(-yy)}" r="{fmt(upm*.006)}" fill="#b13b32"/>')
                # Label below the drawing avoids implying unmeasured geometry.
            if visual.get('show_advances'):
                pieces.append(f'<path d="M{fmt(shift)},0v{fmt(-upm*.05)}M{fmt(shift+advance)},0v{fmt(-upm*.05)}" stroke="#b13b32" stroke-width="3"/>')
        label = name + (f" · {fmt(r['advance'])} u" if visual.get('show_advances') and not r.get('missing') else '')
        pieces.append(f'<text x="{fmt(cursor+width/2)}" y="{fmt(bottom+pad*.25)}" text-anchor="middle" font-size="{fmt(upm*.045)}" fill="#736b67">{esc(label)}</text>')
        cursor += width + pad
    title = ' / '.join(glyphs) + ' · ' + visual['sample']
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{esc(title)}" '
           f'viewBox="0 {fmt(top)} {fmt(cursor)} {fmt(height)}"><title>{esc(title)}</title>'
           + ''.join(pieces) + '</svg>')
    annotations = ' · '.join(esc(line['glyph'] + ': ' + line['label']) for line in visual.get('lines', []))
    return svg, visible, annotations


def format_evidence(value):
    if isinstance(value, dict):
        return '<dl class="evidence">' + ''.join(
            f'<dt>{esc(k)}</dt><dd>{format_evidence(v)}</dd>' for k,v in value.items()) + '</dl>'
    if isinstance(value, list):
        return esc(json.dumps(value, ensure_ascii=False))
    if type(value) is float:
        return esc(format(value, '.6g'))
    return esc('Sin dato' if value is None else value)


def origin_info(origin, samples):
    require(isinstance(origin, dict) and origin.get('sample') in samples
            and text(origin.get('basis')), 'Missing captured variable origin')
    require(isinstance(origin.get('default_axes'), dict) and origin['default_axes'], 'Missing default axes')
    for tag, value in origin['default_axes'].items():
        require(text(tag) and len(tag) == 4, 'Invalid axis tag')
        number(value)
    axes = ' · '.join(f'{esc(k)} {fmt(v)}' for k,v in origin['default_axes'].items())
    return f'<aside><b>Origen variable: {axes}</b><br>{esc(origin["sample"])} · {esc(origin["basis"])}</aside>'


def build_report(plan, inventories, receipt=None, verified=None, title=None):
    require(plan.get('schema') == 'glyphs-panose-plan/1' and inventories, 'Missing plan/inspection')
    require(file_hash(plan['source']) == plan['source_sha256'], 'Source changed since inspection')
    samples, owners = {}, {}
    first = inventories[0]
    for inv in inventories:
        require(inv.get('schema') == 'glyphs-panose-inspection/1', 'Wrong inspection schema')
        for key in ('source', 'source_sha256', 'family'):
            require(inv[key] == plan[key], 'Inspection/plan mismatch: ' + key)
        for key in ('owners', 'protected_sha256', 'upm'):
            require(inv[key] == first[key], 'Inspections disagree: ' + key)
        for sample in inv.get('samples', []):
            key = sample['sample']
            require(key not in samples, 'Duplicate sample: combine its glyph capture in one inspection')
            samples[key] = sample
    owners = {o['target']: o for o in first['owners']}
    upm = number(first['upm'])
    require(upm > 0, 'Invalid UPM')
    changes = plan.get('changes', [])
    require(changes, 'Empty plan')
    require(len({c['target'] for c in changes}) == len(changes), 'Duplicate target')
    require((receipt is None) == (verified is None), 'Provide both receipt and independent reinspection, or neither')
    status = 'Propuesta · sin aplicar'
    if receipt is not None:
        require(receipt.get('schema') == 'glyphs-panose-receipt/1'
                and verified.get('schema') == 'glyphs-panose-inspection/1', 'Wrong verification schema')
        for key in ('source', 'source_sha256'):
            require(receipt[key] == plan[key], 'Receipt/plan mismatch: '+key)
        require(file_hash(receipt['output']) == receipt['output_sha256'], 'Candidate changed after save')
        require(verified['source'] == receipt['output'] and verified['source_sha256'] == receipt['output_sha256'], 'Reinspection is not this candidate')
        require(first['protected_sha256'] == receipt['protected_sha256'] == verified['protected_sha256'], 'Protected font data changed')
        require({c['target']:c['values'] for c in receipt['changes']} == {c['target']:c['values'] for c in changes}, 'Receipt values differ')
        checked = {o['target']: o for o in verified['owners']}
        for c in changes:
            require(checked.get(c['target'], {}).get('parameters') ==
                    [{'name':'panose','value':c['values'],'active':True}], 'Persisted values differ')
        status = 'Configurado · relectura verificada'
    sections, nav, count, gaps = [], [], 0, 0
    for index, change in enumerate(changes):
        target = change['target']
        require(target in owners and change['expected_owner'] == owners[target], 'Wrong owner descriptor')
        values = change['values']
        labels = validate(values)
        fields = SCHEMA[str(values[0])]['fields'] if values[0] in (2,3,4,5) else [
            {'name':'Family Kind' if i == 0 else 'Campo sin clasificación'} for i in range(10)]
        owner = owners[target]
        origin = change.get('variable_default_evidence')
        variable = target != 'font' and owner.get('type', 0) != 0
        subtitle = origin_info(origin, samples) if variable else ''
        allowed_sample = origin['sample'] if variable else (target if target != 'font' else None)
        inherited = {}
        if target == 'font':
            for key, o in owners.items():
                if key != 'font' and o.get('type',0) != 0 and o.get('active') and not any(p['active'] for p in o['parameters']) and key not in {c['target'] for c in changes}:
                    default = plan.get('variable_defaults', {}).get(key)
                    subtitle += f'<p>Hereda {esc(key)} · {esc(o["name"])}</p>' + origin_info(default, samples)
                    inherited[key] = default['sample']
        decisions = change.get('decisions', [])
        require(len(decisions) == 10, 'Ten decisions required')
        nav.append(f'<a href="#style-{index}">{esc(owner["name"])} <small>{esc(target)}</small></a>')
        sections.append(f'<section id="style-{index}" class="style"><header class="style-head"><div><p class="eyebrow">{esc(target)}</p><h2>{esc(owner["name"])}</h2></div><code class="vector">{" · ".join(map(str,values))}</code></header>{subtitle}')
        sections.append('<div class="column-head"><span>Valor PANOSE</span><span>Decisión tomada</span><span>Prueba visual</span></div>')
        for n, (value, label, field, d) in enumerate(zip(values,labels,fields,decisions),1):
            require(type(d.get('position')) is int and d['position'] == n
                    and type(d.get('value')) is int and d['value'] == value, 'Decision/value mismatch')
            require(d.get('basis') in ('measured','visual','no-fit','unknown','user-specified') and meaningful(d.get('evidence')), 'Invalid decision evidence')
            require(d['basis'] != 'unknown' or value == 0, 'Unknown needs 0')
            require(d['basis'] != 'no-fit' or value == 1, 'No Fit needs 1')
            require(value != 0 or d['basis'] in ('unknown','user-specified'), 'Any needs unknown explanation')
            require(value != 1 or d['basis'] in ('no-fit','user-specified'), 'No Fit needs explanation')
            require(text(d.get('explanation')) and text(d.get('rule')), 'Each field needs explanation and rule for its reader')
            visuals = d.get('visuals', [])
            require(isinstance(visuals,list) and (visuals or text(d.get('visual_gap'))), 'Missing visuals or explicit gap')
            figures, used_samples = [], set()
            for v in visuals:
                require(v.get('sample') in samples and text(v.get('caption')), 'Unknown visual sample or missing caption')
                require(allowed_sample is None or v['sample'] == allowed_sample, 'Visual belongs to another style/origin')
                svg, visible, annotations = proof_svg(v, samples[v['sample']], upm)
                require(visible or text(d.get('visual_gap')), 'Empty proof requires an explicit gap')
                require(not any(samples[v['sample']]['glyphs'][g].get('missing') for g in v['glyphs'])
                        or text(d.get('visual_gap')), 'Missing glyph requires an explicit visual gap')
                count += 1
                used_samples.add(v['sample'])
                figures.append(f'<figure>{svg}<figcaption>{esc(v["caption"])}<small>{esc(v["sample"])} · escala común en esta imagen · unidades de fuente</small>{"<small class=red>"+annotations+"</small>" if annotations else ""}</figcaption></figure>')
            require(not inherited or set(inherited.values()) <= used_samples or text(d.get('visual_gap')), 'Missing visual evidence of inherited variable origin')
            if text(d.get('visual_gap')):
                gaps += 1
                figures.append(f'<p class="gap"><b>Prueba visual incompleta</b><br>{esc(d["visual_gap"])}</p>')
            basis = {'measured':'Medido','visual':'Observado','no-fit':'No encaja / normativo','unknown':'Evidencia insuficiente','user-specified':'Indicado por el usuario'}[d['basis']]
            confidence_names = {'high':'alta','medium':'media','low':'baja'}
            confidence = ' · confianza ' + esc(confidence_names.get(d['confidence'], d['confidence'])) if text(d.get('confidence')) else ''
            sections.append(f'<article class="decision" id="field-{index}-{n}"><div class="value"><span class="position">{n:02d} / {esc(field["name"])}</span><b class="number">{value}</b><h3>{esc(label)}</h3></div><div class="reason"><span class="badge">{basis}{confidence}</span><p>{esc(d["explanation"])}</p><p class="rule"><b>Criterio</b><br>{esc(d["rule"])}</p><details><summary>Medidas y evidencia registradas</summary>{format_evidence(d["evidence"])}</details></div><div class="proofs">{"".join(figures)}</div></article>')
        sections.append('</section>')
    provenance = {'fuente': plan['source'], 'sha256_fuente':plan['source_sha256'],
                  'datos_protegidos':first['protected_sha256'], 'motor_Glyphs':first.get('app_version'),
                  'salida': receipt['output'] if receipt else None,
                  'sha256_salida': receipt['output_sha256'] if receipt else None}
    heading = title or plan['family']
    generated = datetime.now(timezone.utc).isoformat(timespec='seconds')
    result = f'''<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src data:; base-uri 'none'; form-action 'none'">
<title>{esc(heading)} · Informe PANOSE</title><style>{CSS}</style></head><body>
<main><header class="hero"><p class="eyebrow">GLYPHS / PANOSE · INFORME VISUAL</p><h1>{esc(heading)}</h1>
<p class="intro">Cada valor, su criterio y el dibujo que permite revisarlo.</p>
<div class="status"><b>{status}</b><span>{len(changes)} destinos · {len(changes)*10} decisiones · {count} imágenes · {gaps} campos con prueba incompleta</span></div>
<p class="scope">Los contornos proceden de la inspección nativa. Este informe documenta el juicio del agente; no certifica por sí solo su corrección óptica. No verifica binarios exportados.</p></header>
<nav aria-label="Estilos">{''.join(nav)}</nav>{''.join(sections)}
<footer><details><summary>Procedencia y verificación</summary>{format_evidence(provenance)}</details>
<p>Generado {esc(generated)} · SVG integrado · sin dependencias externas · trazos rojos: anotaciones declaradas por el agente.</p></footer></main></body></html>'''
    return result


CSS = '''
:root{color-scheme:light;--ink:#282124;--muted:#73686d;--line:#ded5cd;--paper:#faf7f1;--accent:#66304e}
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}main{max-width:1480px;padding:64px 48px 32px;margin:auto}.eyebrow{font-size:11px;letter-spacing:.14em;font-weight:700;color:var(--accent);margin:0 0 16px}h1{font-size:clamp(36px,5vw,68px);letter-spacing:-.05em;line-height:1.04;margin:0 0 20px;overflow-wrap:anywhere}h2{font-size:28px;letter-spacing:-.025em;margin:0}h3{font-size:18px;line-height:1.3;margin:0}.intro{font-size:21px;margin:0 0 30px}.status{border-top:1px solid var(--ink);padding-top:18px;display:flex;justify-content:space-between;gap:15px;flex-wrap:wrap}.status b{color:var(--accent)}.status span,.scope{font-size:13px;color:var(--muted)}.scope{max-width:800px;margin:20px 0 36px}nav{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:56px}nav a{border:1px solid var(--line);border-radius:4px;padding:10px 16px;color:inherit;text-decoration:none;background:#fff9}nav a:hover{border-color:var(--accent)}small{display:block;color:var(--muted);font-size:11px;margin-top:4px}.style{margin-bottom:60px;scroll-margin-top:24px}.style-head{display:flex;justify-content:space-between;gap:20px;align-items:end;flex-wrap:wrap;padding-bottom:24px}.style-head .eyebrow{margin-bottom:8px}.vector{font-size:17px;color:var(--accent);overflow-wrap:anywhere}.column-head,.decision{display:grid;grid-template-columns:160px minmax(240px,.85fr) minmax(300px,1.3fr);gap:30px}.column-head{border-top:2px solid var(--ink);padding:15px 0;font-size:11px;text-transform:uppercase;letter-spacing:.12em;color:var(--muted)}.decision{border-top:1px solid var(--line);padding:30px 0;scroll-margin-top:24px}.position{font-size:11px;color:var(--muted);display:block}.number{font-size:62px;letter-spacing:-.05em;font-weight:500;line-height:1.25;color:var(--accent);display:block;margin:10px 0}.badge{display:inline-block;font-size:10px;letter-spacing:.025em;padding:4px 8px;background:#ece5eb;color:var(--accent);border-radius:3px}.reason p{margin:16px 0}.rule{font-size:13px;color:var(--muted)}.rule b{font-size:10px;text-transform:uppercase;letter-spacing:.09em}details{font-size:12px;margin:18px 0}summary{cursor:pointer;color:var(--muted);padding:6px 0}.evidence{display:grid;grid-template-columns:minmax(80px,.7fr) minmax(100px,1.3fr);gap:8px 14px;overflow-wrap:anywhere}.evidence dt{color:var(--muted)}.evidence dd{margin:0}.evidence .evidence{display:block}.evidence .evidence dd{margin-bottom:8px}figure{margin:0 0 16px;padding:18px 18px 14px;background:#fff;border:1px solid #e9e1d8;border-radius:4px}svg{display:block;width:100%;height:auto;max-height:300px;min-height:140px}figcaption{font-size:12px;margin-top:12px;color:#4e4548}aside,.gap{padding:18px;background:#f2e9db;font-size:13px;border-left:3px solid #a17335}.gap{margin:0 0 16px}.red{color:#b13b32}footer{border-top:1px solid var(--ink);padding-top:18px;font-size:11px;color:var(--muted)}footer .evidence{max-width:950px}article,figure{break-inside:avoid}a:focus-visible,summary:focus-visible{outline:2px solid var(--accent);outline-offset:4px}
@media(max-width:1000px){main{padding:36px 24px}.column-head,.decision{grid-template-columns:110px 1fr;gap:20px}.column-head span:last-child{display:none}.proofs{grid-column:2}.number{font-size:50px}}
@media(max-width:580px){main{padding:28px 18px}.column-head{display:none}.decision{display:block}.value{margin-bottom:18px}.number{display:inline-block;vertical-align:middle;margin:0 16px 0 0}.value h3{display:inline-block;max-width:75%;vertical-align:middle}.proofs{margin-top:22px}.vector{font-size:13px}nav{margin-bottom:32px}.evidence{grid-template-columns:1fr 1.4fr}.intro{font-size:18px}}
@media print{main{padding:0;max-width:none}body{font-size:11px}h1{font-size:32px}nav{display:none}.column-head,.decision{grid-template-columns:90px 1fr 1.2fr;gap:16px}.proofs{grid-column:auto}.number{font-size:36px}.decision{padding:18px 0}.hero{break-after:avoid}.scope{font-size:10px}svg{min-height:90px;max-height:180px}figure{padding:10px}details{font-size:10px}}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan', required=True)
    parser.add_argument('--inventory', action='append', required=True)
    parser.add_argument('--receipt')
    parser.add_argument('--verified', help='Independent CLI inspect of saved candidate')
    parser.add_argument('--title')
    parser.add_argument('--out', required=True, help='New standalone .html file; never overwritten')
    parser.add_argument('--no-memory', action='store_true', help='Do not record this run in private memory')
    parser.add_argument('--memory-root', help='Explicit private memory outside the skill')
    parser.add_argument('--memory-actor', default='agent:unverified')
    parser.add_argument('--synthetic', action='store_true', help='Ad hoc QA; only allowed in a test memory')
    a = parser.parse_args()
    plan = read_json(a.plan, 'glyphs-panose-plan/1')
    inventories = [read_json(p, 'glyphs-panose-inspection/1') for p in a.inventory]
    receipt = read_json(a.receipt, 'glyphs-panose-receipt/1') if a.receipt else None
    verified = read_json(a.verified, 'glyphs-panose-inspection/1') if a.verified else None
    out = Path(a.out).absolute()
    require(out.suffix.lower() == '.html' and not out.exists() and not out.is_symlink(), 'Output must be a new .html file')
    protected = [Path(plan['source']).resolve()]
    if receipt:
        protected.append(Path(receipt['output']).resolve())
    require(not any(p == out.resolve() or p in out.resolve().parents for p in protected), 'Report cannot be inside a source/candidate package')
    report = build_report(plan, inventories, receipt, verified, a.title)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open('x', encoding='utf-8') as f:
        f.write(report)
    result = {'report':str(out), 'bytes':out.stat().st_size, 'standalone':True}
    result['memory'] = {'status':'disabled'}
    if not a.no_memory:
        try:
            from memory import resolve_root, ingest_report
            root = resolve_root(a.memory_root)
            if root is not None:
                result['memory'] = ingest_report(root, a.plan, a.inventory, a.memory_actor, a.synthetic)
        except Exception as error:
            # The report remains usable. A failed private write must be visible.
            result['memory'] = {'status':'failed', 'error':str(error),
                                'recovery':'Fix memory and run memory.py ingest-report with the same inputs'}
    print(json.dumps(result))
    if result['memory']['status'] == 'failed':
        raise SystemExit(2)


if __name__ == '__main__':
    main()

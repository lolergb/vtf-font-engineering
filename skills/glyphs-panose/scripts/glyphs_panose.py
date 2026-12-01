"""Run through glyphs-cli: glyphs run THIS_SCRIPT -i SOURCE -- inspect|apply ...

Reads the exact -i source. Applies only PANOSE, always into a new native copy.
No live-document edits, overwrites, automatic exports, PDF reads or network.
"""
import argparse
import hashlib
import html
import json
import math
import os
from pathlib import Path
import sys

from panose_rules import validate

PARAMETERS = ('panose', 'openTypeOS2Panose')
CONTROLS = ['H','E','I','O','o','S','J','M','A','Aring','C','V','x','D','a','g','b','d','h','n','space']


def sha(path):
    path = Path(path).resolve(strict=True)
    if path.is_file(): return hashlib.sha256(path.read_bytes()).hexdigest()
    entries=[]
    for p in sorted(path.rglob('*')):
        if p.is_symlink(): raise ValueError('Package contains a symlink: ' + str(p))
        if p.is_file(): entries.append([p.relative_to(path).as_posix(),hashlib.sha256(p.read_bytes()).hexdigest()])
    return digest(entries)


def plain(value):
    if value is None or isinstance(value,(str,int,float,bool)): return value
    if hasattr(value,'items'): return {str(k):plain(v) for k,v in value.items()}
    if isinstance(value,bytes): return {'bytes_hex':value.hex()}
    if hasattr(value,'__iter__'): return [plain(v) for v in value]
    # Property-list dates and native scalar wrappers have stable string forms.
    return str(value)


def digest(value):
    return hashlib.sha256(json.dumps(plain(value),sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()


def same_location(a,b):
    a,b=Path(a),Path(b)
    return a.resolve()==b.resolve() or (a.exists() and b.exists() and a.samefile(b))


def inside(path,parent):
    return any(same_location(p,parent) for p in Path(path).resolve().parents)


def artifact_path(path, source, protected=(), directory=False):
    target=Path(path).absolute()
    resolved=target.resolve()
    for item in (source, *protected):
        item=Path(item).resolve()
        if same_location(resolved,item) or ((item.is_dir() or item.suffix=='.glyphspackage') and inside(resolved,item)):
            raise ValueError('Artifact would overwrite protected input: '+str(target))
    if target.is_symlink(): raise ValueError('Artifact destination is a symlink')
    if not directory and target.suffix!='.json': raise ValueError('Reports must use a .json filename')
    if directory and target.exists(): raise ValueError('Use a new proof directory to preserve previous artifacts')
    return target


def serialized(font, strip_panose=False):
    fn=getattr(font,'propertyListValueFormat_error_',None)
    if fn is None: raise RuntimeError('This engine lacks the tested native serialization API; do not skip integrity checking')
    value,error=fn(font.formatVersion,None)
    if error is not None or value is None: raise RuntimeError('Cannot serialize native font: '+str(error))
    result=plain(value)
    if strip_panose:
        owners=[result]+result.get('instances',[])+result.get('fontMaster',[])
        for owner in owners:
            if 'customParameters' in owner:
                kept=[p for p in owner['customParameters'] if p.get('name') not in PARAMETERS]
                if kept: owner['customParameters']=kept
                else: del owner['customParameters']
    return result


def cp_records(owner):
    return [{'name':str(p.name),'value':plain(p.value),'active':bool(getattr(p,'active',True))}
            for p in owner.customParameters if str(p.name) in PARAMETERS]


def owner_map(font):
    return {'font':font,**{f'instance:{n}':i for n,i in enumerate(font.instances)}}


def descriptor(key, owner):
    value={'target':key,'parameters':cp_records(owner)}
    if key=='font': value['name']=str(owner.familyName)
    else:
        value.update(name=str(owner.name),axes=[float(v) for v in owner.axes],
                     type=int(owner.type),active=bool(owner.active))
    return value


def export_context(owner):
    # Keep axis mapping, variable ranges and export overrides visible to the agent.
    external=getattr(owner,'externalAxesValues',None)
    return {'external_axes':[float(v) for v in external] if external is not None else None,
            'custom_parameters':[{'name':str(p.name),'value':plain(p.value),
                                  'active':bool(getattr(p,'active',True))}
                                 for p in owner.customParameters]}


def bind(args):
    from GlyphsApp import Glyphs
    if not os.environ.get('GLYPHS_HEADLESS'):
        raise RuntimeError('This helper is CLI-only; do not run it in the live Macro Panel')
    source=Path(args.source).resolve(strict=True)
    if source.suffix not in ('.glyphs','.glyphspackage'): raise ValueError('Expected native Glyphs source')
    font=globals().get('Font')
    if font is None or not font.filepath or not same_location(font.filepath,source):
        raise ValueError('Exactly one -i source must match --source; never select the active font')
    return font,source,sha(source)


def path_record(layer):
    # Resolve components and corners only in a detached layer copy.
    layer_copy=layer.copy(); layer_copy.parent=layer.parent
    path=layer_copy.completeBezierPath
    commands=[]; elements=[]
    if path is None or path.elementCount()==0:
        return {'advance':float(layer.width),'bounds':[0.,0.,0.,0.],'elements':[],'svg_d':''}
    for i in range(path.elementCount()):
        kind,pts=path.elementAtIndex_associatedPoints_(i)
        count={0:1,1:1,2:3,3:0}.get(int(kind))
        if count is None: raise ValueError('Unsupported native Bezier element')
        coords=[[float(pts[j].x),float(pts[j].y)] for j in range(count)]
        elements.append([int(kind),coords])
        commands.append(['M','L','C','Z'][int(kind)]+ ' '.join(f'{x:.8g},{y:.8g}' for x,y in coords))
    b=path.bounds()
    return {'advance':float(layer.width),'bounds':[float(b.origin.x),float(b.origin.y),float(b.size.width),float(b.size.height)],
            'elements':elements,'svg_d':' '.join(commands)}


def render_svg(name, record, out):
    x,y,w,h=record['bounds'];pad=max(w,h,100)*.1
    out.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x-pad} {-y-h-pad} {w+2*pad} {h+2*pad}">'
                   f'<title>{html.escape(name)}</title><rect x="{x-pad}" y="{-y-h-pad}" width="{w+2*pad}" height="{h+2*pad}" fill="white"/>'
                   f'<g transform="scale(1,-1)"><path d="{record["svg_d"]}" fill="black" fill-rule="nonzero"/></g></svg>')


def render_png(record, out):
    from AppKit import (NSBitmapImageRep, NSGraphicsContext, NSColor, NSRectFill,
                        NSAffineTransform, NSBezierPath, NSPNGFileType)
    size=900
    rep=NSBitmapImageRep.alloc().initWithBitmapDataPlanes_pixelsWide_pixelsHigh_bitsPerSample_samplesPerPixel_hasAlpha_isPlanar_colorSpaceName_bytesPerRow_bitsPerPixel_(
        None,size,size,8,4,True,False,'NSDeviceRGBColorSpace',0,0)
    context=NSGraphicsContext.graphicsContextWithBitmapImageRep_(rep)
    NSGraphicsContext.saveGraphicsState()
    try:
        NSGraphicsContext.setCurrentContext_(context)
        NSColor.whiteColor().set();NSRectFill(((0,0),(size,size)))
        x,y,w,h=record['bounds'];scale=780/max(w,h,1)
        transform=NSAffineTransform.transform()
        transform.translateXBy_yBy_((size-w*scale)/2-x*scale,(size-h*scale)/2-y*scale)
        transform.scaleBy_(scale);transform.concat()
        path=NSBezierPath.bezierPath()
        for kind,coords in record['elements']:
            if kind==0:path.moveToPoint_(tuple(coords[0]))
            elif kind==1:path.lineToPoint_(tuple(coords[0]))
            elif kind==2:path.curveToPoint_controlPoint1_controlPoint2_(tuple(coords[2]),tuple(coords[0]),tuple(coords[1]))
            else:path.closePath()
        NSColor.blackColor().set();path.fill()
    finally: NSGraphicsContext.restoreGraphicsState()
    data=rep.representationUsingType_properties_(NSPNGFileType,{})
    if data is None or not data.writeToFile_atomically_(str(out),True):
        raise RuntimeError('Could not render native PNG')


def inspect(args):
    from GlyphsApp import Glyphs
    font,source,source_sha=bind(args)
    artifact_path(args.out,source)
    if args.proofs: artifact_path(args.proofs,source,directory=True)
    result={'schema':'glyphs-panose-inspection/1','source':str(source),'source_sha256':source_sha,
            'family':str(font.familyName),'upm':font.upm,'app_version':str(Glyphs.versionString),
            'app_build':str(Glyphs.buildNumber),'format_version':int(font.formatVersion),
            'owners':[descriptor(k,v) for k,v in owner_map(font).items()],
            'masters':[{'id':str(m.id),'name':str(m.name),'axes':[float(v) for v in m.axes],
                        'cap_height':float(m.capHeight),'x_height':float(m.xHeight),
                        'italic_angle':float(m.italicAngle),'parameters':cp_records(m)} for m in font.masters],
            'variable_origin':plain(font.customParameters['Variable Font Origin']),
            'protected_sha256':digest(serialized(font,True)), 'samples':[]}
    result['axes']=[{'name':str(a.name),'tag':str(a.axisTag),'id':str(a.axisId)} for a in font.axes]
    result['export_context']={k:export_context(o) for k,o in owner_map(font).items()}
    result['export_context'].update({'master:'+str(m.id):export_context(m) for m in font.masters})
    controls=list(dict.fromkeys(args.glyphs or CONTROLS))
    for sample in args.sample or []:
        if sample.startswith('master:'):
            master_id=sample.split(':',1)[1]
            if master_id not in {str(m.id) for m in font.masters}: raise ValueError('Unknown master')
            sample_font=font
            def layer_for(g): return g.layers[master_id]
        elif sample.startswith('instance:'):
            owner=owner_map(font).get(sample)
            if owner is None or int(owner.type)!=0: raise ValueError('Select a static instance to measure; resolve variable origin explicitly')
            sample_font=owner.interpolatedFont
            if sample_font is None: raise ValueError('Native interpolation failed')
            def layer_for(g): return g.layers[0]
        else: raise ValueError('Sample must be master:ID or instance:INDEX')
        captured={}; widths=[]
        for g in sample_font.glyphs:
            if bool(g.export):
                layer=layer_for(g)
                if layer is not None:
                    widths.append({'glyph':str(g.name),'category':str(g.category),'advance':float(layer.width)})
        for name in controls:
            g=sample_font.glyphs[name]
            if g is None: captured[name]={'missing':True};continue
            layer=layer_for(g)
            if layer is None: captured[name]={'missing':True};continue
            captured[name]=path_record(layer)
            if args.proofs:
                directory=Path(args.proofs)/sample.replace(':','-'); directory.mkdir(parents=True,exist_ok=True)
                safe_name=hashlib.sha256(name.encode()).hexdigest()[:8]+'-'+''.join(c if c.isalnum() or c in '-._' else '_' for c in name)
                render_svg(name,captured[name],directory/(safe_name+'.svg'))
                captured[name]['proof']=str((directory/(safe_name+'.svg')).resolve())
                render_png(captured[name],directory/(safe_name+'.png'))
                captured[name]['proof_png']=str((directory/(safe_name+'.png')).resolve())
        result['samples'].append({'sample':sample,'glyphs':captured,'exported_advances':widths})
    if sha(source)!=source_sha: raise ValueError('Source changed during inspection')
    write_json(args.out,result)


def write_json(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')


def meaningful_evidence(value):
    if isinstance(value,str): return bool(value.strip())
    if isinstance(value,dict): return bool(value) and any(meaningful_evidence(v) for v in value.values())
    if isinstance(value,list): return any(meaningful_evidence(v) for v in value)
    return type(value) in (int,float) and math.isfinite(value)


def variable_evidence(value,font,owners):
    if not isinstance(value,dict): raise ValueError('Variable evidence must be an object with sample, default_axes and basis')
    samples={'master:'+str(m.id) for m in font.masters}
    samples.update(k for k,o in owners.items() if k!='font' and int(o.type)==0)
    if value.get('sample') not in samples: raise ValueError('Variable evidence needs an existing master or static sample')
    axes=value.get('default_axes')
    if not isinstance(axes,dict) or set(axes)!={str(a.axisTag) for a in font.axes}:
        raise ValueError('Variable default_axes must explicitly cover every font axis')
    if any(type(v) not in (int,float) or not math.isfinite(v) for v in axes.values()):
        raise ValueError('Variable defaults must be finite numeric coordinates')
    if not isinstance(value.get('basis'),str) or not value['basis'].strip():
        raise ValueError('Variable evidence needs a nonempty basis explaining the actual origin')


def apply(args):
    from GlyphsApp import GSFont
    font,source,source_sha=bind(args)
    plan=json.loads(Path(args.plan).read_text())
    if plan.get('schema')!='glyphs-panose-plan/1': raise ValueError('Unknown plan schema')
    if not same_location(plan['source'],source) or plan['source_sha256']!=source_sha:
        raise ValueError('Stale plan or wrong source; inspect again')
    if plan['family']!=str(font.familyName): raise ValueError('Family identity mismatch')
    output=Path(args.output).absolute()
    if output.exists() or output.is_symlink() or output.resolve()==source:
        raise ValueError('Output must be a new independent path; never overwrite a font')
    if output.suffix != source.suffix: raise ValueError('Preserve .glyphs/.glyphspackage format')
    if source.is_dir() and inside(output,source): raise ValueError('Output cannot be inside source package')
    artifact_path(args.receipt,source,protected=(output,args.plan))
    owners=owner_map(font);changes=plan.get('changes',[]);seen=set()
    if not changes: raise ValueError('Empty plan')
    checked=[]
    for change in changes:
        key=change['target']
        if key in seen or key not in owners: raise ValueError('Duplicate or unknown target '+key)
        seen.add(key);owner=owners[key]
        if descriptor(key,owner)!=change['expected_owner']: raise ValueError('Owner identity or prior parameters changed: '+key)
        vals=change['values'];labels=validate(vals)
        decisions=change.get('decisions',[])
        if len(decisions)!=10: raise ValueError('Provide one justified decision for each PANOSE field')
        for n,(value,d) in enumerate(zip(vals,decisions),1):
            if (type(d.get('position')) is not int or type(d.get('value')) is not int
                    or d.get('position')!=n or d.get('value')!=value
                    or not meaningful_evidence(d.get('evidence'))):
                raise ValueError('Missing field evidence')
            if d.get('basis') not in ('measured','visual','no-fit','unknown','user-specified'):
                raise ValueError('Unknown decision basis')
            if d['basis']=='unknown' and value!=0: raise ValueError('Unknown evidence must use Any (0)')
            if d['basis']=='no-fit' and value!=1: raise ValueError('No-fit evidence must use 1')
            if value==0 and d['basis'] not in ('unknown','user-specified'):
                raise ValueError('Any (0) must be identified as unknown or user-specified')
            if value==1 and d['basis'] not in ('no-fit','user-specified'):
                raise ValueError('No Fit (1) needs a no-fit explanation')
        if key!='font' and int(owner.type)!=0:
            variable_evidence(change.get('variable_default_evidence'),font,owners)
        checked.append((key,owner,vals,labels))
    # A font-level value also changes active variable exports that inherit it.
    if 'font' in seen:
        defaults=plan.get('variable_defaults',{})
        if not isinstance(defaults,dict): raise ValueError('variable_defaults must map variable targets to evidence')
        for key,owner in owners.items():
            if (key!='font' and key not in seen and int(owner.type)!=0 and bool(owner.active)
                    and not any(p['active'] for p in cp_records(owner))):
                variable_evidence(defaults.get(key),font,owners)
    if any(cp_records(m) for m in font.masters):
        raise ValueError('Master-level PANOSE present; resolve precedence explicitly before applying')
    before=digest(serialized(font,True))
    untouched={k:descriptor(k,o) for k,o in owners.items() if k not in seen}
    for key,owner,vals,labels in checked:
        # Normalize only the PANOSE aliases on this explicitly selected owner.
        for n in range(len(owner.customParameters)-1,-1,-1):
            if str(owner.customParameters[n].name) in PARAMETERS: del owner.customParameters[n]
        owner.customParameters['panose']=vals
        if cp_records(owner)!=[{'name':'panose','value':vals,'active':True}]:
            raise RuntimeError('PANOSE readback differs after setting '+key)
    if digest(serialized(font,True))!=before: raise RuntimeError('Protected font data changed; no output written')
    if any(descriptor(k,owners[k])!=v for k,v in untouched.items()): raise RuntimeError('Untargeted parameters changed')
    if sha(source)!=source_sha: raise ValueError('Source changed; no output written')
    output.parent.mkdir(parents=True,exist_ok=True)
    font.save(str(output),formatVersion=font.formatVersion,makeCopy=True)
    if not output.exists(): raise RuntimeError('Native save did not create the candidate')
    # A fresh glyphs-cli inspect command is also required for packages.
    reopened=False
    if output.is_file():
        check=GSFont(str(output))
        if digest(serialized(check,True))!=before: raise RuntimeError('Candidate failed round-trip preservation; do not integrate')
        for key,owner,vals,labels in checked:
            if cp_records(owner_map(check)[key])!=[{'name':'panose','value':vals,'active':True}]:
                raise RuntimeError('Candidate failed round-trip PANOSE check')
        reopened=True
    if sha(source)!=source_sha: raise RuntimeError('Source changed during output; do not integrate')
    write_json(args.receipt,{'schema':'glyphs-panose-receipt/1','source':str(source),'source_sha256':source_sha,
        'output':str(output),'output_sha256':sha(output),'protected_sha256':before,'roundtrip_checked':reopened,
        'changes':[{'target':k,'values':v,'labels':l} for k,o,v,l in checked],
        'binary_export_verified':False})
    print(json.dumps({'output':str(output),'changed_owners':len(checked),'roundtrip_checked':reopened}))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    subs=parser.add_subparsers(dest='command',required=True)
    p=subs.add_parser('inspect');p.add_argument('--source',required=True);p.add_argument('--out',required=True)
    p.add_argument('--sample',action='append');p.add_argument('--glyphs',nargs='+');p.add_argument('--proofs')
    p=subs.add_parser('apply');p.add_argument('--source',required=True);p.add_argument('--plan',required=True)
    p.add_argument('--output',required=True);p.add_argument('--receipt',required=True)
    args=parser.parse_args()
    (inspect if args.command=='inspect' else apply)(args)


if __name__=='__main__': main()

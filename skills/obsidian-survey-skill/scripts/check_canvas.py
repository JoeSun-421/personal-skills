#!/usr/bin/env python3
"""Read-only native Canvas audit. Usage: python3 check_canvas.py VAULT [--json]."""
import argparse
import json
import math
import re
from pathlib import Path

LINK=re.compile(r'\[\[([^\]|#^]+)(?:[|#^][^\]]*)?\]\]')
SKIP={'.obsidian','.git','.trash','.vaultcraft'}

def audit(root):
    root=Path(root).resolve()
    files=[p for p in root.rglob('*') if p.is_file() and not any(s in SKIP for s in p.relative_to(root).parts)]
    names={p.name for p in files}|{p.stem for p in files}|{p.relative_to(root).as_posix() for p in files}
    errors=[];counts={'canvases':0,'nodes':0,'edges':0,'markdown_notes':sum(p.suffix=='.md' for p in files)}
    def links(text,where):
        text=re.sub(r'```.*?```','',text,flags=re.S)
        text=re.sub(r'`[^`\n]*`','',text)
        for target in LINK.findall(text):
            target=target.rstrip('\\').strip()
            if target not in names and Path(target).name not in names:
                errors.append(f'{where}: unresolved wikilink {target}')
    def contains(g,n):
        return g['x']<=n['x'] and g['y']<=n['y'] and g['x']+g['width']>=n['x']+n['width'] and g['y']+g['height']>=n['y']+n['height']
    def overlap(a,b):
        return min(a['x']+a['width'],b['x']+b['width'])>max(a['x'],b['x']) and min(a['y']+a['height'],b['y']+b['height'])>max(a['y'],b['y'])
    for p in files:
        if p.suffix=='.md':links(p.read_text(),p.relative_to(root))
        if p.suffix!='.canvas':continue
        where=p.relative_to(root).as_posix();counts['canvases']+=1
        try:data=json.loads(p.read_text())
        except (ValueError,OSError) as e:errors.append(f'{where}: {e}');continue
        nodes=data.get('nodes');edges=data.get('edges')
        if not isinstance(nodes,list) or not isinstance(edges,list):errors.append(f'{where}: nodes and edges must be lists');continue
        counts['nodes']+=len(nodes);counts['edges']+=len(edges)
        ids=set();valid=[]
        for n in nodes:
            if not isinstance(n,dict):errors.append(f'{where}: node is not an object');continue
            ident=n.get('id')
            if not isinstance(ident,str) or not ident or ident in ids:errors.append(f'{where}: missing/duplicate node id {ident}')
            ids.add(ident)
            rect=all(isinstance(n.get(k),(int,float)) and not isinstance(n[k],bool) and math.isfinite(n[k]) for k in ('x','y','width','height'))
            if not rect or n.get('width',0)<=0 or n.get('height',0)<=0:errors.append(f'{where}/{ident}: invalid rectangle');continue
            if n.get('type') not in ('text','file','link','group'):errors.append(f'{where}/{ident}: unknown type')
            valid.append(n)
            if n.get('type')=='file':
                target=(root/n.get('file','')).resolve()
                if root not in target.parents or not target.is_file():errors.append(f'{where}/{ident}: missing or escaping file target')
            if n.get('type')=='text':links(n.get('text',''),f'{where}/{ident}')
        edgeids=set()
        for e in edges:
            ident=e.get('id')
            if not ident or ident in edgeids:errors.append(f'{where}: missing/duplicate edge id {ident}')
            edgeids.add(ident)
            if e.get('fromNode') not in ids or e.get('toNode') not in ids:errors.append(f'{where}/{ident}: missing edge endpoint')
            for side in ('fromSide','toSide'):
                if e.get(side) not in (None,'left','right','top','bottom'):errors.append(f'{where}/{ident}: invalid side')
        groups=[n for n in valid if n.get('type')=='group'];cards=[n for n in valid if n.get('type')!='group']
        for n in cards:
            for g in groups:
                if overlap(n,g) and not contains(g,n):errors.append(f'{where}/{n["id"]}: crosses group boundary {g["id"]}')
        for i,a in enumerate(cards):
            for b in cards[i+1:]:
                if overlap(a,b):errors.append(f'{where}: overlapping cards {a["id"]} / {b["id"]}')
    if not counts['canvases']:errors.append('No .canvas file found')
    return {'done':not errors,'counts':counts,'errors':sorted(set(errors))}

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('vault');ap.add_argument('--json',action='store_true');args=ap.parse_args()
    report=audit(args.vault)
    print(json.dumps(report,indent=2) if args.json else ('DONE' if report['done'] else 'NOT DONE')+'\n'+'\n'.join(report['errors'])+'\n'+str(report['counts']))
    raise SystemExit(0 if report['done'] else 1)

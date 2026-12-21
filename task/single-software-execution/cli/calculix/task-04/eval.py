#!/usr/bin/env python3
from __future__ import annotations

from pathlib import Path

ABS_TOL = 1e-6
REL_TOL = 1e-4


def is_result_artifact(path: Path) -> bool:
    name = path.name.lower()
    return (
        any(k in name for k in ("summary", "result", "report", "diagnosis"))
        or path.suffix.lower() in {".txt", ".csv", ".xy", ".result"}
    )


def is_nonempty_file(path: Path) -> bool:
    if not is_result_artifact(path):
        return path.exists() and path.is_file()
    return path.exists() and path.is_file() and path.stat().st_size > 0


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore")


def parse_csv_values(path: Path) -> list[str]:
    content = read_text(path).strip()
    if not content:
        return []
    return [p.strip() for p in content.split(",")]


def close_enough(actual: float, target: float) -> bool:
    limit = max(ABS_TOL, REL_TOL * max(1.0, abs(target)))
    return abs(actual - target) <= limit


def check_task(root: Path) -> bool:
    required = ['tie.inp', 'summary.txt']
    for rel in required:
        if not is_nonempty_file(root / rel):
            return False
    actual_parts = parse_csv_values(root / "summary.txt")
    expected_vals = [1.72835, 650736000000.0]

    if len(actual_parts) != len(expected_vals):
        return False

    try:
        actual_vals = [float(v) for v in actual_parts]
    except (TypeError, ValueError):
        return False

    for a, g in zip(actual_vals, expected_vals):
        if not close_enough(a, g):
            return False

    return True


def evaluate() -> int:
    root = Path("/home/user/Desktop")
    try:
        ok = check_task(root)
    except Exception:
        ok = False
    return 1 if ok else 0


def main() -> int:
    result = evaluate()
    print("True" if result == 1 else "False")
    return 0



def inp_blocks(text):
    blocks=[]
    for raw in text.splitlines():
        line=raw.strip()
        if not line or line.startswith('**'):continue
        if line.startswith('*'):
            fields=[x.strip() for x in line[1:].split(',')]
            options={}
            for field in fields[1:]:
                if '=' in field:
                    a,b=field.split('=',1);options[a.upper()]=b.upper()
                else:options[field.upper()]=True
            blocks.append((fields[0].upper(),options,[]))
        elif blocks:blocks[-1][2].append([x.strip() for x in line.split(',') if x.strip()])
    return blocks


def model_data(text):
    blocks=inp_blocks(text);nodes={};elements={};sets={};surfaces={}
    for kind,opt,rows in blocks:
        if kind=='NODE':
            for row in rows:nodes[int(row[0])]=tuple(float(x) for x in row[1:4])
            if 'NSET' in opt:sets[opt['NSET']]=[int(r[0]) for r in rows]
        elif kind=='ELEMENT':
            for row in rows:elements[int(row[0])]=(opt.get('TYPE'),tuple(int(x) for x in row[1:]))
            if 'ELSET' in opt:sets[opt['ELSET']]=[int(r[0]) for r in rows]
        elif kind in ('NSET','ELSET'):
            vals=[]
            for row in rows:
                if 'GENERATE' in opt:
                    a,b=int(row[0]),int(row[1]);step=int(row[2]) if len(row)>2 else 1;vals.extend(range(a,b+1,step))
                else:
                    for x in row:vals.extend([int(x)] if x.isdigit() else sets[x.upper()])
            sets[opt[kind]]=vals
        elif kind=='SURFACE':surfaces[opt['NAME']]=(opt,rows)
    return blocks,nodes,elements,sets,surfaces


def task_model_checks(text, baseline):
    import math
    blocks,nodes,elements,sets,surfaces=model_data(text)
    _,base_nodes,base_elements,_,_=model_data(baseline)
    if sorted(nodes.values())!=sorted(base_nodes.values()):return False
    cells=lambda es,ns:sorted((t,tuple(sorted(ns[n] for n in nn))) for t,nn in es.values())
    if cells(elements,nodes)!=cells(base_elements,base_nodes):return False
    if any(kind in {'DLOAD','DSLOAD','TEMPERATURE','INITIAL CONDITIONS','EQUATION','MPC'} for kind,_,_ in blocks):return False
    # A single static step and solid section must actually assign the required
    # material to every element; unused MP data cannot establish the material.
    if sum(k=='STEP' for k,_,_ in blocks)!=1 or sum(k=='STATIC' for k,_,_ in blocks)!=1:return False
    if any(k in {'DYNAMIC','FREQUENCY','BUCKLE','HEAT TRANSFER'} for k,_,_ in blocks):return False
    materials=[o.get('NAME') for k,o,_ in blocks if k=='MATERIAL']
    if len(materials)!=1:return False
    assigned=set()
    for k,o,_ in blocks:
        if k=='SOLID SECTION':
            if o.get('MATERIAL')!=materials[0] or o.get('ELSET') not in sets:return False
            assigned.update(sets[o['ELSET']])
    if assigned!=set(elements):return False
    elastic=[rows for k,_,rows in blocks if k=='ELASTIC']
    if len(elastic)!=1 or [float(v) for v in elastic[0][0][:2]]!=[210000.,.3]:return False
    tied=[]
    for kind,_,rows in blocks:
        if kind=='TIE':tied.extend(rows)
    if len(tied)!=1 or len(tied[0])!=2:return False
    faces={'S1':(0,1,2,3),'S2':(4,7,6,5),'S3':(0,4,5,1),'S4':(1,5,6,2),'S5':(2,6,7,3),'S6':(3,7,4,0)}
    for surface_name in tied[0]:
        opt,rows=surfaces[surface_name.upper()]
        if opt.get('TYPE','ELEMENT')!='ELEMENT':return False
        coordinates=[]
        for target,face in rows:
            for element in ([int(target)] if target.isdigit() else sets[target.upper()]):
                nn=elements[element][1]
                coordinates.extend(nodes[nn[i]] for i in faces[face.upper()])
        if set(coordinates)!={(50.,0.,0.),(50.,10.,0.),(50.,0.,10.),(50.,10.,10.)}:return False
    constraints=set();loads={}
    for kind,_,rows in blocks:
        if kind not in ('BOUNDARY','CLOAD'):continue
        for row in rows:
            targets=[int(row[0])] if row[0].isdigit() else sets[row[0].upper()]
            if kind=='BOUNDARY':
                start=int(row[1]);end=int(row[2]) if len(row)>2 else start
                value=float(row[3]) if len(row)>3 else 0.
                if value!=0:return False
                constraints.update((n,d) for n in targets for d in range(start,end+1))
            else:
                for n in targets:
                    key=n,int(row[1]);loads[key]=loads.get(key,0)+float(row[2])
    expected={(n,d) for n,xyz in nodes.items() if abs(xyz[0])<1e-8 for d in (1,2,3)}
    if constraints!=expected:return False
    if not loads or any(d!=2 or abs(nodes[n][0]-100)>1e-8 for n,d in loads):return False
    return math.isclose(sum(loads.values()),-100.,rel_tol=1e-8,abs_tol=1e-7)


def dat_metrics(text,nodes):
    import math
    mode=None;u={};stress=[];seen_elements=set()
    for line in text.splitlines():
        if 'displacements (' in line.lower():mode='u';continue
        if 'stresses (' in line.lower():mode='s';continue
        fields=line.split()
        if mode=='u' and len(fields)==4 and fields[0].isdigit():u[int(fields[0])]=[float(x) for x in fields[1:]]
        if mode=='s' and len(fields)==8 and fields[0].isdigit():
            seen_elements.add(int(fields[0]));a,b,c,d,e,f=map(float,fields[2:])
            stress.append(math.sqrt(((a-b)**2+(b-c)**2+(c-a)**2)/2+3*(d*d+e*e+f*f)))
    groups={}
    for n,p in nodes.items():
        if abs(p[0]-50)<1e-8:groups.setdefault(p,[]).append(n)
    if not stress or len(groups)!=4 or any(len(ns)!=2 for ns in groups.values()):raise ValueError('missing interface/stress results')
    jump=max(abs(u[a][1]-u[b][1]) for a,b in groups.values())
    return (max(stress),jump),seen_elements


def check_task(root: Path) -> bool:
    import math,shutil,subprocess,tempfile
    required=['tie.inp','tie.dat','summary.txt','tie_base.inp']
    if any(not (root/p).is_file() or not (root/p).stat().st_size for p in required):return False
    text=(root/'tie.inp').read_text()
    if not task_model_checks(text,(root/'tie_base.inp').read_text()):return False
    _,nodes,elements,_,_=model_data(text)
    executable=shutil.which('ccx') or shutil.which('ccx_2.23')
    if not executable:raise RuntimeError('CalculiX native solver required for independent recomputation')
    # Request every node and element; submitted output selection cannot hide a maximum.
    lines=[];skip=False
    for line in text.splitlines():
        if line.lstrip().startswith('*') and not line.lstrip().startswith('**'):
            keyword=line.strip().split(',')[0].upper()
            skip=keyword in ('*NODE PRINT','*EL PRINT')
            if keyword=='*END STEP':
                lines.extend(['*NODE PRINT, NSET=EVAL_ALL_NODES','U','*EL PRINT, ELSET=EVAL_ALL_ELEMENTS','S'])
        if not skip:lines.append(line)
    header=['*NSET,NSET=EVAL_ALL_NODES',','.join(map(str,sorted(nodes))),
            '*ELSET,ELSET=EVAL_ALL_ELEMENTS',','.join(map(str,sorted(elements)))]
    solve_text='\n'.join(lines)
    start=solve_text.upper().index('*STEP')
    solve_text=solve_text[:start]+'\n'.join(header)+'\n'+solve_text[start:]
    with tempfile.TemporaryDirectory(prefix='calculix_eval_') as directory:
        p=Path(directory);(p/'check.inp').write_text(solve_text)
        proc=subprocess.run([executable,'check'],cwd=p,capture_output=True,text=True,timeout=120)
        (root/'native_calculix.log').write_text(proc.stdout+'\n'+proc.stderr)
        if proc.returncode!=0 or not(p/'check.dat').is_file():return False
        calculated,seen=dat_metrics((p/'check.dat').read_text(),nodes)
        if seen!=set(elements):return False
    actual=[float(v) for v in read_text(root/'summary.txt').strip().split(',')]
    submitted,_=dat_metrics((root/'tie.dat').read_text(),nodes)
    if len(actual)!=2:return False
    # DAT is printed to six significant digits by ccx; account for this precision.
    for values in (actual,submitted):
        if not all(math.isfinite(a) and math.isclose(a,b,rel_tol=2e-5,abs_tol=1e-6) for a,b in zip(values,calculated)):return False
    return True


if __name__ == "__main__":
    raise SystemExit(main())

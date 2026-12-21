#!/usr/bin/env python3
from pathlib import Path
import re, ifcopenshell, ifcopenshell.util.element
DESKTOP=Path("/home/user/Desktop"); TASK="BONSAI-CLI-09"; QSPEC={'IfcSpace': {'Open Office': {'NetFloorArea': (36.96, 36.96)}, 'Meeting': {'NetFloorArea': (15.12, 15.12)}}, 'IfcWall': {'South Wall': {'NetSideArea': (28.11, 30.0)}, 'East Wall': {'NetSideArea': (16.44, 18.0)}, 'North Wall': {'NetSideArea': (26.76, 30.0)}, 'West Wall': {'NetSideArea': (18.0, 18.0)}, 'Meeting Partition': {'NetSideArea': (15.015, 16.8)}}, 'IfcSlab': {'Ground Slab': {'NetArea': (60.0, 60.0)}}}
# QSPEC areas (m2) are measured from the fixed init.ifc geometry (the task forbids geometry changes).
# Each value is a (net, gross) band: net deducts the door/window openings, gross does not. Spaces and
# the slab have no openings. North Wall net is 26.76 with both window openings summed, 26.98 when
# their 0.22 m2 overlap is counted once. A value passes if it lies in the band widened by REL_TOL.
REL_TOL=0.02
def finish(ok): print("True" if ok else "False"); raise SystemExit(0)
def norm(v): return re.sub(r"\s+"," ",str(v or "").strip()).lower()
def eq(a,b): return norm(a)==norm(b)
def approx(a,band,t=0.05):
    lo,hi=band
    try: v=float(a)
    except Exception: return False
    return lo-max(t,REL_TOL*lo)<=v<=hi+max(t,REL_TOL*hi)
def psets(e, qtos=False):
    try: return ifcopenshell.util.element.get_psets(e, should_inherit=True, qtos_only=qtos)
    except Exception: return {}
def val(e,k,qtos=False):
    for ps in psets(e,qtos).values():
        for key,v in ps.items():
            if key!='id' and eq(key,k): return v
    return None
def marker(e): return eq(val(e,'TaskCode'),TASK) and eq(val(e,'AutomationStatus'),'CLI_UPDATED')
def evaluate():
    p=DESKTOP/'result.ifc'
    if not p.is_file() or p.stat().st_size<1000: return False
    m=ifcopenshell.open(str(p))
    if len(m.by_type('IfcSpace'))!=2 or len(m.by_type('IfcWall'))!=5 or len(m.by_type('IfcSlab'))!=1 or len(m.by_type('IfcElementQuantity'))!=8: return False
    if len(m.by_type('IfcBuildingElementProxy')): return False
    for cls, items in QSPEC.items():
        for name, props in items.items():
            objs=[o for o in m.by_type(cls) if eq(o.Name,name)]
            if len(objs)!=1 or not marker(objs[0]): return False
            for k,expected in props.items():
                if not approx(val(objs[0],k,True), expected): return False
    return True
def main():
    try: finish(evaluate())
    except SystemExit: raise
    except Exception: finish(False)
if __name__=='__main__': main()

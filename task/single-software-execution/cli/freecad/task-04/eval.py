from __future__ import annotations
import os
from pathlib import Path
import cadquery as cq
DEFAULT_OUTPUT=Path('/home/user/Desktop/freecad_task-04_output.step')
SOLID_COUNT=1
GLOBAL_BBOX=[0.0, 160.0, 0.0, 108.0, 0.0, 38.0]
TOTAL_VOLUME=378704.0
SOLID_PROBES=[[8, 54, 20], [80, 8, 20], [80, 100, 20], [80, 54, 4], [150, 54, 20], [10, 10, 35]]
EMPTY_PROBES=[[80, 54, 25], [80, 2, 20], [158, 60, 20], [2, 45, 20], [20, 20, 20], [140, 90, 30]]
BBOX_TOL=0.15
POINT_TOL=1.0e-4
VOLUME_REL_TOL=0.0125

def _bbox(solids):
    xs=[];ys=[];zs=[]
    for s in solids:
        b=s.BoundingBox(); xs += [b.xmin,b.xmax]; ys += [b.ymin,b.ymax]; zs += [b.zmin,b.zmax]
    return [min(xs),max(xs),min(ys),max(ys),min(zs),max(zs)]
def _close_list(a,e,t): return all(abs(float(x)-float(y))<=t for x,y in zip(a,e))
def _close_volume(a,e,t): return abs(float(a)-float(e))/max(1.0,abs(float(e)))<=t
def _contains(solids,point): return any(s.isInside(tuple(point),POINT_TOL) for s in solids)
def evaluate()->bool:
    path=Path(os.environ.get('FREECAD_EVAL_OUTPUT',str(DEFAULT_OUTPUT)))
    if not path.exists() or path.stat().st_size<=0: return False
    solids=cq.importers.importStep(str(path)).solids().vals()
    if len(solids)!=SOLID_COUNT or any(not s.isValid() for s in solids): return False
    if not _close_list(_bbox(solids),GLOBAL_BBOX,BBOX_TOL): return False
    if not _close_volume(sum(s.Volume() for s in solids),TOTAL_VOLUME,VOLUME_REL_TOL): return False
    for point in SOLID_PROBES:
        if not _contains(solids,point): return False
    for point in EMPTY_PROBES:
        if _contains(solids,point): return False
    return True

def instruction_solid():
    """Build the CSG specified by the task, independently of a submitted STEP."""
    def box(dx, dy, dz, x=0, y=0, z=0):
        return cq.Workplane('XY').box(dx, dy, dz, centered=(False, False, False)).translate((x, y, z))
    solid = box(160, 108, 38)
    solid = solid.cut(box(124, 76, 29, 18, 16, 9))
    solid = solid.cut(box(30, 16, 14, 65, 0, 14))
    solid = solid.cut(box(18, 30, 12, 142, 45, 14))
    return solid.cut(box(4, 22, 10, 0, 34, 16)).val()


def evaluate() -> bool:
    path = Path(os.environ.get('FREECAD_EVAL_OUTPUT', str(DEFAULT_OUTPUT)))
    if not path.is_file() or path.stat().st_size == 0:
        return False
    solids = cq.importers.importStep(str(path)).solids().vals()
    if len(solids) != 1 or not solids[0].isValid():
        return False
    actual, expected = solids[0], instruction_solid()
    # STEP/OCC roundoff only; both missing material and extra material are tested.
    tolerance = max(1e-3, expected.Volume() * 1e-7)
    return (actual.cut(expected).Volume() <= tolerance
            and expected.cut(actual).Volume() <= tolerance
            and _close_list(_bbox(solids), GLOBAL_BBOX, 1e-4))


if __name__=='__main__':
    try: ok=evaluate()
    except Exception: ok=False
    print(True if ok else False)
    raise SystemExit(0)

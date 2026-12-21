#!/usr/bin/env python3
from __future__ import annotations

import ast
import math
import subprocess
import sys
from pathlib import Path


def is_nonempty_file(path: Path) -> bool:
    return path.exists() and path.is_file() and path.stat().st_size > 0


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore")


def valid_report(text: str) -> bool:
    fields = text.strip().split(",")
    if len(fields) != 2:
        return False
    try:
        values = [float(field) for field in fields]
    except ValueError:
        return False
    if not all(math.isfinite(value) for value in values):
        return False
    interface, center = values
    return abs(interface - 86.6666667) <= 1.0 and abs(center - 93.3333333) <= 1.0


def check_task(root: Path) -> bool:
    required = ["thermal.py", "summary.txt"]
    for rel in required:
        if not is_nonempty_file(root / rel):
            return False

    script = root / "thermal.py"
    source = read_text(script)
    try:
        tree = ast.parse(source, filename=str(script))
    except SyntaxError:
        return False
    aliases = {
        alias.asname: alias.name
        for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)
        for alias in node.names if alias.asname
    }

    def call_name(node):
        if isinstance(node, ast.Name):
            return aliases.get(node.id, node.id)
        return node.attr if isinstance(node, ast.Attribute) else None

    imports_dolfin = any(
        isinstance(node, ast.ImportFrom) and node.module in {"dolfin", "fenics"}
        or isinstance(node, ast.Import) and any(name.name in {"dolfin", "fenics"} for name in node.names)
        for node in ast.walk(tree)
    )
    calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)]
    if not imports_dolfin or not any(call_name(call.func) == "solve" for call in calls):
        return False
    # Check the required dimension/type semantically, independently of Python
    # quoting, variable names, and the solver's choice of optional arguments.
    has_markers = any(
        call_name(call.func) == "MeshFunction"
        and len(call.args) >= 3
        and isinstance(call.args[0], ast.Constant) and call.args[0].value == "size_t"
        for call in calls
    )
    if not has_markers:
        return False

    summary = root / "summary.txt"
    if not valid_report(read_text(summary)):
        return False
    original_report = summary.read_bytes()
    summary.unlink()
    try:
        completed = subprocess.run(
            [sys.executable, str(script.resolve())], cwd=root, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True, timeout=120, check=False,
        )
        return completed.returncode == 0 and is_nonempty_file(summary) and valid_report(read_text(summary))
    except (OSError, subprocess.SubprocessError):
        return False
    finally:
        summary.write_bytes(original_report)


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



_PHYSICAL_CHECK = r'''
import json,runpy,sys
import numpy as np
import dolfin as d
from ufl import Form
namespace=runpy.run_path(sys.argv[1],run_name='__main__')
meshes=[v for v in namespace.values() if isinstance(v,d.Mesh)]
assert meshes,'missing DOLFIN mesh'
mesh=meshes[0]
coords=mesh.coordinates()
assert mesh.geometry().dim()==2
assert np.allclose(coords.min(axis=0),[0,0],atol=1e-7)
assert np.allclose(coords.max(axis=0),[100,50],atol=1e-7)
markers=[v for v in namespace.values() if isinstance(v,d.cpp.mesh.MeshFunctionSizet) and v.dim()==2]
assert markers,'missing cell material markers'
for material in markers:
    labels={0:set(),1:set()};valid=True
    for cell in d.cells(mesh):
        xs=np.asarray(cell.get_vertex_coordinates()).reshape(-1,2)[:,0]
        if xs.max()<=50+1e-7:side=0
        elif xs.min()>=50-1e-7:side=1
        else:valid=False;break
        labels[side].add(int(material[cell]))
    if valid and len(labels[0])==len(labels[1])==1 and labels[0].isdisjoint(labels[1]):break
else:raise AssertionError('material partition must be exactly x<=50 and x>=50')
V=d.FunctionSpace(mesh,'P',1)
u,v=d.TrialFunction(V),d.TestFunction(V)
K=d.Function(d.FunctionSpace(mesh,'DG',0))
for cell in d.cells(mesh):K.vector()[K.function_space().dofmap().cell_dofs(cell.index())[0]]=50 if cell.midpoint().x()<50 else 10
reference=d.assemble(K*d.inner(d.grad(u),d.grad(v))*d.dx).array()
forms=[value for value in namespace.values() if isinstance(value,Form) and len(value.arguments())==2]
assert any(d.assemble(form).array().shape==reference.shape and np.allclose(d.assemble(form).array(),reference,rtol=1e-8,atol=1e-8) for form in forms),'conductivity/form differs from k=50/10 scalar diffusion'
bcs=[]
def collect_bcs(value,depth=0):
    if isinstance(value,d.DirichletBC):bcs.append(value)
    elif depth<4 and isinstance(value,(list,tuple,set)):
        for item in value:collect_bcs(item,depth+1)
    elif depth<4 and isinstance(value,dict):
        for item in value.values():collect_bcs(item,depth+1)
for value in list(namespace.values()):collect_bcs(value)
actual={}
for bc in bcs:actual.update(bc.get_boundary_values())
expected={}
for bc in [d.DirichletBC(V,d.Constant(100),'near(x[0],0) && on_boundary'),d.DirichletBC(V,d.Constant(20),'near(x[0],100) && on_boundary')]:expected.update(bc.get_boundary_values())
assert actual.keys()==expected.keys() and all(abs(actual[k]-v)<1e-8 for k,v in expected.items()),'Dirichlet conditions differ from task'
solutions=[f for f in namespace.values() if isinstance(f,d.Function) and f.function_space().dim()==V.dim()]
reference_u=d.Function(V)
bc_reference=[d.DirichletBC(V,d.Constant(100),'near(x[0],0) && on_boundary'),d.DirichletBC(V,d.Constant(20),'near(x[0],100) && on_boundary')]
d.solve(K*d.inner(d.grad(u),d.grad(v))*d.dx == d.Constant(0)*v*d.dx,reference_u,bc_reference)
assert any(np.allclose(f.vector().get_local(),reference_u.vector().get_local(),rtol=1e-7,atol=1e-6) for f in solutions),'solved field does not satisfy the specified physical model'
print('PHYSICAL_CHECK_OK')
'''


_submitted_check_task = check_task
def check_task(root: Path) -> bool:
    if not _submitted_check_task(root):
        return False
    summary=root/'summary.txt'
    original=summary.read_bytes()
    try:
        completed=subprocess.run([sys.executable,'-c',_PHYSICAL_CHECK,str((root/'thermal.py').resolve())],
                                 cwd=root,capture_output=True,text=True,timeout=120)
        (root/'physical_check.log').write_text(completed.stdout+'\n'+completed.stderr)
        return completed.returncode==0 and 'PHYSICAL_CHECK_OK' in completed.stdout and valid_report(read_text(summary))
    except (OSError,subprocess.SubprocessError):
        return False
    finally:
        summary.write_bytes(original)


def valid_report(text: str) -> bool:
    try:
        values=[float(v) for v in text.strip().split(',')]
    except ValueError:
        return False
    # Analytic series-resistance solution for 50 mm of k=50 and k=10.
    exact=(100-80*(50/50)/(50/50+50/10),100-80*(25/50)/(50/50+50/10))
    return len(values)==2 and all(math.isfinite(a) and abs(a-b)<=1e-4 for a,b in zip(values,exact))


if __name__ == "__main__":
    raise SystemExit(main())

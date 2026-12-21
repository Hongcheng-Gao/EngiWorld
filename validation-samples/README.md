# validation-samples

The sample folders, `coverage.csv` and `manifest.csv` are published in the Hugging Face task dataset [HongchengGao/EngiWorld-Tasks](https://huggingface.co/datasets/HongchengGao/EngiWorld-Tasks) under `validation-samples/`. The GitHub repository carries only this README and `eval-gt-issues-20261219.md`.

This folder started with the verification samples for the 115 tasks found anomalous in the 2026-11 alternative and defect solution check (115 异常题). On 2026-12-18 it was extended to the other 1,186 tasks; see "2026-12-18 extension" below and `coverage.csv`, which has one row per task (all 1,301) saying which samples exist and why any are missing. Each task can have two samples:

- `alternative/`: a valid answer that differs from the ground truth. The task's `eval.py` must accept it.
- `defect/`: the ground truth with one key error. The task's `eval.py` must reject it.

The task id is the folder path, the same as under `task/`. A sample folder contains only the files a submission delivers. The task's `init_file/` inputs are not repeated. `sample.json` records:
- how the sample was built;
- the SHA-256 of `eval.py` at the time of the check;
- where it was verified;
- the last result;
- the SHA-256 of every file.

A few tasks also have an `alternative_builder/` folder holding the script that generated the sample.

`manifest.csv` lists all 230 samples, one row each, with the expected result, last result, whether they match and where the sample was verified. All 230 currently match the current `eval.py` on this branch.

## How the samples were obtained

- **Archived samples (most of them).** These are the alternatives and defects from the colleague's 11-13 batch (`alternates.zip`, `defects.zip`), or ones rebuilt from the records in the 11-25/26 re-verification. They are copied byte for byte.
- **Rebuilt on 12-05/06.** These cover tasks whose old sample violated the task statement, whose original files were lost, or whose old sample was made on a ground truth that has since been fixed. `sample.json` describes each rebuild under "how_built":
  - 21 tasks whose alternative did not follow the task statement. New alternatives were built, and defects were rebuilt where the GT had been fixed. These are KiCad 03/11/12, CalculiX 02/04, SolidWorks 05, SolidCAM GUI 03, Fluent CLI 16/17 and selection CLI 07. The others reuse a valid control made during the earlier re-verification.
  - 8 alternatives whose files were lost: LibreCAD chain 09/10, OpenSCAD 01/05, Bonsai 12, SolidCAM GUI 19 and SolidWorks GUI 10/11.
  - 4 selection GUI defects (03/08/11/15). The original result files were not kept. They were re-solved natively in ANSYS 2026 R1 with EX changed from 210000 to 231000, and the ratio of new to old solution was checked: √1.1 for modal, 1/1.1 for static.
  - OpenStudio design-optimization 01 to 04. Some alternative and defect report values were refreshed from the sample's own `eplusout.sql`, and defects 02/03 were rebuilt on the current GT.
- **OrCAD 02-reverse / 04-reverse / 08.** These use the samples built with the native Capture interface on 12-03.

## How they were verified

- **Locally.** The current `eval.py` was run unmodified on a temporary desktop. Only the desktop path, plus a few hard-coded tool paths such as `/usr/bin/kicad-cli` and `C:\openstudio-3.10.0`, were pointed at local installs. The tools were KiCad 10.0.2, OpenStudio 3.10/3.11, Blender 4.2, OpenSCAD 2021.01, cadquery 2.8 and ifcopenshell 0.8.5/0.9. The task files came from a clean export of the branch with LF line endings.
- **Volcengine native images.** These were ANSYS 2026 R1, Abaqus, OrCAD Capture, CalculiX 2.21, FEniCS and FreeCAD-Path, run through the task's own evaluator command. Every instance was deleted after use, and the deletion was confirmed by ID.
- **Native receipts from before 12-06.** These were used only when the recorded eval SHA-256 equals the current `eval.py`.

## Notes

- OpenStudio design 02/03 and some other ground truths need `run/eplusout.sql`. That file is in `.gitignore` and is not in the repository. When reproducing, take it from a local GT copy.
- The CalculiX CLI 04 GT now includes `tie.dat`, because the current eval requires it.
- Some samples were built offline. Examples are the SolidWorks/SolidCAM text and STEP edits, and the LibreCAD/FreeCAD stages built with ezdxf and trimesh. They pass the current eval, but they were not produced by the native software that the task statement names. `sample.json` says so for each one.

## 2026-12-18 extension (the other 1,186 tasks)

1,611 samples were added, all checked on the current `eval.py` of this branch on 2026-12-18:

| Source | Alternatives | Defects |
|---|---:|---:|
| Built on 12-18 (`how_built`, `level` and `notes` in each `sample.json`) | 569 | 82 |
| Colleague's 11-13 batch (`alternates.zip`, `defects(1).zip`, `agent-selected.zip`), copied byte for byte | 230 | 730 |

With the 115 earlier tasks, 914 of 1,301 tasks have a verified alternative and 927 have a verified defect. `coverage.csv` gives the reason for every gap. The main ones:

- **371 tasks have no locally verifiable sample.** Their GT does not pass the eval on this machine because the software is missing or the eval pins a version: Abaqus, ANSYS, OpenFOAM, FEniCS, FLORIS, FreeCAD-Path (FreeCAD 0.21.2), and Revit/Archicad chains. Most of them have a colleague sample, but it was not added because it could not be checked. They need a run on the task images.
- **9 alternatives are left empty because the eval or GT departs from the task text** (`eval_too_strict` in `coverage.csv`): Blender GUI 22, Bonsai CLI 09, CalculiX 03/06, Altium CLI 20, and SolidWorks vision-guided 13/30 (cli and gui).
- **3 CalculiX alternatives (05/15/17) are blocked.** Re-solving the GT's own `.inp` with local ccx 2.21/2.22 does not give the values the eval expects.
- **Blender CLI 28/29/45:** the GT `.blend` is a Blender 5.x file that Blender 4.2 cannot open.

How the new samples were built:

- An alternative must satisfy the task statement and differs from GT only where the statement leaves freedom. `level` is `free-parameter` (a design parameter the statement does not fix), `representation` (the same design written differently, for example B-rep face splits, LWPOLYLINE instead of LINE, reordered records), or empty for archived samples.
- A defect is the current GT with one error that breaks a stated requirement.
- Many samples were written offline with cadquery/OCP, ezdxf, ifcopenshell, trimesh or direct file edits, not by the software the task names. `notes` says so per sample.
- Every `.blend` was saved by Blender 4.2 (the task image is 4.2.3). The colleague's Blender 5.x samples were rebuilt.
- 85 Blender evals return `proc.returncode == 0` when Blender writes no result. Alternatives for those tasks were also checked with that fallback forced to `False`, or by calling the eval's own check function inside Blender (CLI 46-50).

Archived samples were only re-run on the current eval; they were not re-reviewed against the task text. Their `sample.json` keeps the colleague's description under `how_built` and the original `verification` field.

## 2026-12-19 cloud run (the 371 tasks that cannot run locally)

The 371 tasks were run on their Volcengine task images (the image name is in each `sample.json` under `verified_on`). The task's own evaluator command ran the current `eval.py` unchanged on `C:\Users\user\Desktop` or `/home/user/Desktop`, as the task's user. Each instance was deleted after use and the deletion was confirmed by ID. 464 samples were added: 233 alternatives and 231 defects.

| Source | Alternatives | Defects |
|---|---:|---:|
| Colleague's 11-13 batch, copied byte for byte | 201 | 206 |
| Regenerated natively on the task image | 20 | 19 |
| GT plus the colleague's changed files (composed, not regenerated) | 12 | 6 |

- **Regenerated natively.** The colleague's OpenFOAM samples (CLI 01-16, 18-20) held only the scripts and the CSV/summary output. Without the case tree and logs, the eval rejects them for missing files. On the OpenFOAM 11 image, the colleague's `build_case.py` was run, then the same OpenFOAM commands the GT logs record (task-11/12 run the colleague's own `run_sweep.py` / `run_parallel.py`), then `postprocess.py`. Every delivered file comes from that run. For defects, any script the defect does not ship is the GT's. In all 19 tasks the regenerated alternative's `summary.txt` equals the GT's. For KiCad→OpenSCAD→FreeCAD→Blender CLI 03, the task's own `_internal` pipeline was rerun with one change: `01_kicad_export.json` lists its components and mounting holes in reverse order.
- **Composed.** These are KiCad→OpenSCAD→FreeCAD→Blender CLI 01, 02 and 04-10 (alternatives), Revit→Archicad→OpenStudio CLI 01-03 (alternatives) and Revit→Archicad→OpenStudio CLI 02-06 and 09 (defects). The KiCad chain cannot be regenerated on its image. The image has Blender 5.1.2, and the evals for tasks 01, 02 and 05-10 require the toolchain log to report Blender 5.2.0, which is what the GT logs record. Task-04 has no version pin, but its FreeCAD stage fails on the image ("submitted OpenSCAD geometry contains no tray material"). The Revit-chain `flow_report.json` is written by the task's SHA-pinned `openstudio_ifc_to_energy.rb`, so a reordered report can only be an after-the-fact edit. `notes` says this for each sample.
- OpenFOAM CLI 08 writes both `0/phi` and `0/Phi`. A Windows checkout cannot hold both, so the samples keep only `0/Phi`, as the GT does. Both samples were run again from the repository copy on the image.
- `coverage.csv` rows for the 371 tasks now say what was verified, or why a sample is missing:
  - 56 ANSYS tasks could not start MAPDL/Fluent on the ANSYS images in this run. They were filled on 2026-12-20 (see below).
  - 126 cells have a passing GT on the image but no sample yet.

With this run and the follow-up below, 1,186 of the 1,301 tasks have a verified alternative, 1,173 have a verified defect and 1,114 have both. Archived samples were checked only for the eval's verdict, not reviewed against the task text.

### Follow-up: evals fixed after the cloud run (2026-12-19)

The first cloud run found 13 tasks whose GT fails on the task image and two whose colleague alternative fails. 27 `eval.py` files were changed to fix them. The changes are listed in `eval-gt-issues-20261219.md`:

- OrCAD GUI 01/03/04/06/07/09-18: the evals pinned the CRLF SHA-256 of the `.OPJ` dependency files, but the repository stores them with LF. Both forms are now accepted.
- FreeCAD-Path GUI 05/06: the FreeCAD child check pinned the CRLF STEP hash, while the outer check pins the LF hash. Task-05 also rejected the image's own `Desktop/workspace -> /workspace` link.
- Agent-selected 01-10: the shared geometry checker lost material in OCCT 7.8 booleans (coplanar faces, compounds of touching solids).

All 27 tasks, plus FreeCAD-Path CLI 16/17, were run again on their task images with the committed evals. The receipts record the same `eval.py` SHA-256 as `eval_sha256`. In every task the GT and the alternative returned True and the defect returned False. 40 samples were added: 28 alternatives and 12 defects. The two existing OrCAD GUI 16 samples were rerun as well and their `sample.json` updated.

- The colleague's alternatives for FreeCAD-Path CLI 16/17 changed only object names and were never recomputed in FreeCAD, so a fresh 0.21.2 repost does not match the submitted NC. They were replaced by native regenerations. On the 0.21.2 image, FreeCAD opened the GT document and changed free CAM parameters (StepOver, StepDown, CutMode, peck drilling; `how_built` lists each change). It recomputed every object, which all ended Up-to-date, saved the document and reposted with the stock LinuxCNC postprocessor. Three variants were made per task and all three passed. The first is archived.
- The OrCAD GUI tasks have no defect yet. Each such cell says so in `coverage.csv`.

## 2026-12-20: the 243 missing cells

After 12-19, 243 cells in `coverage.csv` had no sample. 242 are now filled and 245 samples were added or replaced: 114 alternatives and 131 defects. Every sample was run on its task image by the task's own evaluator command with the eval in this commit, except Altium CLI 20, whose eval only parses the file and was run locally. `tools/place_c15b.py` (in the work folder, not in this repository) wrote a sample only if the GT returned True in the same receipt group, the sample returned the expected verdict, the receipt recorded the current `eval.py` SHA-256, and every sample file matched the receipt's input hash.

| Source | Alternatives | Defects |
|---|---|---|
| Made on the task image and solved or saved by the task's own software (`native` true) | 56 | 128 |
| Written without the task's software (`native` false): alternatives are the Altium CLI 20 PcbDoc layer edit, the KiCad CLI 02 board written in the starting board's format, and the LibreCAD selection GUI 15 hatch rewrite; defects are three AutoCAD-chain DXF hole radii | 3 | 3 |
| Colleague's 11-13 ANSYS alternatives, copied byte for byte | 55 | 0 |

- Each built defect changes one quantity that the task text fixes. The builder read the evaluator's failure detail and confirmed that the first failing check is that quantity; `how_built` names it. For the ANSYS-2026R and OrCAD defects, and five Abaqus CLI defects, an unchanged re-solve or re-save of the GT made the same way returned True.
- The three colleague CalculiX defects (05/15/17) were edits of the old GT summary and were replaced by natively solved defects (see below).

Five tasks' files changed in this commit, listed in `eval-gt-issues-20261219.md`:

- CalculiX CLI 05/15/17: the eval's expected values and the GT `summary.txt` did not come from the GT's own deck. CalculiX 2.21 on both CalculiX images and locally gives the same solution, which is now expected.
- Altium CLI 20: the eval accepted the route tool path only on Mechanical 1, while the task asks for `MECHANICAL32`. Both layers are accepted now.
- Selection CLI ANSYS-ABAQUS-AUTOCAD 17: the GT's ANSYS-branch `metrics.json` used the key `reaction_force_optional`. The key is now `reaction_force` and `GT_MANIFEST.json` records the new file hash.

### Follow-up (2026-12-21)

- CalculiX CLI 03: the task text pinned only node 1 and let the rigid body rotate, which is a mechanism with no static solution. The text now fixes the translations and rotations of reference node 9, and the GT uses `*RIGID BODY` with a rotational node. The new GT, a native alternative and a native defect (node 9 left free in UY) were solved and checked on the CalculiX image.
- KiCad CLI 02: the eval now also reads KiCad 10 boards, which write `(net "NAME")` and extra via fields. On the KiCad image the GT and the existing alternative return True and the existing defect returns False; the same alternative and defect saved in KiCad 10 format return True and False.
- 11 `sample.json` files recorded the SHA-256 of a CRLF checkout of `eval.py`; they now record the committed LF file.

All 1,301 tasks now have a verified alternative and a verified defect. Open issues are in `eval-gt-issues-20261219.md`: the Abaqus density tolerance, Abaqus GT models whose BCs reference deleted sets, and the file-inventory check in the ANSYS branch of selection CLI 10.

Four ANSYS result files larger than GitHub's 100 MiB limit are stored Zstandard-compressed as `<name>.rst.zst` (level 19, 60-95 MiB each). Their `sample.json` entry keeps the path, SHA-256 and size of the original `.rst` and records the stored file under `stored_as`. Decompress before running the eval, for example `zstd -d wb_hertz.rst.zst` or `python -c "import zstandard,sys; open(sys.argv[2],'wb').write(zstandard.ZstdDecompressor().decompress(open(sys.argv[1],'rb').read()))" wb_hertz.rst.zst wb_hertz.rst`. The four files are: selection GUI ANSYS-ABAQUS-AUTOCAD 18 alternative and defect, and single-software GUI ANSYS 11 alternative and defect.

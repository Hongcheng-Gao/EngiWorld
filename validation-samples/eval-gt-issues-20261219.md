# 12-18 构造样例时发现的 eval / GT 问题（12-19 至 12-21 已处理）

12-19 修了能修的部分，其余列在后面。每次修改后都重跑了：GT 判 True，备选解判 True，缺陷解判 False，乱码文件判 False。全量复核覆盖 106 道改动题，共 318 次运行，0 个不符。

12-19 晚上又修了云端复验里 GT 不过的 13 道和备选解不过的 2 道（表里 OrCAD、FreeCAD-Path、agent-selected 三行）。FreeCAD-Path CLI 16/17 的旧备选解是本机离线改对象名得到的，没经过 FreeCAD，云端 0.21.2 重算后和提交的 NC 对不上；改为在题目镜像上用 FreeCAD 0.21.2 打开 GT、改 StepOver/StepDown 等题面未限定的参数、重算后重新 post 得到。gui/cadence-orcad/task-16 原有的两份样例在新 eval 下也在镜像上重跑过，判定不变。

## 已修

| 题 | 原问题 | 怎么改的 |
|---|---|---|
| 77 道 Blender 外壳 eval | Blender 没写结果文件时按退出码判通过，17 道连乱码文件都能过（含主实验 sse/cli/blender/task-09） | 没有结果文件一律判 False |
| 8 道自运行 Blender eval（cli 28/29/45–50） | Blender 内部的 Python 异常退出码仍是 0，被当成通过 | 调 Blender 时加 `--python-exit-code 1` |
| sse/cli/blender/task-13 | 写死引擎名 `BLENDER_EEVEE`，4.2 里不存在，渲染检查一跑就报错 | 有 `BLENDER_EEVEE_NEXT` 就用它，否则用旧名 |
| sse/cli/blender/task-28、29 | runner 没把模块登记进 `sys.modules`，`@dataclass` 在 Python 3.11 下报错 | 补上登记 |
| sse/cli/blender/task-45 | 从 `init_file/scene.blend` 读初始场景，镜像里没有这个路径 | 改读 Desktop 上的 `scene.blend` |
| sse/cli/blender/task-28、29、45 的 init 和 GT | Blender 5.1 存的文件，4.2.3 打不开 | 按原 5.1 文件解析出的数据，用 Blender 4.2 重建；完整性清单同步更新 |
| sse/gui/blender/task-22 | 要求 1..120 每帧都有关键帧，原生 Bake to Keyframes 会删掉不变的帧 | 改为要求首尾帧有关键帧、所有关键帧都是 1..120 内的整数帧 |
| sse/gui/freecad/task-09 | 题面没规定肋板竖边朝哪侧，镜像做法判错 | 两种朝向都接受 |
| sse/gui/solidworks/task-07 | 螺栓孔相位写死 0° | 改查 4 孔、半径 22、间隔 90°，相位任意 |
| vgm/{cli,gui}/openscad/task-05 | `min_triangles=500`，题面没有细分要求 | 降到 100（低面数合法做法有 292 个三角形） |
| sse/cli/bonsai/task-09 | 写死的面积和模型几何对不上 | 期望值改为从 init.ifc 几何算出的净面积到毛面积区间，GT 改成实测值 |
| sse/cli/calculix/task-06 | GT 把压力加在外壁，位移全为 0 | 按题面重建 GT（内壁加压），期望值改为 0.00428296 / 0.00297987 / 0 |
| vgm/{cli,gui}/solidworks/task-13 | GT 沉孔深 4，题面是 5 | 按题面重建 GT 的 STEP，同步 eval 里的体积、面积和采样点 |
| vgm/{cli,gui}/solidworks/task-30 | GT 内锥端点位置错 | 同上 |
| KiCad 11 道（gui 01/09/15/16/17/19/23，cli 06/11/13/18） | 只认旧版 `(net N)` 编号格式，KiCad 10 存的 `(net "名字")` 判错或报错 | 解析时把新格式转成旧格式，评分代码不动 |
| sse/gui/cadence-orcad 15 道（01/03/04/06/07/09–18） | 依赖文件 `.OPJ` 的 sha256 写死的是 CRLF 版本，仓库按 LF 存，GT 在 OrCAD 镜像上判 False（04/06/09/10/11/12/14/17/18） | `.OPJ` 按 LF 和 CRLF 两种换行都接受，其他依赖文件仍逐字节比对 |
| sse/gui/freecad-path/task-05、06 | 外层检查认 LF 版 STEP 的哈希，FreeCAD 子脚本里又写死 CRLF 版，两处永远不能同时满足，GT 判 False。05 另外拒绝镜像自带的 `Desktop/workspace -> /workspace` 链接，报 unsafe output directory | 子脚本两种换行的哈希都接受；05 只放行这一个链接 |
| oee/cli/agent-selected 01–10 | 共用的几何 checker 在 OCCT 7.8 上布尔运算丢材料：探测面和实体面共面时 `common` 返回空（08），相接实体组成的复合体整体求交返回空（04 的肋板、MH1 支柱覆盖率 0.994），空结果再求距离直接抛异常 | 体积为 0 时用 1e-5 mm 模糊值重试；复合体内各实体互不重叠时逐个实体求交再合并，取体积大的那个；求距离失败时逐实体取最小 |
| sse/cli/calculix/task-05、15、17 | eval 期望值和 GT 的 summary.txt 不是 GT 自己的 .inp 算出来的（05、17 的位移小 8.444 倍，15 的 Mises 和 U2 都对不上），按题面正确求解的结果判 False | 12-20：在 CalculiX 任务镜像（engiworldv2-calculix-20261216 和 engiworld-copy-CalculiX-2.21-20261126，都是 /usr/bin/ccx 2.21）上重解 GT 的 .inp，两台结果和本机 Windows ccx 2.21 一致。期望值和 GT summary 改成这次的解：05 为 4 个 UY=-0.0604658、Mises 1.73205；15 为 Mises 1.73609、U2 -0.109871；17 为 Mises 0.00666913、UY -0.000232819。原来的同事缺陷解是在旧 summary 上改数字，换成在镜像上原生重算的缺陷解 |
| sse/cli/altium-designer/task-20 | 题面要求刀路在 `MECHANICAL32`，eval 只认层字节 57（Mechanical 1），刀路放在题面要求的层上反而判 False | 12-20：层字节 57 和 72（Mechanical 32，V7 层 ID 0x01020020 Route Tool Path）都接受。GT（在 Mechanical 1 上）仍判 True，Mechanical 32 上的备选解判 True，已有缺陷解仍判 False |
| ss/cli/abaqus--ansys--autocad/task-17 | GT 的 ansys 分支 `metrics.json` 键名写成 `reaction_force_optional`，eval 要求正好是 `thermal_stress` 和 `reaction_force`，这个分支判 False（GT_MANIFEST 里记的 metrics_schema 也是 `reaction_force`） | 12-20：键名改成 `reaction_force`，数值不变；GT_MANIFEST 里 metrics.json 的 size/sha256 同步更新。abaqus 分支没动 |
| sse/cli/calculix/task-03 | 题面只约束节点 1 的平动、允许转动，刚体受偏心力是机构，没有静力解；GT 的 0,0,0 来自无效的 `*Kinematic` | 12-21：题面改为在参考点 9 固定平动和转动（`*RIGID BODY` 的转动在单独的转动节点上，三个自由度也要固定）；GT 改为 `*Rigid Body` 加转动节点 10，在任务镜像上算出全 0，eval 期望值不变 |
| sse/cli/kicad/task-02 | eval 只认 `(net <编号>)`，KiCad 10.0.2 原生保存写 `(net "名字")`、via 还多出 capping/covering 等字段，原生保存的板子判 False | 12-21：另加两条正则读 KiCad 10 的写法，旧写法照常读。镜像上：GT、原备选解 True，原缺陷解 False；KiCad 10 原生保存的备选解 True、缺陷解 False |

## 没修，需要你定

| 题 | 问题 |
|---|---|
| sse/{cli,gui}/abaqus/task-13、16、18 | 密度检查不起作用：`close_enough(obs, exp, tol=MATERIAL_TOL=1e-6, rel=5e-2)` 取 max(绝对, 相对) 容差，而期望密度是 7.8e-9 到 7.95e-9，1e-6 的绝对容差比它大两个数量级，任何密度都能过。12-20 在 Abaqus 镜像上实测：cli/task-13 密度从 7.8e-9 改成 2.7e-9 仍判 True。可以把密度的绝对容差改成 0，只用 5% 相对容差 |
| sse/{cli,gui}/abaqus/task-04、13、14、15（cli/gui 同号 GT 逐字节相同，18 可能也是） | GT 的 .cae 里边界条件引用的装配集合 `_PickedSet4`/`_PickedSet5`（task-04 的面力还引用 `_PickedSurf5`）已经不存在，打开后直接提交 job 会在预处理报 "Unknown assembly node set"。GT 仍判 True，因为 eval 只读模型对象和已有的 .odb。这次的缺陷解在同一端面节点上重建了同名集合后再求解；只做这个修复、不加缺陷的对照模型在镜像上判 True |
| ss/cli/abaqus--ansys--autocad/task-10 | ANSYS 分支的最后一步要求 MAPDL 后处理目录的文件清单正好是 `.__tmp__.inp/.out`、`<job>.db/.err/.log`、`recomputed.rst`。12-20 在 ANSYS-ABAQUS-AUTOCAD 镜像上跑了两次，实际多一个 `<job>.lock`，少 `.db` 和 `.log`（检查时 MAPDL 会话还没退出），语义检查全部通过后仍判 False。同事的 ANSYS 备选解的 .db/.rst 和 GT 的 ansys 分支逐字节相同，所以这一分支大概率连 GT 自己都过不了（没单独跑 GT 的 ansys 分支）。这道题现在的备选解用的是 Abaqus 分支，不受影响。修法要先在镜像上弄清会话退出后的实际清单 |
| sse/gui/kicad/task-15 | GT 里 7 个泪滴 zone 没有外框 polygon，KiCad 10 打开后会丢掉。GT 要不要补外框 |
| KiCad 其他题 | gui 11/12/14/18、cli 05/09/12/19/21/23 还有别的 KiCad 10 格式问题（fp_text 换成了 property、stroke 包裹 width、按旧格式逐项比较）。cli 15 的 GT 当前就判 False（cli 02 已在 12-21 修好，见上表）。cli 03/07/15/17 的 init 板和 gui 13 的 GT，KiCad 10.0.2 一打开就崩溃 |
| vgm solidworks 13/30 的图纸 | `drawing.png`、`techdraw_*.pdf`/`FCStd` 还是按旧 GT 画的。task-13 图上沉孔虚线在 4 深处，标注写 5。要不要重新渲染 |
| sse/cli/calculix/task-06 | eval 只看 summary.txt，不做柱坐标变换算出的结果也一样，所以跳过题面要求的变换也能通过 |
| sse/gui/cadence-orcad/task-30 | 题面要求 2:4 / METRIC，GT 是 2.3 / ENGLISH，eval 不检查这一项 |
| kicad--openscad--freecad--blender 01–10 | GT 里的 `04_blender_review.blend` 是 Blender 5.x 存的；题目 source 引的是 Blender 5.2 文档。要确认这个镜像的 Blender 版本 |
| sse/cli/freecad/task-03 | 题面说只在底板开槽，GT 的槽切进了肋 1 mm，eval 的容差没发现 |

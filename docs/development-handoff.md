# ArmBianOS 开发交接

维护约束以 [DELIVERY_POLICY.md](../DELIVERY_POLICY.md) 为准。仓库内
[guard skill](../.agents/skills/guard-dshanpi-a1-cm5/SKILL.md) 为唯一维护入口，
无需复制原服务器的全局 Codex 配置或个人凭据。

## 已有变更

原 A1 基线为 `9a3ce1500ea7d149dabd64247afea21cde920ed9`。CM5 独立 board、DTB、
内核包命名空间及相机/无线扩展见 [变更地图](../.agents/skills/guard-dshanpi-a1-cm5/references/change-map.md)。
原 A1 四个受保护路径必须保持一致。共享扩展加载、多媒体识别和 headers 打包修复需独立评估影响。
历史 CM5 构建与最初 Release 记录已从本机技能归档到
[historical-handoff](../.agents/skills/guard-dshanpi-a1-cm5/references/historical-handoff.md)，其中版本与路径仅描述当时状态。

[BTF ABI 修复说明](kernel-headers-btf-abi.md) 记录了 pahole 缺失导致安装后 headers 改变配置、
外部模块结构大小错误的根因。源码已修复，不代表新版 headers DEB 已发布。
当前已测 A1 使用 vendor 6.1.115 内核，不应因为发行名为 Armbian 就宣称是 upstream mainline。

## 新环境与验证

三仓下载、主机依赖、签名配置和完整构建入口统一见
[dshanpi-build 新服务器手册](https://github.com/dshanpi/dshanpi-build/blob/main/docs/new-server.md)。
源码下载保留 Git 历史，不能用源码 ZIP 代替需要基线检查的 checkout。
从本仓库根执行：

```bash
python3 tools/check-delivery-policy.py
python3 tools/check-repository-hygiene.py
bash .agents/skills/guard-dshanpi-a1-cm5/scripts/a1_cm5_gate.sh source "$PWD"
python3 tools/test-kernel-headers-btf.py
git diff --check
```

完整系统由 dshanpi-build 固定三仓输入和精确包集，再调用本仓库构建。
新增内核/headers 内容必须提高发行版本，验证干净安装、外部模块 ABI 和匹配实板。
镜像自动 GitHub Release 流水线、各板完整硬件验收与新版 headers 发布仍分别追踪，
本次 main 合并和源码检查不替代这些验收。

## CM5/A7 的 6.18 硬件前候选

2026-12-04 的 [PREHW-01 工作计划](rk3576-linux618-prehardware-plan.md) 固定首版目标为
自有 `likuanzheng/linux-6.18` 来源、普通 Linux 6.18.66 和 Noble CLI。
开发分支 `work/cm5-a7-618` 已跟踪自有 origin，同步提交为
`2c7bb1d0212c23234a9f85123eb7a36eecc76776`。
来源核对完成；`mainline618` 构建路线、板级层、headers/包集与镜像仍待实施。
计划按 M0–M6 形成内部候选，硬件到货后进入 H1，再分别适配 EVL 和 Jailhouse。
NPU 和 AI 不进入本轮验收范围，原 A1 与 CM5 vendor 路线继续保留。

动态进度维护源为 [work-plan-status.md](work-plan-status.md)，根目录
`10-DShanPi/work-plan-status.md` 保留链接重定位后的同步副本。
接续任务前读取该表，阶段开始、完成、失败/中断和交接时同步状态、证据与下一步。
详细方案由 PREHW-01 计划维护，执行记录引用所属仓库的 G14 文件。

M0 输入冻结见 [基线报告](cm5-a7-618-m0-baseline.md) 和
[机器可读锁定](evidence/cm5-a7-618-m0-input-lock-2026-12-04.json)。旧镜像与 DEB 归档在
`output/baselines/CM5-A7-618-PREHW-01/m0/`，该目录被 Git 忽略，需单独保留。
后续实现分支使用 `bsp/cm5-a7-mainline618`，M1 从实际 6.18.66 的最小板级层开始。

2026-12-05 已完成 M0 收尾 `df2ab82e1` 和 M1 实现 `fd68764f9`。
M1 [移植说明](cm5-a7-mainline618-port.md)、[硬件映射](hardware/cm5-a7-mainline618-mapping.md)和
[独立验证](testing/cm5-a7-mainline618-validation.md)记录正式板级层、PWM v4 及软件验收。
当前接续 M2：消费 M0 精确 kernel/U-Boot/rkbin，接入 mainline618 的 Hook/配置/DTB，
统一 ttyS0 启动链，隔离 vendor 扩展/profile，并核对 MOTORCOMM_PHY、PWM v4 与必要电源/存储
驱动的内建或模块配套。完整内核/headers/DEB、镜像和实板功能均未随 M1 完成。

用户补充的[配置采纳原则](cm5-a7-config-sources.md)适用于后续实现：核心板上的器件用CM5原版，
核心板外用A7参考DTS。M1初版的HS200/SD50MHz是旧保守策略，现已以 `3715d9279`
恢复来源参数并通过新的独立DTB/schema/契约检查。接续时使用最新配置归属证据，
保留初版报告和历史输入。PMIC低压/关断和PVTM/DVFS的上游迁移差异在规则文档列为未完成。

2026-12-06 的[代码跟踪与进度保存](cm5-a7-618-code-tracking.md)核对正式7份板级/补丁输入、
维护检查器和临时开发树；验证/审计过程另以11份原样文本快照保存。当前适配实现位于本仓库，
linux-6.18 仅保存固定来源，不含这套板级补丁；移交时配套保留两个仓库与独立制品归档。
M2正式内核配置尚未生成，测试.config作为证据保留，不能充当发行配置。

2026-12-06 起，ArmBianOS 的当前改动跟踪分支为 `work/cm5-a7-618`，从保存点 `781e83a97`
创建，包含上述全部实现与证据；原 `bsp/cm5-a7-mainline618` 保留在该保存点。
独立 linux-6.18 仓库也使用 `work/cm5-a7-618`，内容仍是固定的原始内核基线。
两仓同名分支分别跟踪构建/板级适配与内核来源，当前ArmBianOS分支未推送、未设置远端上游。

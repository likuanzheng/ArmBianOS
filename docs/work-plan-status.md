# 10-DShanPi 工作计划与执行状态

更新时间：2026-12-05。当前目标：`CM5-A7-618-PREHW-01`。
状态维护源：`ArmBianOS/docs/work-plan-status.md`（随 Git 提交）。
工作区根目录 `work-plan-status.md` 为链接重定位后的阅读副本。
当前执行者在每轮工作开始、阶段完成、失败/中断及交接时更新维护源并同步副本。

## 当前目标与进度

在硬件到货前，形成采用自有 Linux 6.18 内核的 CM5/NewBeePi A7 无 GUI 镜像，
配套内核、DTB、modules、headers、精确系统包集、构建日志及校验清单。
目标用户空间为 Ubuntu Noble arm64 CLI。NPU 和 AI 排除在验收外。
普通 6.18 基础系统完成后，分别适配 Xenomai 4/EVL 和 Jailhouse，再评估组合运行。

**当前阶段：M0 已完成，M1 待开始。** 自有内核、A7 原有修改、引导固件、工具链和候选
revision 已固定，输入/资料/历史证据保存为 `921e83205`。2026-12-05 补齐 PDF binary 属性、
184 项独立身份/哈希/版本检查、源码归档和 Git bundle 恢复检查，源码门禁通过。
此前“M0 已完成”的超前结论已更正并以实际复核闭环，详见收尾记录及补充清单。
后续实现从 `bsp/cm5-a7-mainline618` 分支开始；精确来源在 M2 接入实际构建。
6.18 板级移植、Armbian 接入、内核/headers 与镜像构建尚未开始。

| 项目 | 当前记录 |
| --- | --- |
| 目标硬件 | DShanPi A1 CM5 / RK3576 ＋ NewBeePi A7；目前无设备 |
| 自有内核仓库 | [linux-6.18/](../../linux-6.18)，origin 为 `likuanzheng/linux-6.18` |
| 开发分支 | `work/cm5-a7-618`，跟踪 `origin/work/cm5-a7-618`；本轮本地核对工作树干净 |
| 固定内核基线 | Linux 6.18.66，`2c7bb1d0212c23234a9f85123eb7a36eecc76776` |
| 官方来源 | `source/linux-6.18.y` 跟踪 `upstream/linux-6.18.y` |
| ArmBianOS | A7 源码 `22418c43e45cb040990a98d1cc40324053b7499e`；采集器 `61be4261d6d059e702c08b4f8abccd246a1a44e9`；M0 输入 `921e83205eadf1bc9bb58e991f49ff7c8417bd68`；后续实现分支 `bsp/cm5-a7-mainline618` |
| 新构建路线 | 拟新增 `BRANCH=mainline618`，尚未实现；内核 Git 分支与 Armbian 路线分别管理 |
| 6.18 镜像 | 尚未生成；当前没有 6.18 构建 UUID 或镜像哈希 |
| 外部包输入 | dshanpi-build、dspi-config checkout 和候选客户端/元包尚未准备 |
| 候选 revision | `25.11.0-trunk+rt618.prehw.1`，已核对高于本地旧包版本 |
| 本轮完成项 | M0 输入提交、PDF binary 属性、184 项独立复核、补充源码归档及 bundle 恢复检查；状态同步与 M1 交接 |

## 计划与证据入口

- [PREHW-01 详细工作计划](rk3576-linux618-prehardware-plan.md)：实施范围、阶段依赖、构建入口及离线验收。
- [Linux 6.18 / EVL / Jailhouse 迁移文档](rk3576-linux618-xenomai4-jailhouse.md)：源码选型、设备树差异、Git 分支和后续功能路线。
- [M0 输入冻结报告](cm5-a7-618-m0-baseline.md)与[输入锁](evidence/cm5-a7-618-m0-input-lock-2026-12-04.json)。
- [M0 执行记录](change-records/CR-2026-12-04-m0-baseline-freeze.md)。
- [M0 收尾记录](change-records/CR-2026-12-05-m0-closeout.md)：实际复核、更正和本地归档交接。
- [M0 收尾清单](evidence/cm5-a7-618-m0-closeout-2026-12-05.json)：独立复核摘要、输入提交与新增归档哈希。
- [当前来源与准备情况](evidence/rk3576-linux618-prehardware-readiness-2026-12-04.json)：自有来源、工程输入和实际缺口。
- [6.18 开发基线证据](evidence/rk3576-linux618-development-baseline-2026-12-04.json)：首次建立分支时的版本与检查结果。
- [工程交接](development-handoff.md)与[交付政策](../DELIVERY_POLICY.md)：源码归属、验证和包交付要求。
- [跟踪文档创建记录](change-records/CR-2026-12-04-work-plan-status.md)。
- [历史检查点](../../CHECKPOINT.md)：2026-12-03 的 vendor 6.1 工作快照；当前 6.18 计划执行状态以本文件为入口。

## 里程碑总表

| 阶段 | 状态 | 已完成/当前证据 | 剩余工作与下一步 | 完成条件 |
| --- | --- | --- | --- | --- |
| M0 固定输入 | 已完成 | 输入提交 `921e83205`；184 项独立复核 PASS；源码归档清单/gzip 和 bundle 恢复 PASS；PDF binary、源码门禁及记录通过 | 从完成的基线创建实现分支，按输入锁进入 M1；远端 push 与异机备份未执行 | 来源可取回，清单包含精确提交、配置/补丁、固件和工具版本，必要输入有可恢复提交 |
| M1 板级移植 | 待开始 | 已有 6.18 参考 DTS 和结构诊断证据 | 在实际 6.18.66 基线上移植 CM5/A7 DTS、串口、供电、存储、网络与 PWM/温控 | 必需驱动/binding 配套，目标 DTB 编译与属性/schema 检查完成 |
| M2 Armbian 接入 | 待开始 | 目前 CM5 只支持 vendor；6.18 专属配置/补丁目录不存在 | 实现 mainline618 Hook/config/DT 导入，处理旧扩展、服务、profile 与引导路径 | 配置导出正确；原 A1 与 CM5 vendor 隔离要求通过 |
| M3 内核与 headers | 待开始 | 6.18 构建 NOT-RUN | 构建内核/DTB/modules/headers DEB，安装实际 headers 包并编译外部模块 | 包身份、版本、Module.symvers、build 链接及 vermagic 配套 |
| M4 精确系统包集 | 待开始 | 外部 checkout 与候选包输入缺失 | 准备 dspi-config、BSP/profile、源/公钥、CLI 元包和精确依赖 | arm64 可安装完整包集，元包锁定本次 6.18；无跨板混装 |
| M5 CLI 镜像 | 待开始 | 6.18 镜像 NOT-RUN | 组装镜像，增加新路线适用的只读内容检查 | 分区、启动文件、目标 DTB、包集及服务检查通过 |
| M6 候选冻结 | 待开始 | 尚无 PREHW-01 产物 | 归档原始镜像/压缩副本、DEB、输入清单、SHA-256、日志与上板步骤 | 详细计划 SW-01–SW-07 均完成，硬件项目单独列明 |
| H1 实板验收 | 等待设备 | 用户确认目前无设备；全部实板项目 NOT-RUN | 设备到货后用独立介质验证启动、基础外设、温控、EL2/PSCI 和恢复 | 实际版本、串口/内核日志与各项实测结果归档 |
| EVL 与 Jailhouse | 后续阶段 | 已有选型与可行性评估，功能验证 NOT-RUN | H1 基础系统通过后分别创建适配和验收任务 | 两套独立验证通过后评估组合运行 |

## 下一轮执行清单

| 顺序 | 任务 | 状态 | 输出/检查 |
| --- | --- | --- | --- |
| 1 | 从固定的 6.18.66 基线梳理 CM5/A7 必需设备和驱动/binding | 待执行 | 串口、PMIC/供电、SD/eMMC、GMAC 和基础 USB 映射 |
| 2 | 解决 PWM/风扇与热保护的目标版本差异 | 待执行 | 可追溯驱动/设备树适配与 thermal/cooling 关系 |
| 3 | 编译目标 DTB 并核对 schema/属性 | 待执行 | 必需节点、pinctrl/供电与驱动配套报告 |
| 4 | 接入 mainline618，消费 M0 的精确内核/U-Boot/rkbin 输入 | 待执行 | 配置导出、自有来源、专属补丁/包空间与 A7 DTB 路径 |

后续依 M3–M6 推进。M4 的仓库/工具准备可提前，版本元包在 M3 包身份确定后冻结。

## 风险、依赖与恢复

| 项目 | 当前情况 | 处理路径 | 影响阶段 |
| --- | --- | --- | --- |
| PWM/风扇与温控 | 旧 DTS 标签与上游 SoC 描述有差异；此前删减风扇的 DTB 仅用于诊断 | 审查控制器驱动/binding、极性频率和 cooling 关系，补齐可追溯修改 | M1、M5、H1 |
| 串口与引导文件 | 新路线的家族默认控制台及 BOOTDIR 需核对 | 统一接线、aliases/stdout-path、SERIALCON/getty 和 DTB 加载路径 | M1、M2、M5 |
| vendor 扩展/服务 | 无 GUI 设置仍会继承板级多媒体/相机/AIC8800 行为 | 按路线处理扩展、自动加载、蓝牙服务、EXTRAWIFI 和 profile | M2、M4 |
| 包输入缺失 | 外部来源和候选客户端/元包尚未准备 | 按三仓职责取得、固定并验证精确本地包集 | M4、M5 |
| 构建或检查失败 | 6.18 构建尚未启动 | 保存 UUID/日志/退出码，修复所属输入，内容变化后递增包版本重试 | M3–M6 |
| 缺少目标设备 | 实际启动、EL2/PSCI、外设与温控未验证 | 先完成软件候选；设备到位后进入 H1 | H1 及后续功能 |

## Git 跟踪提醒

| 对象 | 保存方式与边界 |
| --- | --- |
| 源码、文档、必要参考输入、输入锁与状态维护源 | 在 ArmBianOS 内以本地 Git 提交保存；当前尚未 push |
| 根目录状态与工作区 docs 阅读副本 | 仓库外派生副本；分别从 `ArmBianOS/docs/` 的维护源同步 |
| 原始参考 DTS/原理图/手册 | 不可变副本已进入 `ArmBianOS/docs/reference/`，原始哈希已核对 |
| `cache/`、`.tmp/`、`userpatches/` | 被 Git 忽略；当前 userpatches 只有两个与正式模板相同的文件，后续专属改动需回收到正式输入 |
| 镜像、DEB、日志、Git bundle | 保存于 `ArmBianOS/output/baselines/CM5-A7-618-PREHW-01/m0/`，源码 Git 不保存这些制品 |
| Git 代理/凭据、主机环境和安装工具 | 不提交个人配置；清单保存非敏感来源、包版本和哈希，跨机重建 |

本地归档仍在同一磁盘，异机备份尚未执行。后续发现新的构建依赖或缓存私改时，先提醒并
落实正式来源或归档，再继续对应阶段。

## 产物与验证状态

| 对象 | 当前状态 | 证据或后续登记内容 |
| --- | --- | --- |
| 自有内核 Git 基线 | PASS | 上述 6.18.66 精确提交；跟踪 origin 同名开发分支 |
| 计划、工程政策和 CM5 source gate | PASS（文档/静态） | [计划记录](change-records/CR-2026-12-04-linux618-prehardware-plan.md)及本轮跟踪文档记录 |
| 6.18 内核/DTB/headers DEB | NOT-RUN | 后续记录包名、版本、架构、kernel release、大小和 SHA-256 |
| headers 安装与外部模块编译 | NOT-RUN | 后续记录 arm64 安装日志、模块构建与 vermagic |
| 6.18 PREHW-01 镜像 | NOT-RUN | 后续记录路径、大小、SHA-256、UUID 和镜像检查报告 |
| 旧 A7 vendor 6.1.115 镜像 | M0 重算 SHA-256 和归档字节比较 PASS | [6.1 候选证据](evidence/rk3576-el2-psci-baseline-2026-12-03.json)；实板启动 NOT-RUN |
| 实板、EVL、Jailhouse | NOT-RUN | 分别保存启动、基础接口、实时和隔离测试证据 |

## 状态同步规则

执行状态使用“待开始、进行中、已完成、阻塞、等待设备、后续阶段”。
测试结果使用 `PASS`、`FAIL`、`NOT-RUN`，与执行状态分别填写。

每轮先核对实际分支、工作树、任务进程和既有产物，再更新当前阶段与下一轮清单。
阶段完成时填写输出路径、源码/包哈希、日志或报告链接；阶段部分完成时保留剩余项。
失败或中断时记录原因、退出码、可复用产物和恢复步骤。长构建开始时登记进程/会话标识、
构建 UUID 与日志位置，结束后补齐结果，未重新核对的进程按“状态待核对”记录。

由实际执行者更新本文件；详细技术方案维护在工作计划，原始证据和 G14 记录保存在所属
仓库。动态状态维护在 ArmBianOS 文档源中，根目录副本同步重定位相对链接；历史记录按日期追加，保留先前事实。
下次接续先读取本文件及当前阶段的证据，再推进“下一轮执行清单”。

## 执行日志

| 日期 | 执行者 | 工作与结果 | 当前状态/下一步 | 证据 |
| --- | --- | --- | --- | --- |
| 2026-12-04 | 用户与 Codex | 完成自有 kernel 下载、官方 6.18 来源分支及开发分支准备，随后建立 origin 跟踪 | M0 来源检查完成；继续固定工程与固件输入 | [开发基线](evidence/rk3576-linux618-development-baseline-2026-12-04.json)、[准备情况](evidence/rk3576-linux618-prehardware-readiness-2026-12-04.json) |
| 2026-12-04 | Codex | 完成 PREHW-01 计划，定义 M0–M6/H1 和离线验收 | 计划已建立；实现和构建待开始 | [详细计划](../../docs/rk3576-linux618-prehardware-plan.md)、[变更记录](change-records/CR-2026-12-04-linux618-prehardware-plan.md) |
| 2026-12-04 | Codex | 新增根目录工作跟踪入口，初始化真实状态和更新规则 | M0 进行中；下一步审查固定原有 A7 输入 | [本轮记录](change-records/CR-2026-12-04-work-plan-status.md) |
| 2026-12-04 | Codex | 完成 M0：A7 源码复验/本地提交、参考输入纳管、引导固件/工具链/revision 锁定和旧制品归档；提醒 Git 不覆盖的本机及制品状态 | M0 已完成；下一步 M1 板级移植 | [M0 报告](cm5-a7-618-m0-baseline.md)、[执行记录](change-records/CR-2026-12-04-m0-baseline-freeze.md) |
| 2026-12-05 | 主 Agent | 复核后更正此前完成结论：资料/证据未提交，报告宣称的源码归档缺失；修正 PDF binary 属性，源码门禁通过；开始独立制品复核和 M0 收尾 | M0 收尾，M1 待开始 | [收尾记录](change-records/CR-2026-12-05-m0-closeout.md) |
| 2026-12-05 | 主 Agent、测试角色 | 保存 M0 输入提交 `921e83205`，184 项独立复核通过；补齐 ArmBianOS bundle、两份源码 tar 和复核原始归档；独立恢复、清单/抽样字节及 gzip 检查通过 | M0 已完成；下一步创建实现分支并进入 M1 | [收尾清单](evidence/cm5-a7-618-m0-closeout-2026-12-05.json) |

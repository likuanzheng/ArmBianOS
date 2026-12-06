# 10-DShanPi 工作计划与执行状态

更新时间：2026-12-06。当前目标：`CM5-A7-618-PREHW-01`。
状态维护源：`ArmBianOS/docs/work-plan-status.md`（随 Git 提交）。
工作区根目录 `work-plan-status.md` 为链接重定位后的阅读副本。
当前执行者在每轮工作开始、阶段完成、失败/中断及交接时更新维护源并同步副本。

## 当前目标与进度

在硬件到货前，形成采用自有 Linux 6.18 内核的 CM5/NewBeePi A7 无 GUI 镜像，
配套内核、DTB、modules、headers、精确系统包集、构建日志及校验清单。
目标用户空间为 Ubuntu Noble arm64 CLI。NPU 和 AI 排除在验收外。
普通 6.18 基础系统完成后，分别适配 Xenomai 4/EVL 和 Jailhouse，再评估组合运行。

**当前阶段：M0完成；M1初版软件通过，新增来源规则已落实，原版PMIC/DVFS兼容项待迁移；M2待开始。** 自有内核、A7 原有修改、引导固件、工具链和候选
revision 已固定，输入/资料/历史证据保存为 `921e83205`。2026-12-05 补齐 PDF binary 属性、
184 项独立身份/哈希/版本检查、源码归档和 Git bundle 恢复检查，源码门禁通过。
此前“M0 已完成”的超前结论已更正并以实际复核闭环，详见收尾记录及补充清单。
实现分支 `bsp/cm5-a7-mainline618` 已从 M0 收尾提交 `df2ab82e1` 创建；精确来源在 M2 接入实际构建。
M1 实现为 `fd68764f9`：核心板/底板 DTS、PWM v4 连续输出及配套 binding 已保存。
独立重放的 DTB、12 组硬件/配置契约、5 个拒绝用例、全量/定向 schema 和四对象 W=1 编译通过。
软件验收保留 5 条上游 DTC 告警及 checkpatch 的 4 条风格提示，全部实板项目仍为 NOT-RUN。
Armbian 接入、内核/headers 与镜像构建尚未开始。

2026-12-05 新增配置采纳原则：核心板器件用 CM5 原版配置，核心板外器件用 A7 DTS 配置。
已按此原则将eMMC恢复CM5原版HS400/ES，将SD恢复A7 6.18的200MHz/SDR104/nativePWREN，
并补齐PMIC reset绑定迁移，实现提交 `3715d9279`；新DTB、schema、12契约和5拒绝用例通过。
新DTB174955字节，SHA-256 `9093d78e770d122a2f96e735121f88ff5a8f2d847b4eb0808370b2f689112f2f`。
核对还发现PMIC低压阈值/关断序列和CPU PVTM/DVFS未达到原版行为等价，保持为迁移项，
不随DTB/schema通过关闭。历史M1完成记录保留，规则见[配置来源](cm5-a7-config-sources.md)。

2026-12-06 进度保存与Git跟踪核对：本轮开始时实现/证据已保存到 `e765869b6`，
专属层7份输入、维护检查器及必要参考/摘要均有提交；原 `linux-6.18` 工作树干净。
本轮补齐11份验证/审计脚本及探针的原样Git快照，26项临时源码审计通过；三树改动均可由已提交的补丁/DT重建。
正式代码位于ArmBianOS，内核fork本身尚无板级适配提交；两仓需要配套保留。
详见[跟踪与保存报告](cm5-a7-618-code-tracking.md)。当前继续保留M1兼容项和M2待办，不启动新构建。

2026-12-06 按用户要求，ArmBianOS 从保存点 `781e83a97` 创建并切换到 `work/cm5-a7-618`，
与独立内核开发分支同名，继承目前全部改动。后续提交使用该分支；原
`bsp/cm5-a7-mainline618` 保留为先前保存点。ArmBianOS 新分支当前仅本地，未设置远端上游。

| 项目 | 当前记录 |
| --- | --- |
| 目标硬件 | DShanPi A1 CM5 / RK3576 ＋ NewBeePi A7；目前无设备 |
| 自有内核仓库 | [linux-6.18/](../../linux-6.18)，origin 为 `likuanzheng/linux-6.18` |
| 开发分支 | `work/cm5-a7-618`，跟踪 `origin/work/cm5-a7-618`；本轮本地核对工作树干净 |
| 固定内核基线 | Linux 6.18.66，`2c7bb1d0212c23234a9f85123eb7a36eecc76776` |
| 官方来源 | `source/linux-6.18.y` 跟踪 `upstream/linux-6.18.y` |
| ArmBianOS | 当前改动跟踪分支 `work/cm5-a7-618`，从保存点 `781e83a97` 创建；M0输入 `921e83205`、收尾 `df2ab82e1`；M1实现 `fd68764f9`、来源纠正 `3715d9279` 均在分支历史中 |
| 新构建路线 | 拟新增 `BRANCH=mainline618`，尚未实现；内核 Git 分支与 Armbian 路线分别管理 |
| 6.18 镜像 | 尚未生成；当前没有 6.18 构建 UUID 或镜像哈希 |
| 外部包输入 | dshanpi-build、dspi-config checkout 和候选客户端/元包尚未准备 |
| 候选 revision | `25.11.0-trunk+rt618.prehw.1`，已核对高于本地旧包版本 |
| 本轮完成项 | M0 收尾；M1 硬件映射、DTS/驱动/绑定实现、独立重放与软件验收；状态同步与 M2 交接 |

## 计划与证据入口

- [PREHW-01 详细工作计划](rk3576-linux618-prehardware-plan.md)：实施范围、阶段依赖、构建入口及离线验收。
- [Linux 6.18 / EVL / Jailhouse 迁移文档](rk3576-linux618-xenomai4-jailhouse.md)：源码选型、设备树差异、Git 分支和后续功能路线。
- [M0 输入冻结报告](cm5-a7-618-m0-baseline.md)与[输入锁](evidence/cm5-a7-618-m0-input-lock-2026-12-04.json)。
- [M0 执行记录](change-records/CR-2026-12-04-m0-baseline-freeze.md)。
- [M0 收尾记录](change-records/CR-2026-12-05-m0-closeout.md)：实际复核、更正和本地归档交接。
- [M0 收尾清单](evidence/cm5-a7-618-m0-closeout-2026-12-05.json)：独立复核摘要、输入提交与新增归档哈希。
- [M1 硬件映射](hardware/cm5-a7-mainline618-mapping.md)：真实 CM5 电路、A7 参考推断及待实测项。
- [M1 移植交接](cm5-a7-mainline618-port.md)、[独立验证](testing/cm5-a7-mainline618-validation.md)及
  [验证摘要](evidence/cm5-a7-618-m1-validation-2026-12-05.json)：实现输入、DTB/对象哈希与 M2 要求。
- [配置采纳原则及审计](cm5-a7-config-sources.md)：器件位置与来源、原版参数恢复及剩余迁移差异。
- [来源修正验证](testing/cm5-a7-config-source-validation.md)与[新证据摘要](evidence/cm5-a7-config-source-validation-2026-12-06.json)：本轮选定参数的软件验证及原版行为未完成项。
- [代码跟踪与保存](cm5-a7-618-code-tracking.md)及[文件清单](evidence/cm5-a7-618-code-tracking-2026-12-06.json)：源码/补丁/验证脚本的Git归属及输出目录边界。
- [当前来源与准备情况](evidence/rk3576-linux618-prehardware-readiness-2026-12-04.json)：自有来源、工程输入和实际缺口。
- [6.18 开发基线证据](evidence/rk3576-linux618-development-baseline-2026-12-04.json)：首次建立分支时的版本与检查结果。
- [工程交接](development-handoff.md)与[交付政策](../DELIVERY_POLICY.md)：源码归属、验证和包交付要求。
- [跟踪文档创建记录](change-records/CR-2026-12-04-work-plan-status.md)。
- [历史检查点](../../CHECKPOINT.md)：2026-12-03 的 vendor 6.1 工作快照；当前 6.18 计划执行状态以本文件为入口。

## 里程碑总表

| 阶段 | 状态 | 已完成/当前证据 | 剩余工作与下一步 | 完成条件 |
| --- | --- | --- | --- | --- |
| M0 固定输入 | 已完成 | 输入提交 `921e83205`；184 项独立复核 PASS；源码归档清单/gzip 和 bundle 恢复 PASS；PDF binary、源码门禁及记录通过 | 实现分支已从收尾 `df2ab82e1` 创建；远端 push 与异机备份未执行 | 来源可取回，清单包含精确提交、配置/补丁、固件和工具版本，必要输入有可恢复提交 |
| M1 板级移植 | 初版软件通过；新增原版兼容项待处理 | 初版 `fd68764f9` 和来源纠正 `3715d9279` 的独立 DTB/schema/契约通过；旧四对象结果适用未变驱动 | 按CM5原版继续处理PMIC低压/关断及PVTM/DVFS差异；实际外设与最高速率留H1 | 必需驱动/binding 配套，新增原版兼容差异显式闭环，目标DTB及属性/schema检查完成 |
| M2 Armbian 接入 | 待开始 | 目前 CM5 只支持 vendor；M1 已建立 6.18 专属板级补丁层，构建路线/内核配置尚未实现 | 实现 mainline618 Hook/config/DT 导入，处理旧扩展、服务、profile 与引导路径 | 配置导出正确；原 A1 与 CM5 vendor 隔离要求通过 |
| M3 内核与 headers | 待开始 | 6.18 构建 NOT-RUN | 构建内核/DTB/modules/headers DEB，安装实际 headers 包并编译外部模块 | 包身份、版本、Module.symvers、build 链接及 vermagic 配套 |
| M4 精确系统包集 | 待开始 | 外部 checkout 与候选包输入缺失 | 准备 dspi-config、BSP/profile、源/公钥、CLI 元包和精确依赖 | arm64 可安装完整包集，元包锁定本次 6.18；无跨板混装 |
| M5 CLI 镜像 | 待开始 | 6.18 镜像 NOT-RUN | 组装镜像，增加新路线适用的只读内容检查 | 分区、启动文件、目标 DTB、包集及服务检查通过 |
| M6 候选冻结 | 待开始 | 尚无 PREHW-01 产物 | 归档原始镜像/压缩副本、DEB、输入清单、SHA-256、日志与上板步骤 | 详细计划 SW-01–SW-07 均完成，硬件项目单独列明 |
| H1 实板验收 | 等待设备 | 用户确认目前无设备；全部实板项目 NOT-RUN | 设备到货后用独立介质验证启动、基础外设、温控、EL2/PSCI 和恢复 | 实际版本、串口/内核日志与各项实测结果归档 |
| EVL 与 Jailhouse | 后续阶段 | 已有选型与可行性评估，功能验证 NOT-RUN | H1 基础系统通过后分别创建适配和验收任务 | 两套独立验证通过后评估组合运行 |

## 下一轮执行清单

| 顺序 | 任务 | 状态 | 输出/检查 |
| --- | --- | --- | --- |
| 0 | 核对原CM5的PMIC低压/关断和PVTM/DVFS机制，落实6.18对应实现 | 待处理 | 原始驱动/序列/OPP来源见配置采纳审计；不得把已有schema通过当作行为等价 |
| 1 | 接入 mainline618，消费 M0 的精确内核/U-Boot/rkbin 输入 | 待执行 | BOARD Hook/BRANCH 选择、配置导出、自有来源与补丁/包空间 |
| 2 | 固定普通 6.18 配置与启动依赖 | 待执行 | PWM v4、MOTORCOMM_PHY、RK806/I2C、存储/USB、cpufreq/thermal，根文件系统与 initramfs 驱动配套 |
| 3 | 对齐 UART0 与 A7 引导路径，隔离 vendor 扩展及 profile | 待执行 | ttyS0/getty、BOOTDIR/DTB、旧多媒体/相机/AIC8800 服务及 EXTRAWIFI |
| 4 | 导出配置并回归原 A1/CM5 vendor | 待执行 | 最终配置和来源正确，原板行为/命名空间保留，进入 M3 包构建 |

后续依 M3–M6 推进。M4 的仓库/工具准备可提前，版本元包在 M3 包身份确定后冻结。

## 风险、依赖与恢复

| 项目 | 当前情况 | 处理路径 | 影响阶段 |
| --- | --- | --- | --- |
| CM5原版电源/DVFS兼容 | 原版PMIC低压/关断序列、power-off状态和CPU PVTM/binning/低温机制未等价迁移 | 以原CM5配置/驱动为依据补齐目标实现并独立验证；不复制无解析入口的属性冒充支持 | M1补充、M2、H1 |
| PWM/风扇与温控 | M1 已补连续 PWM v4、binding 与 cooling；实际风扇电路/供电未知，驱动解绑不保证保持输出 | M2 配置内建所需驱动；H1 验证波形、起转/失效状态和温控，保留所有保护 | M2、M5、H1 |
| 串口与引导文件 | 新路线的家族默认控制台及 BOOTDIR 需核对 | 统一接线、aliases/stdout-path、SERIALCON/getty 和 DTB 加载路径 | M1、M2、M5 |
| vendor 扩展/服务 | 无 GUI 设置仍会继承板级多媒体/相机/AIC8800 行为 | 按路线处理扩展、自动加载、蓝牙服务、EXTRAWIFI 和 profile | M2、M4 |
| 包输入缺失 | 外部来源和候选客户端/元包尚未准备 | 按三仓职责取得、固定并验证精确本地包集 | M4、M5 |
| 构建或检查失败 | 6.18 构建尚未启动 | 保存 UUID/日志/退出码，修复所属输入，内容变化后递增包版本重试 | M3–M6 |
| 缺少目标设备 | 实际启动、EL2/PSCI、外设与温控未验证 | 先完成软件候选；设备到位后进入 H1 | H1 及后续功能 |

## Git 跟踪提醒

| 对象 | 保存方式与边界 |
| --- | --- |
| 源码、文档、必要参考输入、输入锁与状态维护源 | 在 ArmBianOS 内以本地 Git 提交保存；当前尚未 push |
| 6.18内核仓库与专属补丁层 | linux-6.18保存固定来源；当前适配代码在ArmBianOS专属层，不能仅保存其中一个仓库 |
| 历史验证过程代码 | 原始输出脚本/探针及本轮审计的11份文本快照和哈希保存在docs/evidence/cm5-a7-618-script-snapshots/；维护检查器在tools/ |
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
| M1 板级 DTB 与相关驱动局部编译 | PASS（软件） | 175216 字节，SHA-256 `47ca468b639ab61b303cb6cb2b38ef0c1605932174c50cc5953a014a9e7c99c8`；独立 schema/契约与四对象通过 |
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
| 2026-12-05 | 主 Agent | M0 收尾提交 `df2ab82e1` 后创建 `bsp/cm5-a7-mainline618`，派发硬件映射、板级实现与测试准备；Git 与主状态由主 Agent 独占维护 | M1 进行中，M2–M6 未开始 | BSP-0005，硬件/源码/测试独立报告完成后汇总 |
| 2026-12-05 | 主 Agent、硬件/嵌入式/测试角色 | 完成 M1 实现 `fd68764f9`；落实 UART0、RK806、S3 eMMC、YT8521S 和 A7 参考外设；独立 DTB/schema、12 契约、5 拒绝用例、四对象与隔离门禁通过 | M1 软件验收完成，M2 待开始；全部实板项目 NOT-RUN | [M1 验证摘要](evidence/cm5-a7-618-m1-validation-2026-12-05.json) |
| 2026-12-05 | 用户、主Agent、嵌入式/测试角色 | 确定按器件位置采纳配置；实现 `3715d9279` 恢复CM5 eMMC HS400、A7 SD SDR104/nativePWREN和RK806 reset-mode；独立新DTB/schema/12契约/5拒绝通过 | 新规则与可对应参数已落实；PMIC低压/关断及PVTM/DVFS等价迁移仍待处理 | [配置采纳与差异](cm5-a7-config-sources.md) |
| 2026-12-06 | 主Agent、嵌入式审计角色 | 保存进度，核对专属代码/内核工作树/临时实现；26项审计通过，补齐11份验证/审计过程源码的原样快照和文件跟踪清单 | 代码及进度本地保存；M1原版兼容项和M2正式配置/接入待处理 | [跟踪报告](cm5-a7-618-code-tracking.md) |
| 2026-12-06 | 主Agent | 从781e83a97创建并切换ArmBianOS的work/cm5-a7-618，继承现有9个相对main的提交；与内核开发分支同名 | 后续改动在新分支提交，当前未设置远端上游/未push | [分支记录](change-records/CR-2026-12-06-development-tracking-branch.md) |

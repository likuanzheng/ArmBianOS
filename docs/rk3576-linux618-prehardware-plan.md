# CM5/A7 自有 Linux 6.18 内核的硬件到货前镜像计划

计划日期：2026-12-04。需求：`REQ-CM5-RT618-007`。
目标硬件为 DShanPi A1 CM5（RK3576）与 NewBeePi A7 底板。
候选标识为 `CM5-A7-618-PREHW-01`，使用 Ubuntu Noble arm64 CLI。

## 1. 本轮目标与完成条件

硬件到货前形成一版可交接用于首轮上板的内部候选：完整 `.img`、精确配套的内核/DTB/
headers DEB、构建输入清单、日志、SHA-256 和首次上板检查表。
镜像内核从用户自己的 `likuanzheng/linux-6.18` 获取，以完整 commit 固定来源。
候选状态为 `PREHW`；启动、外设电气行为、EL2/PSCI 和长期稳定性在设备到货后验收。

本文建立实施范围和检查条件；最新执行状态以
[工作计划跟踪](work-plan-status.md) 为准。2026-12-05 已完成 M0 和 M1 软件验收，
M2 构建接入及完整内核/镜像构建尚未开始。
按里程碑推进，完成 M0–M6 作为硬件到货前的验收边界。

| 范围 | 首版安排 |
| --- | --- |
| 基础系统 | 串口控制台、SD 启动/rootfs、eMMC 描述、SMP、中断/定时器、PMIC/供电、温控/风扇、有线网络、必要 USB |
| 系统组件 | Noble CLI、SSH、板级 BSP/profile、dspi-config、签名源客户端和精确版本元包 |
| 包与开发接口 | 内核、DTB、modules、headers 配套；验证外部模块编译和 vermagic |
| NPU、AI | 排除在实现与验收范围外；共用供电和热保护按硬件关系保留 |
| 桌面、多媒体、相机、Wi-Fi/蓝牙、PCIe、40P 扩展 | 首版采用最小依赖，后续逐项适配；现有 vendor 功能继续保留 |
| Xenomai 4、Jailhouse | 本版建立普通 6.18 基础系统；后续分别验证，两套通过后再评估同时运行 |

## 2. 已核对的起点

| 项目 | 当前事实 | 对计划的影响 |
| --- | --- | --- |
| 自有内核 | `/home/lk/10-DShanPi/linux-6.18`，当前 `work/cm5-a7-618` | 用户所称的 cm5-a7-618 对应该开发分支 |
| 版本与提交 | 6.18.66，`2c7bb1d0212c23234a9f85123eb7a36eecc76776` | 首版固定此提交，候选验证期间不自动追踪新 tip |
| 远端跟踪 | 开发分支已跟踪 `origin/work/cm5-a7-618`；来源分支跟踪 `upstream/linux-6.18.y` | 本轮重新查询自有远端，提交一致，内核工作树干净 |
| HTTP 元数据 | 自有 fork 在固定提交下的 Makefile 与本地内容相同 | 满足当前框架 Git 获取与 HTTP 版本识别的来源检查 |
| ArmBianOS | `bsp/newbeepi-a7-vendor-6.1`，HEAD `5a8a000b98b6783a3fc6dabf9ce9d2845395c779`，含原有未提交 A7 修改和文档 | 开始 6.18 实现前审查并固定所需输入；新 worktree 不自动携带这些修改 |
| 构建路线 | CM5 当前 `KERNEL_TARGET=vendor`；6.18 配置及补丁目录尚不存在 | `mainline618` 是本计划要实现的路线 |
| 旧镜像 | vendor 6.1.115/A7 CLI 已有镜像和 SHA-256，实板启动为 NOT-RUN | 保留作对照和后续回退候选，实板回退能力单独验收 |
| 6.18 DTS | 有参考 DTS，缺配套来源；之前对 EVL 6.18.65 的诊断发现 PWM/视频标签差异 | 在实际 6.18.66 基线上重做板级移植和检查 |
| 外部发行输入 | 工作区尚无 dshanpi-build、dspi-config checkout；output/debs 未发现候选客户端/元包 | M4 需取得并锁定这些输入，镜像组装前落实精确包集 |
| 主机 | x86_64 WSL，16 CPU，约 264 GiB 可用磁盘；GCC 11.4、dtc、QEMU 用户态、pahole 可用 | 工具存在性已检查；实际工具链、内存及 BTF 条件在 M0/M3 核对 |

本轮起点检查见维护仓库中的
`docs/evidence/rk3576-linux618-prehardware-readiness-2026-12-04.json`。
Git 远端跟踪关系由用户近期操作更新；早期下载记录保留当时状态。

## 3. 源码和版本组织

| 位置 | 本计划职责 |
| --- | --- |
| 自有内核仓库 | 保存官方 6.18 来源和开发过程；`source/linux-6.18.y` 保持干净，`work/cm5-a7-618` 用于调试与适配提交 |
| ArmBianOS | 按 G13 维护正式板级 DTS、内核配置、驱动补丁、BSP、构建 Hook 和镜像检查 |
| dshanpi-build | 固定来源/工具/精确包集，准备客户端和版本元包，编排正式 APT/镜像发行 |
| dspi-config | 通用用户配置工具；板型差异由 ArmBianOS 的 BSP profile 描述 |

首版构建采用“自有 fork 的固定基线＋ArmBianOS 的正式板级输入”。在内核工作分支
调试完成后，驱动/架构修复导出到专属补丁层，DTS/DTSI 回收到 `dt/`，配置回收到
`config/kernel/`。候选清单同时记录内核基线与 ArmBianOS 提交、补丁和配置摘要。
同一修改已经包含在内核来源提交时，构建补丁层逐项消除重复应用。

ArmBianOS 拟使用独立短期实现分支 `bsp/cm5-a7-mainline618`；开始前保存已审查的原有
修改，保留 vendor 路线。原 A1 四个受保护路径和 CM5 内核命名空间由 source gate 校验。

M0 已将首个候选 revision 固定为 `25.11.0-trunk+rt618.prehw.1`，Debian 排序高于本地
已用版本；后续改变安装内容时递增，保留旧包及旧清单。
候选标识、内核版本、Debian revision 和未来 Release tag 分别记录。

## 4. 工作里程碑与依赖

| 阶段 | 主要任务 | 交付物 | 进入下一阶段的条件 | 当前状态 |
| --- | --- | --- | --- | --- |
| M0：固定输入 | 核对自有内核远端、整理 ArmBianOS 原有修改、固定引导固件/工具链与 revision | 来源清单、对照基线和差异表 | 必要来源可取回，工作树归属清晰，版本可区分 | 已完成，见 M0 基线报告 |
| M1：6.18 板级层 | CM5 核心板＋A7 底板 DTS/DTSI、驱动匹配、供电与温控、串口和启动介质 | 目标 DTS、最小驱动修复、DTC/schema 报告 | 必需节点引用和 binding 配套，诊断删减项已明确处理 | 2026-12-05 软件验收完成，见移植/独立验证报告；实板待 H1 |
| M2：Armbian 接入 | 新增 mainline618 Hook/config/DT 导入；按路线处理扩展、服务与 profile | 专属构建路线、配置导出、回归报告 | 来源/补丁/配置/DTB/引导文件和扩展选择正确，vendor 路线保持原行为 | 待实施 |
| M3：内核及 headers | 构建 Image/modules/DTB/DEB；安装配套 headers 并编译外部模块 | 内核/DTB/headers 包、ABI 与安装检查记录 | 包身份、配置、Module.symvers、build 链接及 vermagic 配套 | 待实施 |
| M4：精确系统包集 | 准备 dspi-config、BSP/profile、keyring/repository、CLI 元包及本地依赖集合 | 固定版本与哈希的候选包目录、组件清单 | arm64 rootfs 可安装精确依赖，元包指向本次 6.18，无跨板混装 | 待实施 |
| M5：CLI 镜像组装 | 固定引导链＋6.18 包集＋Noble rootfs，检查分区/启动路径/内容 | 完整 `.img`、构建 UUID/日志和镜像检查报告 | 新路线专用的软件检查通过 | 待实施 |
| M6：候选冻结 | 归档包、未压缩镜像和压缩副本，生成校验及首轮上板手册 | PREHW-01 交接目录 | 第 7 节离线验收全部完成，实板项目明确为 NOT-RUN | 待实施 |
| H1：硬件验收 | 串口启动、基础外设、温控、EL2/PSCI、重启恢复 | 对应实板证据和修复版本 | 基础系统通过后启动 EVL/Jailhouse 独立适配 | 等待设备 |

M1 与 M2 在接口明确后可交替推进。M4 的仓库/工具准备可提前，版本元包在 M3 包身份
确定后冻结。按阶段验收推进，优先解决串口、供电、存储和散热上的阻塞。

```mermaid
flowchart TD
    A[M0 固定自有内核和工程输入] --> B[M1 移植板级层与必要驱动]
    B --> C[M2 接入 mainline618 并导出配置]
    C --> D{源码 配置和路线隔离通过}
    D -->|否| E[定位 DTS 驱动 Hook 或配置差异]
    E --> B
    D -->|是| F[M3 构建内核 DEB 和 headers]
    F --> G{包安装与外部模块编译通过}
    G -->|否| H[修复配方 配置或 ABI 后递增版本]
    H --> F
    A --> I[M4 准备外部客户端和精确包集]
    G -->|是| I
    I --> J{精确依赖与 profile 通过}
    J -->|否| K[补齐来源或本地包后复查]
    K --> I
    J -->|是| L[M5 组装并只读检查 CLI 镜像]
    L --> M{镜像内容与启动路径通过}
    M -->|否| N[修复所属输入并重建受影响产物]
    N --> C
    M -->|是| O[M6 归档 PREHW 候选和上板步骤]
    O --> P[H1 设备到货后实测启动及基础接口]
    P --> Q[分别推进 EVL 与 Jailhouse]
```

## 5. 关键实施项

### 5.1 M0：来源和回退输入

执行结果和 Git 跟踪边界见 [M0 基线报告](cm5-a7-618-m0-baseline.md)。
root/docs 阅读副本从仓库维护源同步；`output/` 中制品需独立归档。

记录自有内核 URL/commit、实际源码差异、ArmBianOS commit、补丁与配置摘要、参考 DTS
哈希、工具链和引导链来源。旧 A7 镜像 SHA-256 为
`c0e2f93bb1b561e82c26d5009904e55a7abc8b7480252cc6b4eb77b68bc870a9`，
路径和构建 UUID 见迁移文档第 13 节；复用前重新核对文件与哈希。

引导链先沿用当前 CM5 候选组合，固定实际 U-Boot commit/补丁及 DDR v1.09、BL31 v1.20、
BL32 v1.06 文件哈希。若启动协议需要调整，在 CM5 专属层实施并更新清单。
检查构建空间、内存、BTF 工具依赖和交叉编译器的实际选择。

### 5.2 M1：板级与必要驱动

使用所选 6.18.66 的 RK3576 SoC DTSI 和 binding，按核心板、底板拆分硬件描述。
先落实 PMIC/regulator、CPU/时钟/复位、pinctrl、电压域、SD/eMMC、UART、GMAC/PHY、
基础 USB 和散热路径，补充目标板 compatible 的 schema。

重点核对以下差异：

- 串口：参考上游板可使用 serial0，当前家族对非 vendor 路线默认 ttyS2。依据真实 CM5/A7
  接线核对 aliases、stdout-path、SERIALCON、earlycon 和 init/systemd getty，保持完整路径一致。
- PWM/风扇：旧 DTS 的 `pwm2_8ch_3` 等标签在目标 SoC 描述中缺失；按控制器版本检查
  binding、时钟/复位、中断及驱动支持。需移植的 PWM 实现形成可追溯补丁。
- 温控：保留 CPU 热保护与 cooling 关系，核对目标驱动、传感器、风扇 PWM 极性/频率及
  供电。之前移除风扇的 DTC 诊断文件继续仅用于定位问题。
- 供电：NPU 不进入本轮功能验收，共用 regulator、PMIC 输出和其他节点引用按电路关系处理。
- 板型：保持 CM5/A7 的 model/compatible 和独立 DTB 路径，原 A1 与原 CM5 base-v1 分别回归。

运行 CPP/DTC、目标 DTB 的 schema 检查及反编译属性核对。新增错误修复后重跑，
上游或工具版本已有的无关告警按来源和影响登记。电气条件缺少资料时保持待核对，
先推进可独立验证的源码工作。

### 5.3 M2：构建接入与组件裁剪

拟实现的有效内核参数如下，当前配置尚不支持该路线：

```bash
KERNELSOURCE='https://github.com/likuanzheng/linux-6.18.git'
KERNELBRANCH='commit:2c7bb1d0212c23234a9f85123eb7a36eecc76776'
KERNEL_MAJOR_MINOR='6.18'
LINUXFAMILY='rk3576-dshanpi-a1-cm5'
LINUXCONFIG='linux-rk3576-dshanpi-a1-cm5-mainline618'
KERNELPATCHDIR='rk3576-dshanpi-a1-cm5-mainline-6.18'
```

配置 Hook 在家族配置后设置内核参数，并在配置导出中核对最终值。
补丁层提供 `0000.patching_config.yaml`、DTS/DTSI 导入和 DT Makefile 规则。
`BRANCH=mainline618` 是 Armbian 路线名，独立于内核 Git 分支 `work/cm5-a7-618`。

继续显式选择当前 U-Boot 目录和专属补丁层，检查新 BRANCH 下 BOOTDIR 的默认值，
核对 U-Boot control DT 与启动时加载的 Linux DT 各自用途及路径。
配置中保持 SMP、PSCI、GICv2、架构定时器、CPU hotplug、模块、initramfs 和根文件系统
所需驱动；存储驱动采用内建或与 initramfs 一致的加载方案。

`BUILD_DESKTOP=no` 只控制桌面。当前 CM5 仍默认启用多媒体、相机与 AIC8800 扩展，
并安装模块自动加载、蓝牙服务和 vendor overlay 目录。mainline618 需要完整梳理这些
Hook、服务及 `EXTRAWIFI` 补丁，用路线条件控制所选组件。
BSP profile 只列出本次包集实际提供并完成软件核对的选项，A7 的 USB/PCIe 资源分配
按板级设计维护。现有 vendor 扩展、profile 和验收要求继续保留。

### 5.4 M3：内核与 headers 配套

预期独立包名为：

```text
linux-image-mainline618-rk3576-dshanpi-a1-cm5
linux-dtb-mainline618-rk3576-dshanpi-a1-cm5
linux-headers-mainline618-rk3576-dshanpi-a1-cm5
```

核对实际 KERNEL_HAS_WORKING_HEADERS、包名、arm64 架构、Debian 版本、kernel release、
压缩大小、Installed-Size 和 SHA-256。内核配置、Module.symvers、生成头文件及
`/lib/modules/<kernel-release>/build` 应来自同次构建。

在独立 arm64 rootfs/QEMU 用户态环境中安装实际 headers DEB，编译一个独立外部模块，
检查其 ELF 架构、vermagic 和版本信息；构建主机 WSL 的 uname 不作为目标内核版本。
若先用交叉编译验证，另记录 arm64 干净安装结果。运行时模块加载留给 H1。
本仓库已有 `tools/test-kernel-headers-btf.py` 作为受影响 headers 逻辑的补充回归入口。

外部模块构建依赖正确配置和构建输出；`modules_prepare` 对启用 MODVERSIONS 的内核
不生成所需 Module.symvers，应使用完整构建后的输入。
参考 [Linux 外部模块构建说明](https://docs.kernel.org/kbuild/modules.html)。

### 5.5 M4：镜像包集与持续更新入口

取得并固定 dshanpi-build、dspi-config 的 checkout 或经验证的精确包来源，核对三仓政策。
准备 dspi-config、本板 BSP/profile、keyring/repository 客户端、CLI 版本元包及本地精确依赖。
元包依赖本次 mainline618 包身份与版本；签名源、公钥及包集不能回选其他板型或旧 vendor。

当前镜像安装入口为 `DSHANPI_DSPI_CONFIG_DEB`、`DSHANPI_REPO_CLIENT_PACKAGES_DIR`、
`DSHANPI_RELEASE_META_DEB` 和 `DSHANPI_RELEASE_PACKAGES_DIR`。
本地候选允许先使用验证过的精确包集合组装；公开签名 APT 和自动 Release 在既有
dshanpi-build 流程中执行，对外发布前完成对应公开获取检查。
首版内部 PREHW 候选可先完成本地组装、安装与静态检查，公开发布状态单独记录。

### 5.6 M5–M6：镜像检查与归档

当前 `inspect-cm5-image.sh` 固定要求 base-v1 DTB、vendor 包名、AIC8800 和三路相机。
实施 mainline618/A7 专用检查路径或按明确路线参数选择检查规则，保留 vendor 原检查。
以只读 loop 与 `ro,noload` 挂载镜像，结束时释放 loop/mount。

核对 GPT/分区、引导固件布局、启动脚本、Image/initramfs/DTB 的实际路径、A7 compatible、
modules 目录、包版本及来源摘要；检查 rootfs 的 SSH/getty 配置、dspi-config/profile、
源/公钥和版本元包精确依赖。对应 headers 可独立取得，并给出精确安装命令。

保留未压缩 `.img`，压缩副本使用保留原文件的方式生成，检查压缩完整性、解压内容和
SHA-256。归档源码/配置/包集、UUID/日志、已知问题、首次上板步骤和恢复方案。
PREHW 候选的启动、存储、网络和温控实际结果均记为 NOT-RUN，等待 H1 回填。

## 6. 接入完成后的构建入口

以下分为 M2–M3 的内核检查和 M4 完成后的 M5 镜像组装。本轮不执行这些构建命令。
完整发行使用 dshanpi-build 的固定输入编排，下面保留底层 Armbian 入口用于调试与复现。
先完成 M2 接入，再执行内核构建：

```bash
(
set -e
cd /home/lk/10-DShanPi/ArmBianOS
: "${PREHW_REVISION:?请设置 M0 核对通过的候选 Debian revision}"

BUILD_ARGS=(
  BOARD=dshanpi-a1-cm5
  BRANCH=mainline618
  CM5_CARRIER=newbeepi-a7
  RELEASE=noble
  BUILD_DESKTOP=no
  BUILD_MINIMAL=no
  PREFER_DOCKER=no
  KERNEL_CONFIGURE=no
  REVISION="$PREHW_REVISION"
)

python3 tools/check-delivery-policy.py
bash .agents/skills/guard-dshanpi-a1-cm5/scripts/a1_cm5_gate.sh source "$PWD"
python3 tools/check-change-record.py
CONFIG_DEFS_ONLY=yes ./compile.sh config-dump "${BUILD_ARGS[@]}"
./compile.sh kernel "${BUILD_ARGS[@]}" ARTIFACT_IGNORE_CACHE=yes
)
```

M3 包与 headers 检查通过、M4 精确包集准备完成后，变量指向已核对的本地制品，
再执行 M5：

```bash
(
set -e
cd /home/lk/10-DShanPi/ArmBianOS
: "${PREHW_REVISION:?请设置与 M3 精确包集一致的候选 revision}"
: "${DSHANPI_DSPI_CONFIG_DEB:?请指定精确 dspi-config 包}"
: "${DSHANPI_REPO_CLIENT_PACKAGES_DIR:?请指定精确源客户端包目录}"
: "${DSHANPI_RELEASE_META_DEB:?请指定精确 CLI 版本元包}"
: "${DSHANPI_RELEASE_PACKAGES_DIR:?请指定元包的精确本地依赖集合}"

./compile.sh build \
  BOARD=dshanpi-a1-cm5 BRANCH=mainline618 CM5_CARRIER=newbeepi-a7 \
  RELEASE=noble BUILD_DESKTOP=no BUILD_MINIMAL=no PREFER_DOCKER=no \
  KERNEL_CONFIGURE=no REVISION="$PREHW_REVISION" \
  DSHANPI_DSPI_CONFIG_DEB="$DSHANPI_DSPI_CONFIG_DEB" \
  DSHANPI_REPO_CLIENT_PACKAGES_DIR="$DSHANPI_REPO_CLIENT_PACKAGES_DIR" \
  DSHANPI_RELEASE_META_DEB="$DSHANPI_RELEASE_META_DEB" \
  DSHANPI_RELEASE_PACKAGES_DIR="$DSHANPI_RELEASE_PACKAGES_DIR"
)
```

首次配置由实现阶段生成并审查，后续非交互构建读取已固定配置。
核对当前 checkout 的参数/Hook 行为，通用定制可参考
[Armbian user configurations](https://docs.armbian.com/build-framework/user-configurations/)。

## 7. PREHW-01 离线验收与交接包

| 编号 | 验收项 | 完成证据 |
| --- | --- | --- |
| SW-01 | 固定来源可获取，构建日志确实使用自有 fork 与选定 commit | URL/commit、Git/HTTP 查询、配置导出和构建源码摘要 |
| SW-02 | 板级 DTS/驱动和根文件系统驱动配套 | DTS/binding、配置、编译报告、目标 DTB 属性和告警清单 |
| SW-03 | kernel/modules/DTB/headers 同一精确版本 | DEB 清单、kernel release、Module.symvers、配置/包哈希、大小和安装记录 |
| SW-04 | 实际 headers 包可后装，外部模块编译通过 | arm64 安装日志、模块构建日志、ELF/vermagic 和精确安装命令 |
| SW-05 | 无 GUI 镜像包含完整启动文件与版本包集 | 镜像只读检查、包依赖、profile、源/公钥、SSH/getty 与启动路径检查 |
| SW-06 | 原 A1 受保护输入与 CM5 vendor 行为保留 | source gate、vendor 配置导出/差异检查；共享代码变更时增加四板适用检查 |
| SW-07 | 产物可追溯并可在硬件到货后接续 | `.img`/压缩副本/SHA-256、输入与包集清单、日志、上板手册、已知问题 |

交接目录至少包含：完整镜像及压缩副本、校验清单、全部精确 DEB、输入锁定记录、
最终配置、DTB/源码摘要、构建 UUID/日志索引、离线验证报告和首轮上板步骤。
编译输出保存在制品目录，维护仓库提交实现、小型证据与记录。

## 8. 失败处置与硬件到货后的顺序

| 情况 | 处理与重试条件 |
| --- | --- |
| 自有源码不可取回或 HTTP Makefile 失败 | 保留已有有效对象；恢复该精确来源后重试，清单继续记录实际使用的 URL/commit |
| PMIC/PWM/温控或串口存在驱动、binding、接线缺口 | 按必要子系统补齐可追溯输入；缩减诊断文件用于定位，候选冻结等待对应闭环 |
| 新路线仍继承 vendor 扩展/服务或错误的控制台/BOOTDIR | 修复 CM5 路线 Hook，重新导出配置，再构建受影响产物 |
| headers 安装后配置/ABI 改变或模块编译失败 | 修复所属打包/依赖问题，递增版本；重新验收该 kernel/headers 组合 |
| 元包依赖旧包、客户端/公钥缺失、profile 指向不存在的 DTBO | 补齐或修复所属包后再组装，保留失败包和原因供对比 |
| 镜像校验、分区或文件内容不一致 | 标记该产物 FAIL，修复输入后用新版本生成候选 |
| 硬件提前到货 | 使用已归档的候选进入 H1；未完成离线条件的产物保持诊断状态 |

H1 按“确认板卡/介质与串口 → 独立介质烧录 → 确认版本和 live DT → 冷热启动 → 存储、
有线网络和 USB → 风扇/温控与重启恢复 → EL2/PSCI 和 CPU hotplug”的顺序执行。
CPU 移交、EVL 时延、Jailhouse cell 与组合运行分别形成后续任务。
QEMU 用户态用于 arm64 包安装和用户空间检查，板级启动与电气能力通过实板验证。

源码与 DT 适配依据见[迁移文档](rk3576-linux618-xenomai4-jailhouse.md)，
schema 方法参考 [Linux DT binding 检查](https://docs.kernel.org/devicetree/bindings/writing-schema.html)。
正式交付要求见 `ArmBianOS/DELIVERY_POLICY.md`。

# ArmBianOS 工程结构、工作逻辑与定制入口

核对日期：2026-12-03。需求编号：`REQ-ARMBIAN-DOC-001`。

本文面向后续内核、设备树、驱动和系统组件定制，依据当前 checkout 的源码编写。
核对基线为 `5a8a000b98b6783a3fc6dabf9ce9d2845395c779`，分支为
`bsp/newbeepi-a7-vendor-6.1`，并包含尚未提交的 A7 板型选择和 DTS/DTSI。
本地适配状态随源码变化；本文中的构建命令为操作说明，本轮文档工作未执行构建或实板测试。

仓库维护副本位于 `ArmBianOS/docs/armbian-project-workflow.md`；工作区阅读副本位于
`docs/armbian-project-workflow.md`。两条路径以 `/home/lk/10-DShanPi` 为工作区根。
除特别注明外，下文源码路径均相对 `ArmBianOS/`。更新维护副本后，应同步阅读副本并核对 SHA256。

## 1. 工程负责什么

ArmBianOS 使用 Armbian 构建框架，将板级配置、引导程序、Linux 内核、设备树、固件、
Debian/Ubuntu 用户空间及板级软件组合成可启动镜像。内核和 U-Boot 可独立构建为 DEB；
完整镜像在 rootfs 中安装这些包，再完成分区和引导程序部署。

当前项目按三仓划分职责：

| 仓库或服务 | 职责 | 后续修改归属 |
| --- | --- | --- |
| ArmBianOS | 板型、内核/U-Boot、设备树/DTBO、BSP 和镜像构建引擎 | 板级源码、内核内置驱动、启动及硬件描述 |
| dshanpi-build | 固定源码和包版本、可选驱动配方、发行元包、签名 APT 和自动 Release 编排 | 可选驱动来源锁定、补丁、DEB 配方及正式发行 |
| dspi-config | 板卡识别、profile、Overlay 选择及 APT 配置交互 | 设备端用户配置工具 |
| apt.100ask.net | 按板型提供签名软件包及历史版本 | 通过发行流程发布和验证 |

本地开发镜像可先验证源码和接口。正式发行还需落实 `DELIVERY_POLICY.md` 中的精确包集、
签名源、匹配 headers、公开下载及实板验收要求。

## 2. 目录地图

```text
ArmBianOS/
├── compile.sh                    构建入口
├── config/
│   ├── boards/                   板型配置和板级 Hook
│   ├── sources/families/         芯片家族源码、分支及补丁选择
│   ├── kernel/                   内核基础配置
│   ├── cli/                      命令行系统的软件包清单
│   ├── desktop/                  桌面环境及应用组清单
│   ├── distributions/            用户空间发行版定义
│   ├── bootenv/                  初始启动环境
│   └── bootscripts/              启动脚本模板
├── patch/
│   ├── kernel/                   内核补丁、DTS/DTSI 和 Overlay 输入
│   └── u-boot/                   U-Boot 补丁
├── extensions/                   在指定构建阶段执行的扩展
├── packages/                     BSP 文件、服务、规则、固件等素材
├── lib/
│   ├── functions/                配置、构建、包处理、rootfs 和镜像实现
│   └── tools/                    补丁处理等辅助工具
├── userpatches/                  本地构建配置、补丁和镜像定制
├── cache/                        源码、下载包、编译和 rootfs 缓存
├── .tmp/                         按构建 UUID 隔离的临时目录
├── output/
│   ├── debs/                     内核、DTB、headers、U-Boot 等包
│   ├── images/                   镜像和校验文件
│   ├── logs/                     构建日志及摘要
│   └── config/                   交互导出的内核配置
└── docs/change-records/           需求、业务流程与验证记录
```

`config/`、`patch/`、`extensions/`、`packages/` 保存可维护的构建输入。
`cache/`、`.tmp/`、`output/` 保存缓存、工作现场和产物。当前 `.gitignore` 也忽略
`userpatches/`；其中的本地试验需要主动归档或迁回所属源码目录，才能随仓库交接。

## 3. 当前 CM5/A7 参数之间的关系

| 参数 | 当前配置 | 控制内容 |
| --- | --- | --- |
| `BOARD` | `dshanpi-a1-cm5` | 选择 `config/boards/dshanpi-a1-cm5.csc` |
| `BOARDFAMILY` | `rk35xx` | 复用 rk35xx 家族源码和构建逻辑 |
| `BRANCH` | `vendor` | 在家族配置中选择 vendor 内核路线 |
| `KERNELSOURCE` | dshanpi/linux-rockchip Git 仓库 | Linux 内核源码来源 |
| `KERNELBRANCH` | `branch:rk-6.1-rkr5.1` | 内核仓库中的 Git 引用 |
| `KERNEL_MAJOR_MINOR` | `6.1` | 内核主次版本 |
| `LINUXCONFIG` | `linux-rk35xx-vendor` | 内核配置文件名，不带 `.config` |
| `LINUXFAMILY` | `rk3576-dshanpi-a1-cm5` | CM5 独立内核包体系 |
| `KERNELPATCHDIR` | `rk35xx-vendor-6.1 rk3576-dshanpi-a1-cm5-vendor-6.1` | 共享层之后叠加 CM5 补丁层 |
| `RELEASE` | `noble` | Ubuntu 24.04 用户空间 |
| `CM5_CARRIER` | `base-v1` 或 `newbeepi-a7` | 选择底板对应的内核 DTB |
| `BUILD_DESKTOP` | `no` | 选择无 GUI 镜像 |
| `BUILD_MINIMAL` | `no` | 选择标准命令行软件包集合 |
| `REVISION` | 本轮 Debian 版本号 | 区分软件包和镜像版本 |

`BRANCH` 是构建框架中的路线名，`KERNELBRANCH` 才是内核源码的 Git 引用。
`RELEASE` 选择用户空间；它与内核版本分别配置。当前已编译基线为 vendor 6.1.115，
源码分支名会移动，复现构建时应记录实际内核提交。

U-Boot 来源由 `config/sources/families/rk35xx.conf` 指定为 radxa/u-boot，Git 分支为
`next-dev-v2024.10`。CM5 板文件还选择 DDR、BL31、BL32 文件及 GPT 分区表。
U-Boot 的源码分支名与实际编译出来的版本字符串应分别记录。

## 4. 配置如何生效

与当前板型有关的关键阶段如下；各阶段包含额外的架构配置和默认值处理：

1. `compile.sh` 进入 CLI，解析命令、命名配置文件和 `KEY=value` 参数。
2. 读取选定板文件，取得板型、家族、DTB、扩展和板级 Hook。
3. 加载家族和架构配置，形成内核/U-Boot 来源、分支和默认补丁集合。
4. 初始化扩展管理器，执行 `post_family_config` 和带分支名的 Hook。
5. CM5 的 vendor Hook 设置独立 `LINUXFAMILY`，并追加 CM5 内核补丁目录。
6. 后续配置阶段执行 `extension_prepare_config`，A7 选项修改 DTB 和镜像后缀。
7. 使用最终有效配置计算制品标识，并获取或构建所需产物。

Hook 函数通常采用 `阶段名__功能名`，例如：

```text
post_family_config_branch_vendor__dshanpi_a1_cm5_kernel_namespace
extension_prepare_config__dshanpi_a1_cm5_carrier
post_config_uboot_target__dshanpi_a1_cm5_dtb
```

家族文件中的直接赋值可能覆盖更早的配置。替换源码前，应核对最终配置导出和日志，
尤其是 `KERNELSOURCE`、`KERNELBRANCH`、`LINUXCONFIG`、`KERNELPATCHDIR`。
本版保留了较晚加载的 `userpatches/lib.config` 兼容入口；扩展初始化在它之前完成，
新 Hook 或扩展应在较早的命名配置、板文件或扩展文件中定义。

## 5. 完整构建流程与失败分支

```mermaid
flowchart TD
    A[读取命令和构建参数] --> B{板型和参数有效}
    B -->|否| X[保留日志并修正配置]
    B -->|是| C[加载家族 板级 Hook 和扩展]
    C --> D[计算源码 补丁 配置和框架输入标识]
    D --> E{存在匹配制品缓存}
    E -->|是| F[取得匹配软件包]
    E -->|否| G[获取源码 应用补丁 配置 编译并打包]
    G --> H{组件构建成功}
    H -->|否| X
    H -->|是| F
    F --> I[取得缓存 rootfs 或用 debootstrap 创建]
    I --> J[在 chroot 中安装用户空间和板级软件包]
    J --> K[执行定制脚本和后续扩展]
    K --> L{安装和定制成功}
    L -->|否| X
    L -->|是| M[准备分区 部署引导程序 生成镜像]
    M --> N{产物检查通过}
    N -->|否| X
    N -->|是| O[记录版本 哈希和日志]
    O --> P[烧录后验证启动 外设 升级和回滚]
    P --> Q{实板验证通过}
    Q -->|否| R[保存串口记录 使用已验证启动介质恢复]
    R --> X
    Q -->|是| S[按发行计划完成后续交付门禁]
    X --> T[按对应阶段修复后重试]
```

主机准备阶段可能需要 sudo、下载工具链和安装宿主依赖。源码、DEB、rootfs 和下载包
使用不同缓存。`ARTIFACT_IGNORE_CACHE=yes` 用于跳过制品缓存；它不会自动修复源码错误
或清除全部下载和编译缓存。完整 `build` 使用该选项时，也可能重建 rootfs。

本版 rootfs 创建使用 `debootstrap`，随后在目标架构 chroot 中通过 APT 安装组件。
`SDCARD` 变量指向构建 rootfs 目录，例如 `.tmp/rootfs-<UUID>`；
`MOUNT` 指向镜像分区挂载目录，两者都不是用户准备烧录的物理设备。

## 6. 内核、设备树和 U-Boot 的工作逻辑

### 6.1 内核产物

内核流程包括解析精确提交、准备工作树、应用补丁、生成配置、编译和 Debian 打包。
本项目现有产物包括 `linux-image-*`、`linux-dtb-*`、`linux-headers-*`，
另有独立用途的 `linux-libc-dev-*`。外部模块开发使用匹配的 `linux-headers-*`。

常规内核配置选择顺序为：

1. `userpatches/linux-rk35xx-vendor.config`；
2. `userpatches/config/kernel/linux-rk35xx-vendor.config`；
3. `config/kernel/linux-rk35xx-vendor.config`。

若设置 `KERNEL_KEEP_CONFIG=yes` 且存在上次导出的同名配置，框架会先复用该文件。
选择之后，框架和扩展仍会处理配置项。交互配置导出到 `output/config/`，
并可能写回最初选中的配置文件。使用菜单配置后应检查 `git diff`，确认修改范围。

### 6.2 CM5 与 A7 设备树

原版 CM5 入口按顺序组合 SoC、CM5 common、三摄、MIPI 屏及 `base-v1` 覆盖层。
A7 新入口组合 SoC、CM5 common 和 A7 底板覆盖层，省略原版屏幕和三摄分层。
后加载的 DTSI 可覆盖前面的节点属性。

```text
patch/kernel/rk3576-dshanpi-a1-cm5-vendor-6.1/dt/
├── rk3576-100ask-dshanpi-a1-cm5.dts
├── rk3576-100ask-a1-cm5-common.dtsi
├── rk3576-100ask-a1-cm5-base-v1.dtsi
├── rk3576-100ask-dshanpi-a1-cm5-newbeepi-a7.dts
└── rk3576-100ask-a1-cm5-newbeepi-a7.dtsi
```

`CM5_CARRIER=newbeepi-a7` 选择
`rockchip/rk3576-100ask-dshanpi-a1-cm5-newbeepi-a7.dtb`，镜像名追加 `_newbeepi-a7`。
缺省或 `base-v1` 选择原 CM5 DTB；其他值终止配置。

检查时同时核对：DTS 输入、编译 DTB、DTB DEB 中的文件、镜像内实际文件和启动配置。
Overlay 的 DTBO 是设备树运行配置输入；`userpatches/overlay/` 是镜像定制的文件传输目录，
两者使用不同机制。

### 6.3 U-Boot 与内核 DTB

CM5 使用独立 U-Boot 补丁层。板级 Hook 在临时 U-Boot `.config` 中选择 CM5 控制 DTB，
并使早期读取的 Linux DTB 路径跟随 `BOOT_FDT_FILE`。A7 当前沿用 CM5 U-Boot 控制 DTB。
引导程序自身使用的控制 DTB，与它最终加载并交给 Linux 的 DTB，应分别核对。

## 7. 用户空间、系统组件和扩展

| 定制内容 | 首选入口 | 范围与验证 |
| --- | --- | --- |
| CLI 基础或标准软件包 | `config/cli/common/` 及发行版对应目录 | 核对安装清单和依赖，区分 minimal 与标准 CLI |
| 桌面环境和应用组 | `config/desktop/` | 由桌面参数选择，本轮目标为无 GUI |
| 板级预装依赖 | 板文件的包配置及 BSP | 只影响声明的板型，检查包内文件归属 |
| 服务、udev 和板级 profile | BSP 包输入和相应 Hook | 检查权限、服务启用、升级及卸载行为 |
| 构建期处理 | `extensions/` 或本地 `userpatches/extensions/` | 根据 Hook 的执行环境和阶段安排操作 |
| 本地镜像试验 | `userpatches/customize-image.sh` | 在目标 rootfs chroot 中执行 |
| 长期应用或可选驱动交付 | 带版本的 DEB 和发行编排 | 在所属仓库维护配方、来源、依赖和升级路径 |

当前 CM5 默认启用 `rockchip-multimedia`、`dshanpi-cm5-camera`、`dshanpi-aic8800`。
`BUILD_DESKTOP=no` 关闭桌面选择；这些板级扩展由独立配置控制，应逐项评估是否保留。

`customize-image.sh` 中的 `/etc`、`/usr` 等路径属于目标系统。宿主机的
`userpatches/overlay/` 以只读 bind mount 暴露为 chroot 中的 `/tmp/overlay`，
由脚本明确安装所需文件；框架随后卸载该目录。宿主机处理可使用
`customize-image-host.sh` 或对应宿主侧 Hook。

`customize-image.sh` 所在阶段通常只有发行版默认源可用。需要项目源的组件应按源码顺序
安排在源配置及更新后的 Hook。当前 CM5 设置 `SKIP_ARMBIAN_REPO=yes`，
且 `post_armbian_repo_customize_image` 在跳过官方 Armbian 源时不执行；
`post_repo_customize_image` 则在后续阶段执行。

## 8. 替换自己的内核和组件

### 8.1 沿用当前内核来源

1. 固定当前源码、配置、包版本和可回退镜像。
2. 内核功能调整放在隔离的内核配置；驱动修改回收到内核仓库或补丁目录。
3. 板级连线调整放在所属底板 DTSI，并核对电源、复用、IRQ 和复位依赖。
4. 先构建相关组件，核对 DEB、DTB 和 headers，再组装镜像。
5. 用串口及对应外设测试核对结果，记录所测版本和哈希。

### 8.2 改用自己的同系列内核仓库

先确定 `KERNELSOURCE`、`KERNELBRANCH`、`KERNEL_MAJOR_MINOR`、`LINUXCONFIG`
和 `KERNELPATCHDIR`，并保留 CM5 独立包命名空间。Git 引用支持 `branch:`、
`tag:`、`commit:`；正式复现使用完整提交哈希。

在板级或扩展的适用 Hook 中覆盖配置，并用配置导出核对最终值。逐项审查共享及
CM5 补丁是否已包含在自有仓库，移植时处理重复修复和上下文差异。
读取源码中 `cache/sources/` 下的内核树适合调试；补丁阶段会重置并清理工作树，
长期修改需保存到自己的 Git 仓库或受版本管理的补丁。

### 8.3 跨内核系列迁移

迁移方案应关联目标源码、工具链要求、配置迁移、DTS binding、驱动接口和外部模块。
分别验证启动、存储、网络、USB/PCIe，以及使用中的 GPU/多媒体、相机和无线组件。
原内核的 MPP/RGA、RKAIQ、固件及 DKMS 适配需要按目标版本重新核对。
目标内核尚未选定，本说明保留迁移检查范围，不指定新的内核路线。

### 8.4 替换用户空间组件

为自己的程序或库制作 DEB，声明版本、架构、依赖和必要的冲突关系。
在对应阶段安装后，核对动态库依赖、服务启动、权限及系统包管理状态。
涉及固件或内核接口时同时记录配套关系。正式更新通过签名 APT 和发行元包交付，
保留旧包与一致包集，便于升级和回滚。

## 9. 当前无 GUI 开发命令

以下命令在 Bash 中执行，使用当前 A7 适配分支。主机依赖准备和下载故障恢复步骤见
工作区 `docs/build-tools/README.md`。首次 A7 开发计划采用
`25.11.0-trunk+a7.1`；如该版本已有需保留的不同内容包，先提高版本号。
每次包内容变化都要使用新的版本，并在后续组件和镜像组装中保持一致。

```bash
cd /home/lk/10-DShanPi/ArmBianOS

BUILD_REVISION='25.11.0-trunk+a7.1'
BUILD_ARGS=(
  BOARD=dshanpi-a1-cm5
  BRANCH=vendor
  RELEASE=noble
  CM5_CARRIER=newbeepi-a7
  BUILD_DESKTOP=no
  BUILD_MINIMAL=no
  PREFER_DOCKER=no
  REVISION="$BUILD_REVISION"
)
```

先执行源码和记录检查；各项成功后再执行所需构建命令：

```bash
python3 tools/check-delivery-policy.py
bash .agents/skills/guard-dshanpi-a1-cm5/scripts/a1_cm5_gate.sh source "$PWD"
python3 tools/check-change-record.py
git diff --check
```

按需要选用下面的目标，普通完整镜像构建会取得所需组件，无需每次手工依次执行所有目标：

```bash
# 导出配置，核对最终源码、补丁和 DTB 选择
CONFIG_DEFS_ONLY=yes ./compile.sh config-dump "${BUILD_ARGS[@]}" KERNEL_CONFIGURE=no

# 交互调整内核配置，完成后审查配置文件变化
./compile.sh kernel-config "${BUILD_ARGS[@]}"

# 需要从源码重编内核、DTB 和配套 headers 时使用
./compile.sh kernel "${BUILD_ARGS[@]}" KERNEL_CONFIGURE=no ARTIFACT_IGNORE_CACHE=yes

# 需要从源码重编 U-Boot 时使用
./compile.sh uboot "${BUILD_ARGS[@]}" ARTIFACT_IGNORE_CACHE=yes

# 组装标准命令行镜像，无桌面 GUI
./compile.sh build "${BUILD_ARGS[@]}" KERNEL_CONFIGURE=no
```

`kernel-config` 使用终端菜单。BTF 资源检查失败时，按原构建指南处理主机内存；
选择 `KERNEL_BTF=no` 会改变内核配置和匹配产物，随后内核及镜像构建应使用一致选项。

## 10. 产物检查、失败恢复和交付

| 阶段或故障 | 处理与重试条件 | 应保留的证据 |
| --- | --- | --- |
| 参数或板型校验失败 | 修正输入和配置加载位置后重跑配置导出 | 参数、最终有效配置、错误位置 |
| 下载或网络失败 | 校验已有文件及缓存完整性后重试获取 | 下载来源、摘要、日志 |
| 补丁失败 | 核对精确内核提交和补丁适用范围，修复后重试 | 失败补丁、源码提交和应用日志 |
| 内核配置或编译失败 | 修正依赖、配置或源码后重编相关组件 | 工具链、配置、首个编译错误 |
| rootfs 或定制脚本失败 | 修正包依赖、源或脚本后重跑构建；避免人工更改共享缓存包 | APT、chroot、脚本退出日志 |
| 镜像生成失败 | 核对磁盘、挂载和最后失败阶段，完成清理后再重试 | 构建 UUID、日志和产物状态 |
| 启动或外设失败 | 保存串口和运行日志，用已验证介质恢复，再修复对应层 | 镜像、DTB、包哈希和实板步骤 |

每个新内核组合需检查内核、DTB 和 headers 的精确配套关系；headers 要核对
kernel release、生成头文件、`Module.symvers`、build 链接和外部模块 vermagic。
软件包声明、压缩包大小和实际安装大小分别记录。正式发行保留历史 headers 和安装路径。

镜像检查包括 SHA256、分区、启动配置实际指向、已安装包集和关键文件。
现有 `inspect-cm5-image.sh` 含原 CM5 三摄等硬件假设；A7 省略对应分层，
应按 A7 的验收清单检查或适配检查器后使用。

`output/logs/` 和构建 UUID 用于定位本轮证据。实板阶段单独记录启动、对应接口、
升级后重启和回滚结果。CLI 镜像与桌面镜像的包集分别检查；正式发行另按版本计划
验证签名 APT、匹配 headers 的公开安装，以及自动 Release 资产和下载哈希。

## 11. 影响范围和源码保护

CM5/A7 修改限定在其板级入口、独立补丁层及 profile。原 A1 受保护基线为
`9a3ce1500ea7d149dabd64247afea21cde920ed9`，四个受保护路径由 source gate 检查。

修改共享 rk35xx 配置、内核配置或构建框架时，应评估 `dshanpi-a1`、`dshanpi-a1-cm5`、
`dshanpi-r1`、`avaota-a1` 四板的实际引用和影响。实现变更按 G14 登记需求、业务流程、
失败分支、测试和未完成项。暂存明确审查的文件后，运行仓库卫生检查。

## 12. 源码阅读顺序

| 顺序 | 路径 | 阅读重点 |
| --- | --- | --- |
| 1 | `compile.sh`、`lib/functions/cli/entrypoint.sh`、`lib/functions/cli/commands.sh` | 命令入口、参数和工作目录 |
| 2 | `config/boards/dshanpi-a1-cm5.csc` | 当前板型、底板选择、扩展和独立命名 |
| 3 | `config/sources/families/rk35xx.conf`、`lib/functions/configuration/main-config.sh` | 源码选择、配置加载和 Hook 时序 |
| 4 | `lib/functions/artifacts/artifact-kernel.sh` | 内核输入和制品标识 |
| 5 | `lib/functions/compilation/kernel-patching.sh`、`lib/functions/compilation/kernel-config.sh`、`lib/functions/compilation/kernel-debs.sh` | 补丁、配置与打包 |
| 6 | `lib/functions/main/build-packages.sh`、`lib/functions/main/rootfs-image.sh` | 组件获取与完整镜像主流程 |
| 7 | `lib/functions/rootfs/rootfs-create.sh`、`lib/functions/rootfs/customize.sh` | 基础 rootfs 与定制 |
| 8 | `lib/functions/image/rootfs-to-image.sh` | 镜像组装实现 |
| 9 | `extensions/dshanpi-cm5-camera.sh`、`extensions/dshanpi-aic8800.sh` | 板级扩展实例 |
| 10 | `DELIVERY_POLICY.md`、`docs/development-handoff.md` | 发行边界、验证和交接 |

本说明记录当前工程机制。构建实测、镜像哈希和实板进度继续在对应任务及
`docs/change-records/` 中维护，工程机制变化时同步更新本文。

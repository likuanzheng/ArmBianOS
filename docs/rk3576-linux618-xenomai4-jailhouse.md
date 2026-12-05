# RK3576 Linux 6.18、Xenomai 4 与 Jailhouse 选型和迁移步骤

查询日期：2026-12-03。需求编号：`REQ-CM5-RT618-001`。
本轮可行性评估编号：`REQ-CM5-RT618-002`。
目标为 DShanPi-CM5（RK3576）与 NewBeePi A7 底板，用户空间沿用 Ubuntu Noble CLI。
用户已确认：先分别适配并验证 Xenomai 4 和 Jailhouse，再评估同时运行。
用户另确认目前只有 DTS，后续按官方 Linux 6.18/EVL 源码评估移植。
NPU 驱动和 AI 算法执行均排除在目标与验收范围之外。

本文交付公开源码核实结果及迁移方案。当前 vendor 6.1/A7 实现继续保留；
本轮未切换内核、启动完整构建或执行实板操作。仓库维护副本位于
`ArmBianOS/docs/rk3576-linux618-xenomai4-jailhouse.md`，工作区阅读副本位于
`docs/rk3576-linux618-xenomai4-jailhouse.md`，两条路径均以工作区根为基准。

## 1. 已确认的源码来源

| 来源 | 本次核实结果 | 对本项目的用途 |
| --- | --- | --- |
| Rockchip 官方 `rockchip-linux/kernel` | 公开 refs 含 `develop-6.1`、`develop-6.6`、`develop-6.12`，未发现 6.18 分支；6.12 分支的 Makefile 为 6.12.69 | 厂商硬件支持的参考来源；公开 6.18 BSP 仍未找到 |
| Linux stable | `v6.18.65` 可解析为精确提交 | 6.18 普通 Linux 和 Jailhouse 主机的候选基线 |
| Xenomai 4 `linux-evl` | 存在 `v6.18.y-evl-rebase`，本次核对的 Makefile 为 6.18.65 | 自带 Dovetail 和 EVL 的 6.18 候选来源 |
| Xenomai 4 `libevl` | 本次 master 的最低 ABI 为 47；上述 EVL 内核 ABI 范围为 44–47 | 用户态库与内核的 ABI 范围静态匹配 |
| Siemens Jailhouse | 检查 master/next 引用；next 的 configs 下未发现 RK3576 配置 | 作为 Hypervisor 和板级配置结构的参考，需要移植与验证 |
| NXP `imx-jailhouse` | 公开分支含 `lf-6.18.20_2.0.0`、`lf-6.18.37_2.1.0` | 可研究 Linux 6.18 相关集成；其 i.MX 平台配置需要与 RK3576 分开处理 |

Rockchip 的公开范围通过 [官方 Git 仓库](https://github.com/rockchip-linux/kernel/branches/all)
的 `git ls-remote --heads` 核对，属于查询时点快照。厂商未公开的内部 SDK 不在本次证据范围。
6.12.69 依据为 [固定提交的 Makefile](https://github.com/rockchip-linux/kernel/blob/470f9dccbdc42e7b8a824d0a5c5640a10e9457d2/Makefile)。

Xenomai 4 的官方构建说明提供
[linux-evl 与 libevl 来源](https://evlproject.org/core/build-steps/)。
Linux stable 来源为 [内核维护仓库](https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git/)。
Jailhouse 来源为 [Siemens 仓库](https://github.com/siemens/jailhouse)及
[NXP 6.18 分支](https://github.com/nxp-imx/imx-jailhouse/tree/lf-6.18.20_2.0.0)。

## 2. 本次查询的精确版本

| 组件/引用 | 查询得到的提交 | 含义 |
| --- | --- | --- |
| Rockchip `develop-6.1` | `77168c8d5ab82399f65a80e9f807b50ba37cf483` | 厂商公开分支快照 |
| Rockchip `develop-6.6` | `1ba51b059f25533c5529b7f68186190b47d6a7b3` | 厂商公开分支快照 |
| Rockchip `develop-6.12` | `470f9dccbdc42e7b8a824d0a5c5640a10e9457d2` | 本次读取到 6.12.69 |
| stable `v6.18.65` | `4700e3adf3b24b39dd4929e9c6d62811ba3ccea8` | 解引用后的 tag commit |
| EVL `v6.18.y-evl-rebase` | `666329d71c1157faacd86ca5b41f7937c10136f8` | 本次读取到 6.18.65 |
| libevl `master` | `0479e9831c92316a60282b36f7f20f016c53fb0b` | 本次读取到 `EVL_ABI_PREREQ=47` |
| Jailhouse `master` | `e57d1eff6d55aeed5f977fe4e2acfb6ccbdd7560` | 上游引用快照 |
| Jailhouse `next` | `d6e64f901e6d1e70c42201b860ca035cf44992ff` | 本次检查的源码提交 |
| NXP Jailhouse `lf-6.18.37_2.1.0` | `8ce492bb2c69e486b8afb655f87d8b4708c79d89` | 兼容性研究参考 |

这些提交用于复现本次调研，后续实现还要固定实际板级移植提交、配置、工具链和包版本。
EVL 的 rebase 分支允许重写历史，按
[官方维护规则](https://evlproject.org/devprocess/)应保存精确提交及可取回的来源。
ABI 范围匹配只完成接口版本静态检查，库编译、应用启动及压力测试分别验收。

小型证据清单保存在维护仓库的
`docs/evidence/rk3576-linux618-source-audit-2026-12-03.json`，
包含 refs、检查命令、源码文件摘要及未验证项。
下载的检查输入保存在忽略目录 `output/research-linux618-20261203/`。

## 3. 推荐采用的分步路线

保持一份 6.18 板级适配层，分别生成普通 Linux/Jailhouse 主机配置和 EVL 配置。
第一阶段验证串口、启动介质、SMP、时钟、中断、供电和必要网络，随后增加对应功能。
Noble rootfs 可以继续使用；内核升级与用户空间发行版选择分别管理。

```mermaid
flowchart TD
    A[保留 6.1 基线和回退介质] --> B[固定 6.18 源码并迁移 CM5 A7 硬件描述]
    B --> C{普通 6.18 基础启动与接口通过}
    C -->|否| F[保存日志 修正板级层后重试]
    F --> B
    C -->|是| D[EVL 6.18 内核 加匹配 libevl]
    C -->|是| E[普通 6.18 加 Jailhouse 及板级配置]
    D --> G{EVL 测试和目标实时 I O 通过}
    E --> H{EL2 cell 和隔离测试通过}
    G -->|否| I[检查 pipeline 配置 驱动与负载后重试]
    I --> D
    H -->|否| J[检查主机内核 固件与资源分配后重试]
    J --> E
    G -->|是| K[保存 EVL 独立验证证据]
    H -->|是| L[保存 Jailhouse 独立验证证据]
    K --> M{两套独立测试均通过}
    L --> M
    M -->|是| N[选择 root 或 non-root 运行 EVL 的组合方案]
    N --> O[重新分配资源并测量组合后的时延]
```

此流程表达阶段依赖，两条功能路线可以依次实施。两套单独验证通过后，再决定最终
CPU、内存、设备和中断分配。本轮尚未决定 EVL 在 root cell 或独立 Linux cell 中运行。

## 4. RK3576 的基础条件与已有资料缺口

### 4.1 中断和定时器

上游 [v6.18 RK3576 DTSI](https://github.com/torvalds/linux/blob/v6.18/arch/arm64/boot/dts/rockchip/rk3576.dtsi)
已有芯片级硬件描述。所查 EVL 6.18.65 的 RK3576 DTSI 使用 `arm,gic-400`（GICv2）、
ARM 架构定时器和 PSCI。Cortex-A53/A72 的 CPU 定义也在该文件中。

对所选 EVL 提交的静态检查显示：`arch/arm64/Kconfig` 提供 EVL/Dovetail 支持；
`drivers/irqchip/irq-gic.c` 带 `IRQCHIP_PIPELINE_SAFE`，
`drivers/clocksource/arm_arch_timer.c` 带 `CLOCK_EVT_FEAT_PIPELINE`。
这是采用 EVL 6.18 评估移植的源码依据，具体板卡需继续完成中断、定时器与调度测试。

[EVL 端口状态表](https://evlproject.org/ports/)提供 ARM64 平台测试记录，本次未见 RK3576。
该表声明非穷举；RK3576 在本项目中按待验证平台管理。

### 4.2 本地 6.18 DTS 的配套输入

现有 `docs/sch/6.18内核rk3576-newbeepi-a7.dts` 位于工作区资料目录，引用了
`rk3576-newbeepi-npu.dtsi`，当前未找到该配套文件。对应内核仓库、提交、补丁集和
原作者实板结果也尚未确认。

按用户确认的路线，以官方目标版本 SoC DTSI 重建最小 CM5/A7 板级描述，
现有 DTS 用于核对底板连线。后续若取得原来源，再作为补充证据进行对照。
移植时在审查后处理 NPU include、功能节点和相关引用，保留核心板所需 PMIC 电源定义。
6.1 的 common DTSI 含 vendor 节点和属性，迁移到 6.18 时逐项核对 binding、
电源、GPIO、时钟、IRQ、复位及驱动，按现有硬件证据保留实际连线。

## 5. 在当前 Armbian 工程中如何替换

当前 checkout 基线为 `5a8a000b98b6783a3fc6dabf9ce9d2845395c779`。
CM5 的 `KERNEL_TARGET` 仅声明 vendor；共享 current/edge 配置分别指向 6.12/6.16。
本项目的 6.18 接入需要新增构建定义，随后才能执行 6.18 目标。

以下是建议的目录与参数设计，均为后续待实现项：

| 位置 | 所需调整 | 保持的边界 |
| --- | --- | --- |
| `config/boards/dshanpi-a1-cm5.csc` | 保留 vendor，增加 `mainline618`、`evl618` 试验路线及对应 Hook | 原 A1 文件和原 6.1 路线保持原样 |
| CM5 的分支配置 Hook | 设置来源、精确提交、`KERNEL_MAJOR_MINOR=6.18`、配置和补丁目录 | 家族配置加载后核对最终有效值 |
| `config/kernel/linux-rk3576-dshanpi-a1-cm5-mainline618.config` | 普通 6.18 基础配置，供 Jailhouse 主机路线使用 | 内核配置独立于共享 6.1 文件 |
| `config/kernel/linux-rk3576-dshanpi-a1-cm5-evl618.config` | 基础配置加 EVL/Dovetail 及测试选项 | 与普通配置分别记录 |
| `patch/kernel/rk3576-dshanpi-a1-cm5-mainline-6.18/` | 维护目标版本的 DTS、BSP 补丁、DT 导入和 Makefile 规则 | 两条 6.18 路线复用已审查的硬件层 |
| 路线扩展配置 | 先仅启用基础启动必需组件，再逐项移植多媒体、相机、无线等 | `BUILD_DESKTOP=no` 与板级扩展分别控制 |
| 构建及打包流程 | 核对 6.18 工具链、内核包、DTB、headers 和启动文件 | 保留 CM5 `rk3576-dshanpi-a1-cm5` 包命名空间 |

关键参数对应关系：

| 参数 | 普通 6.18 路线 | EVL 6.18 路线 |
| --- | --- | --- |
| `BRANCH`（拟新增） | `mainline618` | `evl618` |
| `KERNELSOURCE` | Linux stable 或本项目板级维护仓库 | linux-evl 或其板级维护仓库 |
| `KERNELBRANCH` | 固定普通 6.18 提交 | 固定 EVL 6.18 提交 |
| `LINUXCONFIG` | `linux-rk3576-dshanpi-a1-cm5-mainline618` | `linux-rk3576-dshanpi-a1-cm5-evl618` |
| `LINUXFAMILY` | `rk3576-dshanpi-a1-cm5` | `rk3576-dshanpi-a1-cm5` |
| `KERNELPATCHDIR` | 审查后的 6.18 板级层 | 同一板级层，加实际需要的 EVL 平台修复 |

6.18 路线使用独立补丁目录，逐项移植仍需要的修复。原 `rk35xx-vendor-6.1` 和
CM5 vendor 6.1 补丁集合继续服务旧路线。EVL 来源已经包含 Dovetail/EVL，板级层只维护
确需额外添加的适配。新的 DT 目录还要配置导入及 DT Makefile 规则；现有 6.1 的这些
规则来自共享补丁层，换掉该层时需在 6.18 层落实对应机制。

U-Boot/DDR/BL31 可先以现有组合为评估基线，核对 6.18 启动协议和 DTB 路径。
Jailhouse 阶段另行验证非安全 EL2 入口与 PSCI，按实测结果决定 CM5 专属固件调整。
共享 A1 U-Boot defconfig 属于受保护文件，CM5 的调整通过独立 Hook 或补丁实施。

## 6. 可先执行的来源核对命令

以下命令只查询公开远端，不切换当前工作区：

```bash
git ls-remote --heads https://github.com/rockchip-linux/kernel.git

git ls-remote --heads https://gitlab.com/xenomai/xenomai4/linux-evl.git \
  refs/heads/v6.18.y-evl-rebase

git ls-remote --heads https://gitlab.com/xenomai/xenomai4/libevl.git \
  refs/heads/master

git ls-remote --tags https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git \
  'refs/tags/v6.18.65*'

git ls-remote --heads https://github.com/siemens/jailhouse.git \
  refs/heads/master refs/heads/next
```

后续取得源码时固定本项目采用的精确提交，并归档对应来源。
如果提交因远端历史重写已无法获取，先恢复已保存的源码归档或 tag，再更新来源记录。
板级适配回收到可维护的仓库/补丁目录，构建缓存中的源码用于临时调试。

## 7. 完成接入后的构建和更换顺序

下面的参数名来自当前框架，`mainline618` 和 `evl618` 是第 5 节拟新增路线。
先实现这些路线及对应 DTS、内核配置和包流程，再运行本节命令。
新配置的首次编译和完整镜像组装在本轮均未执行。

```bash
cd /home/lk/10-DShanPi/ArmBianOS

KERNEL_ROUTE=mainline618
BUILD_REVISION=25.11.0-trunk+rt618.1
BUILD_ARGS=(
  BOARD=dshanpi-a1-cm5
  BRANCH="$KERNEL_ROUTE"
  RELEASE=noble
  CM5_CARRIER=newbeepi-a7
  BUILD_DESKTOP=no
  BUILD_MINIMAL=no
  PREFER_DOCKER=no
  REVISION="$BUILD_REVISION"
)

python3 tools/check-delivery-policy.py
bash .agents/skills/guard-dshanpi-a1-cm5/scripts/a1_cm5_gate.sh source "$PWD"
python3 tools/check-change-record.py

# 配置导出通过后，核对来源、精确提交、补丁层、配置和 DTB 路径
CONFIG_DEFS_ONLY=yes ./compile.sh config-dump "${BUILD_ARGS[@]}" KERNEL_CONFIGURE=no

# 首次配置和源码构建；导出后审查配置文件变化
./compile.sh kernel-config "${BUILD_ARGS[@]}"
./compile.sh kernel "${BUILD_ARGS[@]}" KERNEL_CONFIGURE=no ARTIFACT_IGNORE_CACHE=yes

# 内核、DTB 和 headers 检查通过后，组装无 GUI 镜像
./compile.sh build "${BUILD_ARGS[@]}" KERNEL_CONFIGURE=no
```

生成后核对 DEB 的包名、版本、架构、kernel release 和 SHA256，确认 DTB 包包含 A7 DTB，
镜像的实际启动配置指向该文件。首次上板使用独立测试介质，保留 6.1 回退介质和串口日志。
初始 6.18 启动及接口验证通过后，再将 `KERNEL_ROUTE` 改为 `evl618` 并采用新的包版本，
执行该路线对应配置及构建。两套路线的配置、产物和日志分别保存。

已有系统的后续替换通过验证过的 DEB/APT 包集实施。内核、modules、DTB、headers 和
需要更新的 BSP 按精确版本配套，保留旧包及回滚入口。首次移植采用完整测试镜像，
先验收启动与文件布局，再验证在线安装、升级及回滚。

## 8. Xenomai 4 单独适配

Xenomai 4 的实现由 Dovetail、EVL 内核核心和 libevl 组成。
官方提供的 linux-evl 树已经集成前两项。对应配置关系在源码中为
`CONFIG_EVL` 选择 `DOVETAIL`，后者选择 `IRQ_PIPELINE`。
初测启用 `CONFIG_EVL`、`CONFIG_EVL_LATMUS`、`CONFIG_EVL_HECTIC`，并核对最终生成配置。

本次检查到的配套关系为：

```text
EVL 内核：include/uapi/evl/control-abi.h
  EVL_ABI_BASE  = 44
  EVL_ABI_LEVEL = 47

libevl：include/evl/version.h
  EVL_ABI_PREREQ = 47

静态范围关系：44 <= 47 <= 47
```

libevl 使用同一 EVL 内核的 UAPI 构建。通过 Meson 的 `-Duapi` 传入该来源，
在 x86 构建主机上交叉编译时使用与实际 AArch64 工具链匹配的 cross file。
先安装到打包暂存目录，再形成 arm64 的库、工具和测试包；包配方与发行锁定归
dshanpi-build。内核源码支持及内置改动归 ArmBianOS。

验收顺序建议为配置检查、EVL 基础自测、hectic 上下文压力测试、latmus 延迟测试，
最后运行目标应用及所需实时 I/O。测试记录包含 CPU 亲和性、负载、时长、温度、
频率/idle 策略、最大时延及错误；具体周期和允许抖动按应用要求确定。

实时 I/O 需逐项审查。[官方驱动说明](https://evlproject.org/core/drivers/)列出了 OOB 能力及
相关限制，普通 Linux 驱动按 in-band 路径工作。RK3576 的 GPIO、SPI、GMAC、UART 等
目标设备需要分别核对源码、锁和中断处理路径，再测端到端时延。
定时器和调度自测通过后，继续验证实际业务链路。

## 9. Jailhouse 单独适配

Jailhouse 在 Linux 启动后激活，将 CPU、内存和设备分给静态 cell。
软件包括管理驱动 `jailhouse.ko`、Hypervisor 固件、管理工具、system/cell 配置及可选
inmate 程序。基础要求和构建入口见
[官方 README](https://github.com/siemens/jailhouse/blob/master/README.md)。

本次检查的 Siemens next 源码在 configs 中未发现 RK3576，Linux 6.18 的编译和运行
也未执行。先完成下面两类工作：

| 工作 | 具体核对内容 | 通过条件 |
| --- | --- | --- |
| 主机内核接口 | Kbuild、内存映射接口、符号导出、arm64 hyp stub 和目标内核配置 | 在精确 6.18 构建目录完成编译/modpost，并检查模块 vermagic |
| 板级系统配置 | 启动 EL、PSCI、实际 RAM、CPU MPIDR、GICv2、定时器、调试 UART、设备 MMIO/IRQ | 在实板激活、运行 inmate，并能恢复 root Linux 的资源 |

所查驱动直接引用 `ioremap_page_range` 和 `__hyp_stub_vectors`。
需要按目标 6.18 源码与 `Module.symvers` 核对导出及 ABI；必要的主机内核补丁归
ArmBianOS。NXP 的 6.18 分支可作为代码研究来源，采用其中修改时逐项检查依赖，
保留来源和测试范围。

编译验证入口示意如下，变量需指向锁定的源码和已完成构建的匹配内核目录：

```bash
: "${JAILHOUSE_SOURCE:?请指定锁定的 Jailhouse 源码目录}"
: "${KERNEL_BUILD:?请指定匹配的 Linux 6.18 构建目录}"

make -C "$JAILHOUSE_SOURCE" \
  ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- KDIR="$KERNEL_BUILD"

modinfo -F vermagic "$JAILHOUSE_SOURCE/driver/jailhouse.ko"
```

ARM64 的固件和引导链必须为 Jailhouse 提供可用 EL2，CPU 移交和回收依赖 PSCI 等条件。
测试方案采用独立主机配置，初测可关闭 KVM 并核对 VHE/EL2 入口兼容性。
`KVM` 配置选项、虚拟化硬件能力和启动异常级别分别检查。启动协议参考
[Linux AArch64 文档](https://docs.kernel.org/arch/arm64/booting.html)。

RAM 预留根据实板内存布局设计，避开 BL31/OP-TEE、CMA、rootfs/initrd 和设备缓冲区。
本轮不分配固定地址或容量。中断配置使用实际 GICv2 数据；CPU 编号与 MPIDR 以实测为准。
设备交给 inmate 时，核对 root Linux 的设备解绑/停用、时钟复位所有权以及 DMA 访问。
DMA/IOMMU 保护能力须独立审查，再确定可声明的隔离范围。

实板顺序为主机启动与 CPU hotplug、Jailhouse 激活/停用、最小定时器或 UART inmate、
cell 创建/销毁及资源回收，最后再测试 Linux inmate 或业务外设。
独立 Linux cell 的设备树只描述分配给它的资源，操作方法参考
[non-root Linux 说明](https://github.com/siemens/jailhouse/blob/master/Documentation/non-root-linux.txt)。

## 10. 同时运行阶段的后续设计

独立验证通过后，可比较两个方案：

| 方案 | 需要重新核对的内容 |
| --- | --- |
| EVL 在 root Linux 中，另分 CPU 给 Jailhouse cell | EVL CPU 集与可移交 CPU、CPU hotplug、IRQ 路由、PSCI、Jailhouse 激活前后时延 |
| 普通 root Linux 管理 Jailhouse，EVL 在独立 Linux cell 中 | 精简 inmate DT、分配 CPU/RAM/设备、虚拟中断和定时器、EVL pipeline、通信和目标 I/O |

CPU 互不重叠仍共享部分缓存、内存带宽和芯片资源；组合方案需要带负载重新测量。
这一阶段的中断路径、CPU hotplug 和设备所有权与独立测试不同，因此单独保存验证结果。

## 11. 当前验证状态与下一步

| 验证类型 | 本轮结果 | 后续工作 |
| --- | --- | --- |
| 公开 refs 与版本文件 | PASS | 保存精确来源；实现时更新板级提交及发行锁 |
| ARM64/GICv2/定时器 pipeline 标记 | PASS（静态） | 在 RK3576 上验证 IRQ、时钟和调度 |
| EVL/libevl ABI 范围 | PASS（静态） | 构建库、安装、运行和压力测试 |
| Jailhouse RK3576 现成配置 | 查询未发现 | 编写 system/cell、审查主机接口及固件 |
| 6.18 内核、DEB、headers 与镜像 | NOT-RUN | 完成板级输入和第 5 节接入后构建 |
| 实板与同时运行 | NOT-RUN | 分别完成验收后进入组合阶段 |

下一步按官方 6.18/EVL 来源建立最小板级层，结合现有 DTS 核对连线和板卡启动条件，
完成无 GUI 镜像启动，再分别推进 EVL 和 Jailhouse。NPU 驱动和 AI 算法不列入验收；
其他扩展按实际业务需求分阶段加入。
正式交付时，同步记录内核/DTB/headers 的版本、大小和哈希，验证外部模块编译、
签名 APT、升级后重启及回滚。APT 与 Release 编排遵循仓库 `DELIVERY_POLICY.md`。

## 12. 排除 NPU 后的可行性评估

评估结论：建议进入分阶段原型验证。基础 6.18 和 EVL 路线有可复用的架构及平台源码，
Jailhouse 的主要前置条件仍是主机内核接口和实板 EL2/PSCI。NPU 不参与这些基础机制，
排除该项可减少外置驱动及运行时的配套工作。

下表为基于源码与本轮编译试验的工程判断：

| 目标 | 判断 | 主要工作和完成判据 |
| --- | --- | --- |
| 6.18 无 GUI 基础系统 | 工程上可行，需板级移植 | 固定源码，迁移 CM5/A7 供电和启动描述；串口、存储、SMP、温控、必要网络实测通过 |
| Xenomai 4 定时与调度 | 具备移植条件 | 使用已有 ARM64、GICv2、架构定时器和匹配 ABI，完成自测、hectic、latmus 及带负载测量 |
| 指定设备实时 I/O | 按设备单独判断 | 确定 GPIO/SPI/UART/网络等业务路径，审查 OOB 支持并测端到端时延 |
| Jailhouse 基础 cell | 条件可行，风险较高 | 验证 6.18 管理模块与主机补丁，确认 EL2、PSCI、GICv2、RAM 和设备所有权，再运行最小 inmate |
| EVL 与 Jailhouse 同时运行 | 待独立功能验证后评估 | 选择 root/non-root 布局，重新验证中断、CPU 移交、设备分配及组合负载下时延 |
| NPU 与 AI 算法 | 不在范围内 | 不以 NPU 驱动构建或算法结果作为通过条件 |

### 12.1 已执行的设备树编译试验

使用官方 EVL 的固定提交 `666329d71c1157faacd86ca5b41f7937c10136f8`（6.18.65）
及本地 6.18 A7 参考 DTS。参考输入 SHA256 为
`0fcc860f03d3017ab31596839d0a7e47ebc120e5226855ef25d5e2f65dad3978`。
全部修改位于诊断目录，正式板级 DTS 和原始参考文件保持原样。

同一提交的源码还能找到 RK806 I2C、RK3576 eMMC 和 GMAC 对应处理；UART 使用
`snps,dw-apb-uart` 通用匹配路径。这些匹配支持最小系统移植的选型，板级供电、PHY、
复用和驱动绑定继续通过配置及实板检查。

| 试验 | 变换 | 实际结果 |
| --- | --- | --- |
| A：仅去 NPU | 移除缺失的 NPU include、`&rknpu`、`&rknpu_mmu` 覆盖 | CPP 通过，DTC 失败，报告四个不存在的标签：`pwm2_8ch_3`、`pwm0_2ch_0`、`vdec`、`vdec_mmu` |
| B：缩减后的结构诊断 | 在 A 上移除两个 PWM 和两个视频覆盖、PWM 风扇节点及六个仅关联该风扇的 cooling map | CPP 和 DTC 通过；保留五条 GPIO interrupt-provider 告警 |

试验 B 的 DTB SHA256 为
`7410523c03359ac33ac2cea6d7525b4a6a853736606426dd96ea724d2b88246e`。
`fdtget` 确认输出包含双 GMAC、SD/eMMC、UART0 节点，所查节点状态为 `okay`。
这些结果覆盖源码组合、标签解析和 DTB 内容；节点的真实驱动绑定与电气行为在实板阶段验收。

诊断 DTB 沿用参考板 model，且缩减了风扇控制，仅用于评估源码结构，不作为烧录产物。
上板前应完成 CM5 核心板供电、引脚和启动核对，落实 PWM 风扇支持或经验证的独立散热方案，
再进行负载及实时测试。PMIC regulator 和 CPU 热保护基础定义在本试验中保留。
PWM 控制器的 binding、驱动和板级节点仍需配套审查；缺少标签应按目标版本适配，
不通过随意改名掩盖。

两步变换保存为 `docs/evidence/rk3576-linux618-no-npu-probe-2026-12-03.patch` 和
`docs/evidence/rk3576-linux618-minimal-probe-2026-12-03.patch`。
编译报告、版本、哈希及诊断限制见
`docs/evidence/rk3576-linux618-feasibility-2026-12-03.json`。
原始日志位于 `output/research-linux618-feasibility-20261203/`。

在仓库根重放诊断变换和编译时，将 `EVL_SOURCE` 指向该精确提交的官方源码 checkout。
下面只生成离线诊断文件：

```bash
(
set -e
: "${EVL_SOURCE:?请指定固定提交的 EVL 6.18 源码目录}"
test "$(git -C "$EVL_SOURCE" rev-parse HEAD)" = 666329d71c1157faacd86ca5b41f7937c10136f8
REFERENCE_DTS='../docs/sch/6.18内核rk3576-newbeepi-a7.dts'
printf '%s  %s\n' 0fcc860f03d3017ab31596839d0a7e47ebc120e5226855ef25d5e2f65dad3978 \
  "$REFERENCE_DTS" | sha256sum --check -
PROBE_DIR=output/linux618-feasibility-replay
mkdir -p "$PROBE_DIR"

patch --batch --output "$PROBE_DIR/no-npu.dts" "$REFERENCE_DTS" \
  < docs/evidence/rk3576-linux618-no-npu-probe-2026-12-03.patch
patch --batch --output "$PROBE_DIR/diagnostic.dts" "$PROBE_DIR/no-npu.dts" \
  < docs/evidence/rk3576-linux618-minimal-probe-2026-12-03.patch

cpp -nostdinc -undef -D__DTS__ -x assembler-with-cpp \
  -I "$EVL_SOURCE/include" \
  -I "$EVL_SOURCE/arch/arm64/boot/dts/rockchip" \
  "$PROBE_DIR/diagnostic.dts" > "$PROBE_DIR/diagnostic.pp.dts"
dtc -@ -I dts -O dtb -o "$PROBE_DIR/diagnostic.dtb" \
  "$PROBE_DIR/diagnostic.pp.dts"
)
```

### 12.2 EVL 与 Jailhouse 的关键判断

EVL 所需的架构层已有明确来源：ARM64 配置、GICv2 pipeline 标记、架构定时器及
libevl ABI 匹配均已静态核对。优先验证定时器和线程切换，再按应用选定的 I/O 路径扩展。
普通驱动支持、实时驱动支持和目标周期达标分别记录，具体周期与最大允许抖动尚待确定。

Jailhouse 已有 ARM64/GICv2 实现和 HiKey、Pine64 等示例；RK3576 需要自己的 system/cell
配置。所查 6.18 源码在 `ioremap_page_range` 和 `__hyp_stub_vectors` 的定义文件中
未见对应模块符号导出，而所查 Jailhouse 驱动直接引用这些符号。应在主机内核接口适配
之后用目标构建目录完成模块编译和 modpost，最终检查实际 `Module.symvers`。
本轮未执行该模块构建。

本地缓存 U-Boot 配置中未观察到强制降到 EL1 的配置，启动代码具有 EL2 路径。
这是启动软件检查；BL31、启动介质上实际使用的 U-Boot 和各 CPU 进入 Linux 的异常级别
仍需串口及内核日志确认。`CONFIG_ARMV8_PSCI` 表示 U-Boot 自身的 PSCI 实现选择，
外部 BL31 提供的 PSCI 能力另外检查；其配置值不单独决定 CPU 移交结果。

Jailhouse 的设备分配还需核对 DMA 保护和时钟/复位共享。初次原型选择最小定时器或
UART inmate，随后测试需要 DMA 的外设及内存隔离范围。排除 NPU 后，网络和其他
DMA 设备仍按自身访问能力审查。

### 12.3 优先验证的条件和顺序

1. 在可启动基线上取得启动异常级别、PSCI 和 CPU 拓扑证据，测试 CPU 移交/回收能力。
   若 EL2 未提供，先处理 CM5 引导链；EVL 的独立路线可继续验证。
2. 完成 6.18 最小板级层及散热处理，构建匹配的内核、DTB、headers 和无 GUI 镜像。
3. 完成基础启动与存储测试后，分别运行 EVL 自测和 Jailhouse 管理模块/最小 cell。
4. 确定实际任务周期、允许抖动和目标 I/O，再运行对应负载并决定组合架构。

可先在目标板收集以下只读信息，输出应关联实际镜像和内核版本：

```bash
uname -a
lscpu
sudo dmesg | rg -i 'EL2|HYP|PSCI|GIC|arch_timer'
cat /proc/interrupts
```

当前判断支持开始原型移植；完整内核构建、实板运行和目标实时指标分别是后续完成条件。

## 13. 可启动候选基线的 EL2/PSCI 检查

2026-12-03，需求 `REQ-CM5-RT618-003`。本轮发现 A7 无 GUI 镜像已生成，
版本为 `25.11.0-trunk+a7.1`，内核为 `6.1.115-vendor-rk3576-dshanpi-a1-cm5`，
构建 UUID 为 `5b555c8f-f17b-4c8d-b8ae-5d98cb252bf9`。
镜像 SHA256 校验通过。该镜像是否已烧录及实际启动版本尚待实板连接确认。
用户已确认目前没有设备，本轮结束于软件及产物检查，实板项目待设备到位后执行。

| 检查 | 结果与证据范围 |
| --- | --- |
| 配套 DTB DEB | A7 DTB 的 PSCI compatible 为 `arm,psci-1.0`、method 为 `smc`，8 个 CPU 的 enable-method 均为 `psci` |
| 配套内核 DEB | 包内配置启用 `CONFIG_ARM_PSCI_FW`、`CONFIG_SMP`、`CONFIG_HOTPLUG_CPU`、`CONFIG_ARM_GIC`、`CONFIG_ARM_ARCH_TIMER` |
| KVM 配置 | 包内为 `CONFIG_KVM=y`；实际启动模式和 Hypervisor 状态需读取启动日志 |
| 本地 U-Boot 配置及源码 | 未观察到强制 EL1 的配置，早期 Linux DTB 路径选择 A7；实际引导链仍需实板日志 |
| 实板 EL2、PSCI 固件探测和 CPU_OFF/CPU_ON | `NOT-RUN`，用户确认目前无设备；本轮工具主机为 x86_64 WSL，无目标板连接 |

静态证据、包/DTB/镜像哈希和采集器软件检查见
`docs/evidence/rk3576-el2-psci-baseline-2026-12-03.json`。

已新增只读采集器 `tools/collect-rk3576-el2-psci.sh`。在运行基线系统的 RK3576 板上，
将脚本经可用控制通道送入 Bash 执行。若板上有本仓库，可运行：

```bash
sudo bash tools/collect-rk3576-el2-psci.sh
```

采集器输出实时 DT 的板卡身份、PSCI 声明、CPU online 状态、所选内核配置，以及
当前启动的 dmesg 或 journal 内核日志。它会拒绝把 x86/WSL 或非 RK3576 的结果当成
目标板证据，不加载模块、不切换 CPU 状态、不重启，也不写启动配置。

`EL_ENTRY=EL2_REPORTED` 表示日志中出现内核报告的所有 CPU 以 EL2 进入信息；
`EL1_REPORTED` 或 `MIXED_REPORTED` 需要检查引导链。
`PSCI_FIRMWARE=VERSION_REPORTED` 表示固件探测版本已出现在运行日志中。
`UNKNOWN` 表示缺少可判定的日志，需补充同一次启动的串口日志或保留的内核日志。
脚本退出 0 仅表示采集完成。

取得上述证据后，再根据板上任务、独立串口和恢复条件安排逐 CPU 下线/上线检查，
确认 PSCI 的 CPU 移交和回收。Jailhouse 管理模块及 cell 激活另行验证。

## 14. 自有内核仓库的组织与逐步替换

需求 `REQ-CM5-RT618-004`。本节给出待实施的仓库结构、命令和阶段判据。
本轮只完善操作文档，未创建用户远端仓库、推送源码或切换现有构建配置。
Linux 6.18.65 和对应 EVL 提交沿用前文已核实快照，作为说明中的固定起点。

### 14.1 仓库和构建输入如何分工

建议把内核源码仓库放在 ArmBianOS checkout 之外，保留 Linux 原始目录及 Git 历史。
可按以下结构组织工作区，构建输出位于源码仓库之外或明确忽略的目录中：

```text
10-DShanPi/
├── ArmBianOS/                      板型、内核配置、补丁、BSP、镜像与验证
├── linux-rk3576/                   自有完整内核 Git 仓库
│   ├── arch/arm64/                 上游内核目录
│   ├── drivers/
│   ├── include/
│   └── Makefile
├── kernel-worktrees/               需要时创建的短期内核开发工作树
├── kernel-build/                   按路线分开的临时编译输出
├── dshanpi-build/                  有 checkout 时维护组件 DEB 和发行锁
├── dspi-config/                    有 checkout 时维护用户配置交互
└── docs/                           工作区阅读文档
```

按当前 G13 归属，板级/内核/DTS 的正式修改仍归 ArmBianOS。
`linux-rk3576` 保存上游基线和开发现场，开发完成的驱动修复导出为 ArmBianOS 补丁，
DTS/DTSI 回收到专属 `dt/` 输入目录，内核配置回收到 `config/kernel/`。
构建选择“自有仓库中的基线提交＋ArmBianOS 中的正式修改”，使每项修改只有一个正式入口。

| 内容 | 维护位置 | 构建如何取得 |
| --- | --- | --- |
| stable、EVL 上游完整源码与来源快照 | `linux-rk3576` | 固定 `KERNELSOURCE` 和完整 commit |
| 临时驱动开发、调试和代码对比 | 内核短期分支/worktree | 审查后导出并回收修改 |
| CM5/A7 DTS、驱动修复、内核配置及 BSP | ArmBianOS 专属目录 | 编译前导入 DTS、应用补丁和生成配置 |
| libevl、Jailhouse 主体来源与可选组件 DEB | dshanpi-build | 锁定组件来源、版本及配套内核 |
| 镜像、模块、DEB、日志和临时配置 | 编译输出/制品存储 | 按版本和哈希归档，源码提交只保留必要小型证据 |

如果以后把板级提交也纳入自有内核的正式发行分支，需要同时调整 G13 归属和来源锁定，
并将同一修复从 ArmbianOS 的构建补丁中移出，审查迁移前后的源码等价性。
本节采用当前政策下的基线加补丁方式。

### 14.2 Git remote、分支和 tag

一个内核仓库可以同时保存普通 Linux 和 EVL 历史；两条路线通过引用和构建配置选择。

| 引用 | 用途 | 更新方式 |
| --- | --- | --- |
| remote `origin` | 自有 linux-rk3576 仓库 | 保存明确选定的分支和快照 tag |
| remote `upstream` | 官方 Linux stable | 获取 6.18.y 更新 |
| remote `evl` | 官方 linux-evl | 获取指定 EVL 6.18 快照 |
| `source/linux-6.18.y` | 跟踪普通内核原始历史 | 只做可快进的上游同步，保持无本地板级修改 |
| `work/cm5-a7-618` | 本轮基础板级移植 | 短期开发，完成后回收补丁 |
| `work/cm5-a7-evl` | 在 EVL 基线上验证所需改动 | 基于固定 EVL 提交创建，复用已审查板级输入 |
| `work/cm5-a7-jailhouse` | 开发主机内核兼容修复 | 普通 6.18 上独立验证，之后再决定组合 |
| `source/linux-v6.18.65` | 普通源码快照 | 已使用的 tag 保持不变 |
| `source/evl-v6.18.65-666329d7` | EVL 源码快照 | 保存精确 rebase 提交，后续更新创建新 tag |

EVL 官方说明 rebase 分支可重写历史，应固定并保存旧提交。更新 EVL 时取得新快照，
在新工作分支重新检查板级补丁，不强推覆盖已关联历史包的 tag。
参考 [EVL 维护规则](https://evlproject.org/devprocess/)。

### 14.3 首次建立仓库的命令

先在自有托管服务创建空仓库，或通过服务提供的 fork/mirror 导入方式保留完整上游历史。
空仓库不预置 README 提交。下面示例克隆官方 stable，添加 EVL 来源，并创建两个快照 tag。
未使用浅克隆；下载体积和历史同步时间应按主机实际网络安排。
`MY_KERNEL_URL` 由操作者设置为自有仓库的 HTTPS 地址。

```bash
(
set -e
: "${MY_KERNEL_URL:?请先设置自有内核仓库的 HTTPS 地址}"
cd /home/lk/10-DShanPi

git clone --origin upstream --single-branch --branch linux-6.18.y \
  https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git linux-rk3576
cd linux-rk3576
git branch -m source/linux-6.18.y
git remote add origin "$MY_KERNEL_URL"
git remote add evl https://gitlab.com/xenomai/xenomai4/linux-evl.git
git fetch evl \
  refs/heads/v6.18.y-evl-rebase:refs/remotes/evl/v6.18.y-evl-rebase

LINUX_BASE=4700e3adf3b24b39dd4929e9c6d62811ba3ccea8
EVL_BASE=666329d71c1157faacd86ca5b41f7937c10136f8
git cat-file -e "$LINUX_BASE^{commit}"
git cat-file -e "$EVL_BASE^{commit}"

git tag -a source/linux-v6.18.65 "$LINUX_BASE" \
  -m 'Linux 6.18.65 upstream snapshot for CM5 evaluation'
git tag -a source/evl-v6.18.65-666329d7 "$EVL_BASE" \
  -m 'EVL 6.18.65 source snapshot for CM5 evaluation'

git remote -v
git show --no-patch --format=fuller "$LINUX_BASE"
git show --no-patch --format=fuller "$EVL_BASE"
)
```

这些命令适用于首次创建，已有同名目录、remote 或 tag 时先读取现状再继续。
若 rebase 历史重写导致固定 EVL 提交不可达，命令在 `cat-file` 检查处停止；
从已保存的来源 tag、镜像或归档恢复该提交，或重新核实新快照后更新计划。

在自己审查过来源、目标仓库和 tag 后，可选择性执行首次保存。此处是操作说明，
本轮没有执行这些 push：

```bash
(
set -e
cd /home/lk/10-DShanPi/linux-rk3576
git push origin source/linux-6.18.y
git push origin refs/tags/source/linux-v6.18.65 \
  refs/tags/source/evl-v6.18.65-666329d7
git ls-remote origin refs/heads/source/linux-6.18.y \
  'refs/tags/source/linux-v6.18.65*' 'refs/tags/source/evl-v6.18.65-666329d7*'
)
```

按需要推送明确引用。历史发行使用的 commit 必须保持可取回，已发布 tag 和包字节保持不变。
Git 推送可另用 SSH remote；本版 Armbian 的 `KERNELSOURCE` 还用于通过 HTTP 读取
Makefile，因此接入示例使用支持 raw 文件获取的 HTTPS 来源。直接设置为本地路径或
未知托管服务，需要另外适配源码元数据读取逻辑。
私有仓库接入须同时处理 Git 和 Makefile HTTP 获取权限，凭据由受保护环境提供。

### 14.4 在自有内核工作树中开发，再回收正式修改

首次移植从普通 6.18 固定提交开分支；需要同时查看其他路线时可用
[Git worktree](https://git-scm.com/docs/git-worktree)共享对象库并隔离工作目录。
下面只创建短期开发分支：

```bash
(
set -e
cd /home/lk/10-DShanPi/linux-rk3576
git switch -c work/cm5-a7-618 4700e3adf3b24b39dd4929e9c6d62811ba3ccea8
)
```

在完整内核源码中按常规目录开发：板级硬件描述位于
`arch/arm64/boot/dts/rockchip/`，binding 位于 `Documentation/devicetree/bindings/`，
内核驱动位于对应 `drivers/` 子目录。先区分核心板和底板，把 PMIC、CPU 供电、存储与
底板接口分别梳理，保持设备树 include 和节点覆盖顺序可审查。

一个提交只处理一类修改，例如增加 CM5 核心板描述、增加 A7 底板描述、增加某个驱动
匹配、修复 Jailhouse 主机接口。配置、功能实现和验证证据分别管理。
对于原生 DTS 导入方式，开发时的 DT Makefile 修改用于直接内核验证；回收到 ArmBianOS
时由 `0000.patching_config.yaml` 的导入和 Makefile 规则落实，避免重复来源。

回收规则：

| 开发内容 | 回收位置 | 重复应用检查 |
| --- | --- | --- |
| DTS/DTSI 新文件 | `patch/kernel/rk3576-dshanpi-a1-cm5-mainline-6.18/dt/` | 同一文件不再额外通过源码 patch 引入 |
| 驱动、IRQ/时钟或架构修复 | 专属 6.18 补丁目录中的 `.patch` | 源码基线没有包含同一修复 |
| 内核配置 | `config/kernel/linux-rk3576-dshanpi-a1-cm5-mainline618.config` 或对应 `evl618.config` | 与有效 `LINUXCONFIG` 精确对应 |
| Jailhouse 主机内核修复 | 单独的 CM5 6.18 主机兼容补丁层 | 与 Jailhouse 用户组件源码/配方分别管理 |

对单独的驱动或架构修复提交，可使用
[git format-patch](https://git-scm.com/docs/git-format-patch)导出后审查：

```bash
(
set -e
: "${KERNEL_FIX_COMMIT:?请指定待回收的单个驱动或架构修复提交}"
cd /home/lk/10-DShanPi/linux-rk3576
PATCH_EXPORT_DIR="$(mktemp -d /tmp/cm5-kernel-patch-export.XXXXXX)"
git show --stat "$KERNEL_FIX_COMMIT"
git format-patch -1 "$KERNEL_FIX_COMMIT" --output-directory "$PATCH_EXPORT_DIR"
printf '%s\n' "$PATCH_EXPORT_DIR"
)
```

将审查后的补丁纳入 ArmBianOS 的对应功能分支和变更记录，再在固定基线上重新构建。
当前 A7 源码仍含未提交修改；新增 ArmBianOS worktree 不会自动带走这些文件。
开始隔离的 6.18 实现前，先审查并落实需要复用的源码，避免将临时工作树当成已固定输入。

### 14.5 ArmbianOS 接入清单

保持 `vendor` 继续选择现有 6.1，新增 `mainline618`、`evl618` 并实现各自的配置 Hook。
按当前加载时序，在家族配置之后、late family 默认值完成前设置内核输入，
并通过配置导出检查实际值。第 5 节列出的文件仍属于待实现内容。

普通路线的有效参数示意如下；`YOUR_NAMESPACE` 需替换为实际托管空间：

```bash
KERNELSOURCE='https://github.com/YOUR_NAMESPACE/linux-rk3576.git'
KERNELBRANCH='commit:4700e3adf3b24b39dd4929e9c6d62811ba3ccea8'
KERNEL_MAJOR_MINOR='6.18'
LINUXFAMILY='rk3576-dshanpi-a1-cm5'
LINUXCONFIG='linux-rk3576-dshanpi-a1-cm5-mainline618'
KERNELPATCHDIR='rk3576-dshanpi-a1-cm5-mainline-6.18'
```

EVL 路线选择同一自有仓库中保存的 EVL 提交，使用对应的 EVL 配置，复用经过验证的
6.18 板级层。Jailhouse 首先建立在普通 6.18 路线上；需要主机补丁时添加专属补丁层并
固定版本。两套独立验证结束后，再形成需要同时运行的配置。

`mainline618`、`evl618` 会参与包名形成，`LINUXFAMILY` 保持 CM5 独立空间。
用户空间继续选择 `RELEASE=noble`、`BUILD_DESKTOP=no`。
6.18 的补丁层应提供完整的 DT 导入和 Makefile 规则；原 6.1 补丁集合逐项迁移。
默认板级扩展及 `EXTRAWIFI` 的额外驱动补丁也要按路线评估，先保证串口、存储、
有线网络和散热路径可用，再增加其他需要的组件。

### 14.6 逐步替换和验收顺序

```mermaid
flowchart TD
    A[保存当前 6.1 输入 包和镜像] --> B[建立自有内核仓库并保存来源快照]
    B --> C[完成普通 6.18 板级输入]
    C --> D[Armbian 配置导出 内核编译 DEB 和 headers 检查]
    D --> E{软件检查通过}
    E -->|否| F[定位源码 配置或补丁后重试]
    F --> C
    E -->|是| G[组装普通 6.18 无 GUI 候选镜像]
    G --> H{目标设备到位}
    H -->|否| I[保存候选及证据 实板项目待执行]
    H -->|是| J[独立介质验证启动 存储 网络 温控]
    J --> K{基础系统通过}
    K -->|否| L[保存串口并恢复已验证介质]
    L --> C
    K -->|是| M[EVL 与 Jailhouse 分别接入并验证]
    M --> N[决定组合方案并重新测量]
    N --> O[验证精确包集的 APT 升级 重启和回滚]
```

| 阶段 | 修改范围 | 进入下一阶段的条件 |
| --- | --- | --- |
| 0：冻结旧基线 | 保存现有源码、DTB、DEB、镜像和哈希 | 可定位旧产物；实板验证状态按原记录保存 |
| 1：内核仓库 | 导入官方历史，保存 stable/EVL 快照 | tag/commit 可取回，Makefile 元数据可读取 |
| 2：普通 6.18 软件验证 | 板级 DTS、配置、驱动和构建接入 | 配置导出、源码编译、包身份、DTB、headers 外部模块编译通过 |
| 3：普通 6.18 实板 | Noble CLI、引导链和基础外设 | 冷/热启动、存储、网络、温控、EL2/PSCI 等适用测试完成 |
| 4A：EVL | 替换为固定 EVL 基线，加入匹配 libevl | 基础回归、EVL 自测、时延及所需 I/O 验证通过 |
| 4B：Jailhouse | 普通 6.18 主机接口和板级 cell 配置 | EL2/CPU 移交、管理模块、最小 cell 和资源回收通过 |
| 5：组合与交付 | 选择组合布局及版本元包 | 组合时延、精确包集、升级后重启和回滚通过 |

当前没有目标设备，可先完成阶段 1–2 的软件工作。NPU 驱动和 AI 算法持续排除在验收外；
PWM 风扇、CPU 热保护及实际散热条件属于基础系统要求。
上板测试按阶段边界执行，未测试能力继续保留为 `NOT-RUN`。

初次更换采用独立启动介质上的完整候选镜像，先验证启动配置与 rootfs 包集。
后续系统内升级使用经过测试的 DEB/APT 一致包集；多版本包能否并存、启动链接、
initramfs、DTB 路径及回滚行为分别核对。U-Boot 不纳入普通在线内核更新集合。

### 14.7 每轮需要固定的输入及更新规则

每次候选至少关联：自有内核 URL/基线 commit、ArmBianOS commit、补丁层和实际内核
配置摘要、工具链版本、U-Boot/DDR/BL31 配套、内核 release、DEB/headers 的版本与哈希、
镜像 SHA256 和构建 UUID。加入 EVL/Jailhouse 后，再记录对应组件 commit 与 ABI/依赖。
正式发行的三仓提交和精确包集由 dshanpi-build 的既有 lock/计划结构记录。

Git 分支用于开发和追踪更新，`KERNELBRANCH=commit:<完整哈希>` 用于固定构建输入。
版本号提高时与内容变化关联，保留旧 lock、tag、包和证据。新上游小版本先创建候选，
重放板级修改、检查差异、构建并回归，通过后再更新正式锁定；EVL 的 rebase 历史单独处理。
内核版本、Debian 包版本和镜像发行版本分别记录。

相关源码入口为 `config/boards/dshanpi-a1-cm5.csc`、
`config/sources/families/rk35xx.conf`、`config/sources/common.conf`、
`lib/functions/configuration/main-config.sh`、`lib/functions/general/git-ref2info.sh`、
`lib/functions/compilation/kernel-config.sh` 及 `kernel-patching.sh`。
后两者均在 compilation 目录。通用定制方式可对照
[Armbian user configurations](https://docs.armbian.com/build-framework/user-configurations/)，
实现参数与时序以本 checkout 为准。

## 15. 自有 fork 下载与改动跟踪

需求 `REQ-CM5-RT618-005`。2026-12-04 核对的自有仓库为
[`likuanzheng/linux-6.18`](https://github.com/likuanzheng/linux-6.18)，来源为 `gregkh/linux`。
当时远端只有 `master`，提交 `fe6ff8d5d675c01793b9f051d16055dd4aa75244` 的
Makefile 为 **7.4.0-rc5**，尚无 `linux-6.18.y`。因此按下面的职责准备本地仓库：

| 名称 | 指向/用途 |
| --- | --- |
| 本地目录 | `/home/lk/10-DShanPi/linux-6.18` |
| `origin` | `https://github.com/likuanzheng/linux-6.18.git`，用户自己的 fork |
| `upstream` | `https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git`，官方 stable |
| `origin/master` | 保留 fork 原始引用，不能仅改名后当作 6.18 |
| `source/linux-6.18.y` | 跟踪 `upstream/linux-6.18.y` 的普通内核来源 |
| `work/cm5-a7-618` | 从固定的 6.18 来源提交创建，记录本项目开发改动 |

### 15.1 下载失败时先检查网络和版本

原 `gnutls_handshake() failed` 在 Git HTTP/1.1 和 OpenSSL curl 均可复现，
HTTP 代理曾成功读取 fork 引用，但存在间歇性 TLS 中断。kernel.org 分支查询正常。
本轮不修改全局 Git 配置或关闭证书校验；代理配置只放本次命令或本地 `.git/config`，
主机地址变化后重新核对代理端点，不提交个人代理配置。

网络恢复后可从自有 fork 克隆并保留历史。首次导入只有 master 的 fork 时，
使用 `--no-checkout`，取得正确的 6.18 来源后再检出开发分支。
已有目标目录时先检查 `git status`，不覆盖或删除已有工作。
复用对象库加速时，当前 Git 2.34.1 的 `--reference` 应指向公共 Git 目录，
不能直接指定 linked worktree；本轮公共目录为 `cache/git-bare/kernel/.git`。
使用 `--dissociate` 并检查 alternates 已解除，确保新仓库可独立保留。

### 15.2 从官方获取 6.18 并建立本地开发分支

下面是首次完成自有 fork 克隆后的操作方式。`upstream` 或同名分支已存在时先读现状；
网络参数按实际链路设置。本轮 kernel.org 直连可用，示例仅对该次获取清空代理。

```bash
(
set -e
cd /home/lk/10-DShanPi/linux-6.18
git remote add upstream https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git
git -c http.proxy= -c http.version=HTTP/1.1 fetch --no-tags upstream \
  refs/heads/linux-6.18.y:refs/remotes/upstream/linux-6.18.y
git branch --track source/linux-6.18.y upstream/linux-6.18.y
git switch --no-track -c work/cm5-a7-618 source/linux-6.18.y
git config remote.pushDefault origin
git config push.default current
git remote -v
git status --short --branch
git show HEAD:Makefile | head -n 5
)
```

开发分支不跟踪 `origin/master`，避免将其他内核版本的更新合入当前 6.18 移植。
每次候选在记录中固定所采用的完整 commit，不以移动中的分支名代替来源证据。

### 15.3 查看与保存自己的改动

```bash
cd /home/lk/10-DShanPi/linux-6.18
git status --short --branch
git diff --stat
git diff
git diff --cached
git log --oneline upstream/linux-6.18.y..HEAD
git diff --stat upstream/linux-6.18.y
```

`status` 同时查看新增文件，`diff` 查看未暂存改动，`diff --cached` 查看将进入提交的改动。
末两条用于比较当前开发结果与本地记录的官方 6.18 来源；更新 upstream 引用后比较基准也会变化。
根据第 14 节按功能拆分提交，只暂存明确审查的文件，不提交 `.config` 临时副本、编译输出或凭据。
内核正式配置回收到 ArmBianOS 的 `config/kernel/`，构建目录放源码树外。

本轮初始化不执行远端写入。之后需要将本地来源和开发分支保存到自己的 fork 时，
可分别执行以下命令；目标引用已存在且无法快进时先审查差异，不强推覆盖：

```bash
git push origin source/linux-6.18.y:linux-6.18.y
git push --set-upstream origin work/cm5-a7-618
```

第一条用于补齐自有 fork 的 6.18 来源分支，第二条使开发分支跟踪自有远端分支。
完成推送后通过 `git ls-remote` 核对远端提交。后续普通 6.18、EVL、Jailhouse 的接入和
验收仍按第 14 节推进，下载与 Git 初始化不构成编译或实板验证。

### 15.4 Fork 与下载源码后新建仓库的选择

面向本项目 RK3576/A7、EVL 和 Jailhouse 的长期适配，推荐继续使用现有官方 stable fork，
保留上游完整 Git 历史。Fork 本身就是用户自己的仓库，可以独立维护分支、提交和 tag。

| 方式 | 上游历史 | 对本项目的影响 |
| --- | --- | --- |
| Fork 官方仓库，再选定 6.18 分支 | 保留 | 当前首选，便于定位修复、同步 6.18 更新和比较板级改动 |
| Git clone 官方仓库，再推送到自己新建的空仓库 | 保留所导入引用的历史和提交身份 | 源码维护能力相同；托管平台上可作为独立仓库维护 |
| 下载 6.18 tar.xz/ZIP，解压后 git init | 只有新导入的源码快照 | 可以跟踪之后的自有修改，但缺少上游提交、blame 和完整 bisect 依据；更新需要额外比对和补丁管理 |

普通 6.18、EVL 和 Jailhouse 路线分别保存来源提交与本地适配，逐项回收可复用补丁。
EVL rebase 分支可能重写历史，使用不可变来源快照；构建固定 commit，更新先进入候选。
保留现有 fork 即可，补齐正确的 6.18 来源引用，无需为了记录自己的修改重新导入源码快照。
相关机制见 [GitHub fork 说明](https://docs.github.com/en/pull-requests/reference/forks)、
[Git clone](https://git-scm.com/docs/git-clone) 与 [EVL 维护规则](https://evlproject.org/devprocess/)。

2026-12-04 首轮下载完成时，自有 fork 的历史及对象已保存，尚未检出源码文件；
当时添加 upstream 和创建开发分支的命令中断。随后用户明确要求拉取 6.18 专用分支，
已按第 15.2 节完成，当前状态见第 15.5 节。

### 15.5 已取得的 6.18 开发基线

需求 `REQ-CM5-RT618-006`，执行日期 2026-12-04。
在 `/home/lk/10-DShanPi/linux-6.18` 中保留自有 fork 为 `origin`，添加官方 stable 为
`upstream`，获取并检出 **Linux 6.18.66**。91,273 个跟踪文件已检出，工作树干净，
仓库保持非浅克隆，未使用 alternates 依赖其他缓存。

| 引用 | 本次提交 | 用途 |
| --- | --- | --- |
| `upstream/linux-6.18.y` | `2c7bb1d0212c23234a9f85123eb7a36eecc76776` | 本地记录的官方来源 |
| `source/linux-6.18.y` | 同上 | 跟踪 `upstream/linux-6.18.y`，保留干净来源 |
| `work/cm5-a7-618`（当前） | 同上 | 后续板级开发适配，尚无自有修改 |
| `master` / `origin/master` | `fe6ff8d5d675c01793b9f051d16055dd4aa75244` | 保留 fork 原始 7.4-rc5 引用 |

开发分支当前没有设置 tracking branch，本地 `remote.pushDefault=origin`、
`push.default=current` 用于以后显式推送同名开发分支。此次只拉取并准备本地工作树，
没有创建或覆盖远端引用，故自有 fork 的远端 6.18 分支仍需后续同步。
`upstream` 的 fetch refspec 只跟踪 `linux-6.18.y`；`origin` 的 refspec 获取自有 fork
中的分支，便于后续新增开发分支后的同步。
`upstream` 按当时可用链路设置本地 `remote.upstream.proxy` 为空，不提交代理配置。

后续开发从以下目录和分支开始，无需重新运行首次建仓命令：

```bash
cd /home/lk/10-DShanPi/linux-6.18
git switch work/cm5-a7-618
git status --short --branch
git diff
git diff --cached
git log --oneline 2c7bb1d0212c23234a9f85123eb7a36eecc76776..HEAD
git diff --stat 2c7bb1d0212c23234a9f85123eb7a36eecc76776
```

其中固定哈希用于比较本轮移植起点，后续 fetch 不改变该比较依据。
证据见 `docs/evidence/rk3576-linux618-development-baseline-2026-12-04.json` 与
`docs/change-records/CR-2026-12-04-linux618-development-branch.md`。
本轮尚未编译 6.18、添加板级修改或执行实板测试；第 5 节 Armbian 接入仍需实施。

## 16. 硬件到货前的候选镜像计划

2026-12-04，需求 `REQ-CM5-RT618-007`。
用户确认以自有 6.18 内核形成硬件到货前的首版镜像，具体工作、阶段依赖、交付物和
离线验收见 [CM5/A7 PREHW-01 工作计划](rk3576-linux618-prehardware-plan.md)。

本轮重新核对，内核开发分支已跟踪 `origin/work/cm5-a7-618`，远端与本地均为
`2c7bb1d0212c23234a9f85123eb7a36eecc76776`；自有 fork 的 HTTP Makefile 查询通过。
该跟踪关系是用户近期完成的更新，第 15.5 节保留首次分支准备时的事实。

首版采用普通 Linux 6.18.66、Noble CLI 与独立 CM5 包空间；按 M0–M6 完成固定输入、
板级移植、Armbian 接入、内核/headers、精确系统包集、镜像检查和归档。
启动与硬件功能进入到货后的 H1，EVL 与 Jailhouse 随后分别适配；NPU/AI 持续排除。
本轮完成计划和起点核对，6.18 板级实现、完整内核及镜像构建仍为待实施。

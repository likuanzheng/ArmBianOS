---
record_id: CR-2026-12-03-linux618-rt-plan
date: 2026-12-03
repository: armbianos
requirements:
  - REQ-CM5-RT618-001
---
# RK3576 Linux 6.18 与实时/虚拟化组件调研

## 需求与范围

用户目标内核为 6.18，要求确认 Rockchip 维护源码和替换步骤，最终适配 Xenomai 4 与
Jailhouse。用户已确认先分别适配并验证两套功能，再评估同时运行；当前仅有 DTS，
按官方 Linux 6.18/EVL 来源评估移植。本轮交付来源核实、
可追溯小型证据和迁移操作文档；现有 vendor 6.1 与未提交 A7 实现保持原样。
维护文件为 `docs/rk3576-linux618-xenomai4-jailhouse.md`，并向工作区 docs 目录提供阅读副本。

## 业务逻辑

用公开 Git refs、精确提交 Makefile、EVL Kconfig/UAPI 和 Jailhouse configs/driver
进行源码核对。区分 Rockchip 厂商 BSP、Linux stable 和 EVL 三类来源，按 6.18 基础
板级层、EVL、Jailhouse、组合验证的依赖关系给出步骤。
普通与 EVL 路线在文档中标为待实现，内核包维持 CM5 命名空间。来源查询和静态 ABI
关系与编译及实板结果分别报告，避免将通用 ARM64 支持写成 RK3576 已通过验收。

## 流程

```mermaid
flowchart TD
    A[接收 6.18 和双套件目标] --> B[读取政策并运行源码门禁]
    B --> C[查询官方 refs 和源码]
    C --> D{来源及版本证据可获取}
    D -->|否| E[记录失败并从官方可用入口重试]
    E --> C
    D -->|是| F[核对 ARM64 GIC 定时器 ABI 和板级配置]
    F --> G[记录已知来源与移植缺口]
    G --> H[形成分阶段方案和静态检查]
    H --> I{文档和证据通过检查}
    I -->|否| J[修正引用或说明后重试]
    J --> H
    I -->|是| K[在权限允许后写入阅读副本并校验]
    K --> L[交付文档 后续单独实施移植与实板测试]
```

## 安全与失败分支

本轮只读取远端公开源码，在临时目录检查小型上游仓库，在忽略目录保存下载输入。
未克隆完整目标内核、修改板级参数、切换分支、构建、烧录或发布。
历史 denx 入口返回 502，使用官方文档提供的 GitLab 地址成功查询；个别原始文件遇到
限流或旧路径 404 后，按目标源码目录和正确文件名完成所需检查。
缺失的 NPU DTSI、实际内存布局、EL2/PSCI 和目标实时业务要求按未决输入管理，
本轮不猜测设备地址、资源分配或引脚修改。写入外层 docs 按环境文件系统权限流程执行。

## 测试报告

| 类型 | 命令/检查 | 结果 | 证据 |
| --- | --- | --- | --- |
| static | `python3 tools/check-delivery-policy.py` 与 A1/CM5 source gate | PASS | 本轮调研前工具输出，受保护 A1 文件通过 |
| public-source | 对 Rockchip、EVL、libevl、Jailhouse 执行 `git ls-remote`，读取精确提交版本文件 | PASS | `docs/evidence/rk3576-linux618-source-audit-2026-12-03.json` 保存命令、refs 和摘要 |
| static | 检查 ARM64 EVL、GICv2 与 arch timer pipeline 标记，比较 EVL/libevl ABI 范围 | PASS | 上述证据中的源码摘要及 ABI 数值，检查输入保存在 `output/research-linux618-20261203/` |
| static | 检查 Jailhouse configs 是否含 RK3576，并审查主机符号依赖 | PASS | 所查 next 提交未找到 RK3576 配置；文档按待移植状态列出接口核对项 |
| documentation | 检查围栏配对、提交与证据一致性及 Bash 片段语法 | PASS | 5 个围栏块配对，其中 3 个 Bash 块通过 `bash -n`；ABI 数值与来源证据一致；本轮工具输出 |
| delivery | 阅读副本写入及回读，`cmp docs/rk3576-linux618-xenomai4-jailhouse.md /home/lk/10-DShanPi/docs/rk3576-linux618-xenomai4-jailhouse.md` | PASS | 两份内容一致，SHA256 为 `9a2a48ec79bbc8f555f37832f546ba841215097e92ea95f0784912ac3ea3f4fa`；已包含用户的来源选择 |
| static | 政策、source gate、记录门禁及 `git diff --check` 最终复跑 | PASS | 本轮工具输出；政策与 source gate 通过，4 份记录通过，差异无空白错误 |
| build | 6.18 内核、匹配 headers、EVL/libevl 与 Jailhouse 编译 | NOT-RUN | 本轮未实现 6.18 构建路线，未启动完整内核构建 |
| hardware | 启动、实时 I/O、EL2/cell、升级后重启、回滚和组合时延 | NOT-RUN | 依赖板级移植、目标设备和测试方案 |

## 未完成项

后续以官方 Linux 6.18/EVL 为来源，结合现有 DTS 核对 CM5/A7 连线，
实现独立的 6.18 构建配置、补丁和设备树层，完成软件包/headers 及镜像验证。
NPU DTSI 及扩展能力另行获取或移植，不作为最小启动前置条件；
EVL 与 Jailhouse 分别实测，之后选择组合架构。具体实时周期、最大抖动、目标 I/O、
内存容量和 CPU 分配在实施前确定。

## 交付影响

新增选型和操作文档、可复现来源证据及 G14 记录。共享政策和四板可执行代码均未改变，
原 A1 和现有 CM5/vendor 6.1 保持原样。本轮不产生 APT 或 Release 产物，后续内核与
主机补丁归 ArmBianOS，可选组件 DEB 配方和发行锁归 dshanpi-build；设备端交互归
dspi-config。新文件尚未暂存或提交。

来源证据文件 SHA256 为 `9295b3700f8372cfb870ef96e46b1604d6fce92deea90fbbe151b9b38d9c1a72`。

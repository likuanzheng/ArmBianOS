---
record_id: CR-2026-12-03-el2-psci-baseline
date: 2026-12-03
repository: armbianos
requirements:
  - REQ-CM5-RT618-003
---
# CM5/A7 可启动候选基线 EL2/PSCI 检查

## 需求与范围

用户要求检查可启动基线的 EL2/PSCI，为 Jailhouse 移植确认前置条件。
本轮先检查现有记录和控制通道、A7 镜像及配套包，再准备可在目标板执行的只读采集器。
不涉及 NPU 或 AI，原 A1 和 CM5 运行代码及包内容保持不变。
用户随后确认目前没有设备；需要实板的部分待设备到位后执行，
不将当前 x86_64 WSL 的状态用作 RK3576 验收。

## 业务逻辑

发现 A7 CLI 镜像 `25.11.0-trunk+a7.1` 已生成，核对 SHA256、构建 UUID 及对应内核/DTB 包。
从 DEB 中读取实际配置和 DTB，确认 PSCI 声明及内核热插拔功能。
采集器首先核对 AArch64 和实时 DT 的 RK3576 标识，再只读获取内核配置、CPU 状态及
本次启动的内核日志，按明确日志区分 EL2、EL1、混合模式和信息缺失。
PSCI 声明和固件版本探测分别报告；CPU 下线/上线及 Jailhouse 激活不由该脚本执行。

## 流程

```mermaid
flowchart TD
    A[检查记录与目标连接] --> B[核对候选镜像和配套包]
    B --> C{目标 SSH 或串口可用}
    C -->|否| D[记录缺少接入并准备只读采集器]
    D --> C
    C -->|是| E{目标为 AArch64 RK3576}
    E -->|否| F[拒绝误采集并修正目标]
    F --> C
    E -->|是| G[读取实时 DT 内核配置 CPU 状态和本次启动日志]
    G --> H{日志可判定}
    H -->|否| I[标记 UNKNOWN 并补充同次启动日志]
    I --> G
    H -->|是| J[记录 EL2 或 EL1 以及 PSCI 固件探测]
    J --> K[另行核对 CPU 移交测试的任务和恢复条件]
```

## 安全与失败分支

采集器无硬件写操作，不加载模块、激活 Hypervisor、重启或更改网络/启动配置。
目标架构或 DT 不符时退出 2；dmesg 不可读时尝试当前启动的 journal，仍不可读时退出 2，
不以空日志判定通过。日志只选择 PSCI、EL、GIC、定时器和 SMP 等相关行。
无日志的 EL2/PSCI 标记 UNKNOWN，混合模式优先于单一 EL2 信息。
串口或 SSH 未知时请求目标连接，不尝试其他项目机器。
CPU_OFF/CPU_ON 属于独立实板操作，需结合板上任务和独立控制/恢复条件实施。

## 测试报告

| 类型 | 命令/检查 | 结果 | 证据 |
| --- | --- | --- | --- |
| static | `python3 tools/check-delivery-policy.py` 与 source gate | PASS | 本轮写入前工具输出，原 A1 四路径及 CM5 隔离通过 |
| artifact | 对 A7 `.img.sha` 执行 `sha256sum -c` | PASS | 镜像大小、哈希和构建 UUID 在 `docs/evidence/rk3576-el2-psci-baseline-2026-12-03.json` |
| package-static | 从精确 `linux-image-*` DEB 读取配置，从 `linux-dtb-*` DEB 提取 A7 DTB 后执行 `fdtget` | PASS | PSCI/SMP/hotplug 配置、PSCI 1.0/SMC 和 8 个 CPU 启动方式均在上述证据中 |
| syntax | `bash -n tools/collect-rk3576-el2-psci.sh`，脚本 `--help` | PASS | 本轮工具输出及采集器软件检查摘要 |
| software-simulation | 合成日志覆盖 EL2、EL1、混合模式、日志缺失、PSCI 错误和仅 DT 声明 | PASS | 六种输入检查均通过，记录在上述证据的 software_tests 中 |
| software-guard | 在当前 x86_64 WSL 执行采集器 | PASS | 正确退出 2 并标记 NOT-RUN；这是防误采集测试 |
| documentation | 文档和阅读副本同步，执行 `cmp`，检查六段 Bash 示例语法和新文件空白 | PASS | 副本一致，文档 SHA256 为 `a0b50a64bfc3cf941b3e55201cdc5439b6e7c326ff37cb2f12ba76ecdcf82ebe` |
| static | 政策、source gate、记录门禁、`git diff --check` 及新增文件独立空白检查 | PASS | 本轮最终工具输出，政策与源码门禁通过，6 份记录通过 |
| hardware | 目标板启动版本、EL2、PSCI 固件探测 | NOT-RUN | 用户确认目前没有设备，待设备到位后执行 |
| hardware | 逐 CPU 下线/上线、Jailhouse 激活和 cell | NOT-RUN | 需先取得目标日志并核对实板操作条件 |

## 未完成项

目前没有设备，后续取得目标板及 SSH 或串口，确认实际烧录和正在运行的版本后读取启动日志。
确认 EL2、PSCI 和 CPU 状态后，继续按目标任务和独立控制通道安排 CPU_OFF/CPU_ON，
再进行 Jailhouse 适配。完整 6.18 与实时测试仍在原移植任务中追踪。

## 交付影响

新增只读维护工具、静态基线证据及 G14 记录，迁移文档增加候选基线检查状态。
工具属于开发/验收入口，不进入设备端用户配置流程。未修改四板运行包、公共政策、
签名 APT 或 Release；所有实板结果按当前证据状态保留为未执行。

本轮静态基线证据 SHA256 为
`743b7be1625ad2041f7e5e12bd8d55ffa65325b495b5e0cd7cf087c495f21b25`。

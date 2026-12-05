---
record_id: CR-2026-12-03-cm5-newbeepi-a7
date: 2026-12-03
repository: armbianos
requirements:
  - REQ-CM5-A7-001
---
# DShanPi A1 CM5 的 NewBeePi A7 底板适配

## 需求与范围

在 `bsp/newbeepi-a7-vendor-6.1` 实现基于 NewBeePi A7 6.1 设备树定义的首版底板适配。参考文件为项目资料目录的 `6.1内核rk3576-newbeepi-a7.dts`，SHA256 为 `5628165658767afa68fba7cc1af88196797e8159daba50300191f582264b4cee`。内核基线为 `rk-6.1-rkr5.1`，本地编译使用已构建的 vendor 6.1.115 源码树。本轮覆盖 CM5 设备树、其构建选择及启动路径。

## 业务逻辑

板型仍为 `dshanpi-a1-cm5`。`CM5_CARRIER=newbeepi-a7` 选择独立 DTB，镜像名追加 `_newbeepi-a7`，U-Boot 早期读取路径和镜像启动配置使用同一 `BOOT_FDT_FILE`，U-Boot 内嵌控制 DTB 沿用 CM5。省略选项或指定 `base-v1` 时选择原 CM5 镜像参数。新入口使用 CM5 的 SoC、PMIC 和板载存储定义。沿用 CM5 内核和 BSP 包命名空间。

底板差异包括 USB0 Host、USB1 关闭、PCIe1 使用 COMBPHY1、双 GMAC PHY 中断、SD 卡 high-speed、I2C5 M3、UART4 M1 和 PWM 风扇。两个 PCIe 控制器共用 GPIO4_A1 使能的供电节点。原版 LCD、USB1 供电和 I2C2 M0 分别释放 GPIO0_C6、GPIO0_C7 和 GPIO0_C0，供 GMAC0 IRQ、GMAC1 IRQ 和 PCIe1 PERST#。新入口不引入原版屏幕和三摄层。A1 受保护文件、原 CM5 DTS 及底板覆盖文件保持原样。

## 流程

```mermaid
flowchart TD
  A[选择 CM5 底板参数] --> B{CM5_CARRIER}
  B -->|base-v1 或省略| C[选择原版 DTB]
  B -->|newbeepi-a7| D[选择 A7 DTB 和镜像后缀]
  B -->|无效值| E[报错退出并修正参数]
  C --> F[CM5 构建安装所选 DTB]
  D --> F
  F -->|构建失败| G[检查补丁与构建日志后重试]
  F -->|构建成功| H[核对 DTB 及镜像启动路径]
  H --> I[用户烧录后验证启动和外设]
  I -->|启动或外设失败| J[收集串口日志并恢复原版启动介质]
```

## 安全与失败分支

底板选项校验失败时终止构建，修改参数后可重试。设备树编译错误需修正对应节点和引用，再重新构建。实板验收先核对目标介质与 USB VBUS 方向，再逐项测试外设。若启动或外设验证失败，保留串口记录和对应 DTB，由操作者选择原版启动介质恢复。新底板首版按参考配置固定 USB0 Host，Type-C 其他角色及 DP Alt Mode 留待验证。原版的 PCIe1 overlay 只用于原版底板，A7 已在基础 DTB 中配置 PCIe1。

## 测试报告

| 类型 | 命令/检查 | 结果 | 证据 |
| --- | --- | --- | --- |
| static | `bash -n config/boards/dshanpi-a1-cm5.csc`、政策检查与 A1/CM5 source gate | PASS | A1 受保护文件和原板型入口通过检查 |
| configuration | `CONFIG_DEFS_ONLY=yes ./compile.sh config-dump BOARD=dshanpi-a1-cm5 BRANCH=vendor RELEASE=noble BUILD_DESKTOP=no BUILD_MINIMAL=no PREFER_DOCKER=no CM5_CARRIER=newbeepi-a7`；另测 `base-v1` 和无效值 | PASS | 两种底板选中预期 DTB 和镜像后缀，无效值退出。在临时目录执行 U-Boot hook 确认内嵌 DTB 和早期路径 |
| build | 原版及 A7 DTS 使用 vendor 6.1.115 源码的头文件和 DTSI，通过 `cpp`、`dtc -@` 实际编译，使用 `fdtget` 检查节点 | PASS | `output/bsp-0004/` 保存 DTB、预处理源及警告。A7 DTB SHA256 为 `b29ff5df2a7ac18437596353e369d5465532bac63641d3315c74f63fde03c3e7`。供应商树存在非致命警告 |
| image | 完整 ArmbianOS DEB 与镜像构建 | NOT-RUN | 待在具备 sudo 和足够空间的构建主机执行 |
| hardware | 串口、存储、风扇、USB、双网口、PCIe、40P | NOT-RUN | 待生成镜像、烧录及上板 |

## 未完成项

使用原版镜像的构建参数追加 `CM5_CARRIER=newbeepi-a7 REVISION=25.11.0-trunk+a7.1` 组装开发镜像。验证新 DTB 同时进入 DTB 包与镜像、核对启动文件实际指向、记录镜像与配套 headers。上板后验证启动和接口，尤其是 USB VBUS、SD 电压切换、PCIe 枚举和双网口对应关系。

## 交付影响

变更限于 ArmBianOS CM5 适配分支。正式 APT、Release、跨仓 profile 和自动升级尚未验证，当前变更用于本地构建和板级验证。

---
record_id: CR-2026-12-03-linux618-feasibility
date: 2026-12-03
repository: armbianos
requirements:
  - REQ-CM5-RT618-002
---
# RK3576 Linux 6.18 实时与虚拟化可行性评估

## 需求与范围

用户要求进一步评估 Linux 6.18、Xenomai 4 和 Jailhouse 的可行性，并明确不关心
NPU 驱动及 AI 算法执行。本轮将这两项从目标与验收范围排除，保留先分别验证两套
功能、再评估同时运行的方向。更新既有迁移文档，增加固定源码下的设备树编译试验
及主机接口审查证据。正式板级实现、原始参考 DTS 和已有构建产物不作修改。

## 业务逻辑

以 EVL 6.18.65 固定提交 `666329d71c1157faacd86ca5b41f7937c10136f8` 为源码，
在独立目录对 A7 参考 DTS 做两组试验。试验 A 仅删除 NPU include 和两个功能覆盖；
试验 B 在 A 上缩减尚无目标标签的 PWM/视频描述及风扇引用，以检查其余组合是否能
编译为 DTB。两组结果分别记录，诊断 DTB 不交付烧录。PMIC 电源定义保留。
结合 EVL 既有架构支持、Jailhouse/GICv2 实现和本地 U-Boot 启动路径，将工程可行性
与构建、实板及业务指标验收分开。缺少 EL2 等实板条件时优先验证，避免扩大无依据实现。

## 流程

```mermaid
flowchart TD
    A[确认 NPU 和 AI 排除范围] --> B[固定官方源码并运行政策门禁]
    B --> C[试验 A 仅去 NPU 引用]
    C --> D{DTC 通过}
    D -->|否| E[记录四个缺失标签及日志]
    E --> F[试验 B 缩减 PWM 风扇和视频诊断内容]
    D -->|是| G[保存编译证据]
    F --> H{DTC 通过}
    H -->|否| I[保留失败项并进一步定位]
    H -->|是| G
    G --> J[审查 EVL 主机接口 引导链和资源条件]
    J --> K[形成有条件可行结论和下一阶段验收项]
    K --> L[更新文档 证据 阅读副本并运行记录检查]
```

## 安全与失败分支

本轮不修改运行中的板卡、板型配置、内核补丁或原 A1 受保护文件，不自动烧录或发布。
HTTP 原始文件接口出现 429 后，改用官方 Git 的稀疏 checkout 取得同一精确提交所需
文件；所有临时数据存放在 /tmp 或 output 忽略目录。
试验 A 的编译失败保留为真实结果；试验 B 的通过限定为结构诊断。删除风扇相关描述
仅用于离线试验，上板前须恢复适配后的风扇控制或落实经验证的散热方案。
未凭编译结果判断 GPIO、电压、内存布局或实板启动成功。若模块符号、EL2、PSCI 或
资源隔离未通过，修复对应来源并重新验证，硬件失败保留日志和回退介质。

## 测试报告

| 类型 | 命令/检查 | 结果 | 证据 |
| --- | --- | --- | --- |
| static | `python3 tools/check-delivery-policy.py`、A1/CM5 source gate | PASS | 本轮评估前输出，基线与受保护路径通过 |
| build-dtb | 试验 A：去 NPU 后使用固定源码的 include 执行 `cpp`、`dtc -@` | FAIL | CPP 退出 0，DTC 退出 1，缺失两个 PWM 和两个视频标签；`output/research-linux618-feasibility-20261203/a7-no-npu.dtc.log` |
| build-dtb | 试验 B：缩减 PWM、风扇和视频描述后重复 `cpp`、`dtc -@` | PASS | DTC 退出 0，五条 GPIO 告警；DTB SHA256 `7410523c03359ac33ac2cea6d7525b4a6a853736606426dd96ea724d2b88246e` |
| static-dtb | `fdtget` 检查双 GMAC、SD/eMMC、UART0 的节点与状态 | PASS | 诊断 DTB 中所查节点为 okay；节点路径在证据 JSON 中 |
| static | 审查定义文件符号导出、GICv2 示例、本地缓存 U-Boot 配置与代码 | PASS | 发现主机接口配套核对项；EL2/PSCI 实际运行未测；源码摘要及限制在证据 JSON 中 |
| documentation | 用 `patch --batch --output` 重放两步诊断变换，对比原编译输入，核对 Bash 片段 | PASS | 两步均精确重放，原始参考文件哈希保持不变；五段 Bash 片段语法检查，报告与文档提交一致 |
| delivery | 更新阅读副本并执行 `cmp` 和 SHA256 检查 | PASS | 维护源与工作区 docs 副本一致，文档 SHA256 为 `4d4e85ff43693274a6f2204f6201a234e48c79edf1a14e9ba38820f43aacf9a6` |
| static | 政策、记录门禁、source gate、`git diff --check` 及新证据补丁空白检查 | PASS | 政策与源码门禁通过，5 份记录通过，新增补丁使用零上下文并通过独立空白检查 |
| build | 完整 6.18 内核、headers、镜像、libevl 和 Jailhouse 管理模块 | NOT-RUN | 当前仅做局部源码和设备树编译评估 |
| hardware | 启动、温控、目标时延、EL2/PSCI、cell、DMA 隔离和同时运行 | NOT-RUN | 需在匹配硬件和构建产物上实施 |

## 未完成项

本轮补丁重放、阅读副本同步和最终静态门禁已完成。后续建立 6.18 板级构建定义，解决 PWM/散热与
主机符号依赖，完成软件包、匹配 headers 和镜像验证。实板确认 EL2、PSCI、CPU
拓扑与内存布局，分别验收 EVL 和 Jailhouse。业务 I/O、周期和允许抖动待确定；
NPU 驱动和 AI 算法验收已从范围排除，不列为待完成任务。

## 交付影响

新增可行性证据、两组离线诊断变换及 G14 记录，更新原迁移说明和工作区阅读副本。
无四板运行代码变更；原 A1 与 CM5 包命名空间保持原样。尚无新的内核包、APT 或
Release，诊断 DTB 不作为可交付镜像内容。政策文件未改，后续实现仍按三仓职责推进。

本轮可行性证据 JSON 的 SHA256 为
`9b5ed068eba435799640530248b7a1f3facd139c17d7139a9a73ec284b1b8392`。

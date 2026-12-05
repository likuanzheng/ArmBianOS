---
record_id: CR-2026-12-04-linux618-prehardware-plan
date: 2026-12-04
repository: armbianos
requirements:
  - REQ-CM5-RT618-007
---
# 自有 6.18 内核的硬件前候选镜像计划

## 需求与范围

用户已切换自有内核开发分支，要求制定硬件到来前形成一版自有 6.18 内核固件镜像的
工作计划。本轮检查现状并创建 PREHW-01 计划，补充迁移索引、开发交接及小型证据，
同步用户指定的工作区 docs 阅读副本。适用于 CM5/RK3576 与 NewBeePi A7、Noble CLI。
保持先分别验证 EVL/Jailhouse 的路线，NPU 和 AI 不进入验收。

## 业务逻辑

以用户 fork 中固定的 6.18.66 提交作为来源，按 M0–M6 拆分来源冻结、板级移植、构建
接入、内核及 headers、精确系统包集、镜像检查和归档。硬件到货后的 H1 单独验收。
当前开发分支已经由用户建立 origin 跟踪关系，本轮只读验证远端和 HTTP Makefile。
Armbian 尚未实现 mainline618，计划将串口/BOOTDIR、PWM/温控、默认 vendor 扩展、BSP
服务/profile 和 vendor 专用镜像检查列入实际实施项。
首版携带 dspi-config、签名源/公钥和精确版本元包，明确外部包输入当前缺失。
正式板级输入按 G13 归 ArmBianOS，发行包集归 dshanpi-build，用户交互归 dspi-config。

## 流程

```mermaid
flowchart TD
    A[接收硬件前镜像计划需求] --> B[读取政策及现有迁移证据]
    B --> C[只读核对内核分支 自有远端 HTTP 与构建源码]
    C --> D[登记实际缺口和首版范围]
    D --> E[定义 M0 至 M6 与 H1 的依赖和验收]
    E --> F{计划与源码及政策一致}
    F -->|否| G[修正阶段 条件或技术表述]
    G --> E
    F -->|是| H[检查文档和证据 同步阅读副本]
    H --> I[交付计划 后续按里程碑实施]
```

## 安全与失败分支

本轮仅制定计划，不执行内核修改、构建、push、APT 或 Release。现有未提交文件保留，
后续开始隔离分支前先审查和固定所需输入；来源和构建缓存分开管理。
自有来源不可取回时恢复精确来源后重试，实际构建来源和包哈希进入候选清单。
PWM/温控、供电或串口的资料和驱动缺口先闭环，删减诊断 DTB 继续用于定位问题。
包、headers、元包或镜像检查失败时修复所属输入，递增版本并重建受影响产物。
没有设备时软件检查可完成，启动、EL2/PSCI、硬件功能与实时能力继续记录为 NOT-RUN。
计划修改适用范围为 CM5/A7 文档，四板可执行代码和原 A1 受保护路径均未改变。

## 测试报告

| 类型 | 命令/检查 | 结果 | 证据 |
| --- | --- | --- | --- |
| source | 内核 `git branch -vv`、`git status`、`git ls-remote --heads origin` 与 HTTP Makefile 对照 | PASS | work/cm5-a7-618 跟踪 origin 同名分支且干净；两端为 `2c7bb1d0212c23234a9f85123eb7a36eecc76776`；HTTP Makefile 与本地 SHA-256 一致 |
| source-review | CM5/家族配置、串口默认值、扩展/服务、profile、包安装入口和镜像检查脚本 | PASS | 计划第 2/5 节列出已确认缺口，所查源码摘要保存在 readiness JSON |
| static | `python3 tools/check-delivery-policy.py` 与 A1/CM5 source gate | PASS | 写入前政策、受保护 A1 路径、CM5 隔离与语法通过 |
| documentation | 提取 Bash 块执行 `bash -n`，检查围栏、相对链接、JSON 与源码一致性；按 design-doc-review 核对事实/计划/验收及失败路径 | PASS | 计划 5 个完整围栏/3 个 Bash 块、迁移文档 19/15、交接 1/1、记录 1/0 通过；链接和空白通过；证据与实际源码摘要/引用一致；M2–M3 构建与 M4 后的 M5 命令分开，未形成循环依赖 |
| delivery | 同步两份指定阅读副本、回读标题/第 16 节、逐字节比较与 SHA-256 | PASS | 计划 SHA-256 `2f73c9314071165c86f52cb2e2246fe098acaf8fdb523758acfcdfd096c530ac`；迁移文档 `f80d86b32058cd8046bb1908865b1b1c861448c499be1fb6521bfea90e68e2eb`；两份副本与维护源逐字节一致 |
| static | `python3 tools/check-delivery-policy.py`、CM5 source gate、`python3 tools/check-change-record.py` 和 `git diff --check` | PASS | 政策、受保护 A1 路径、CM5 隔离、语法与 Git 空白通过；10 份 G14 记录通过；另行检查未跟踪文档空白 |
| implementation/build | M0 剩余冻结项及 M1–M6、6.18 内核/headers/镜像 | NOT-RUN | 本轮交付为计划，构建路线与包输入仍需实施 |
| hardware | H1 基础启动、温控、外设、EL2/PSCI，后续 EVL/Jailhouse | NOT-RUN | 用户已确认目前没有设备 |

维护计划为 `docs/rk3576-linux618-prehardware-plan.md`，来源检查为
`docs/evidence/rk3576-linux618-prehardware-readiness-2026-12-04.json`。
证据 JSON SHA-256 为 `2cfe4366088edab5b83a30a33b5783ac98bbe982f5d7a947189edad8e19a1678`。

## 未完成项

M0 需固定现有源码修改、引导链和实际 revision；
M1–M6 需实现和验证板级输入、构建路线、软件包/headers 与内部候选镜像。
外部 dshanpi-build/dspi-config 来源及候选客户端/元包当前尚未准备，列为 M4 的前置工作。
实板能力在 H1 验收，之后再执行 EVL/Jailhouse 独立适配及组合评估。

## 交付影响

只新增计划与小型证据，更新迁移索引和交接文档。公共政策、产品代码、原 A1 基线、
CM5 包命名空间及已发布历史保持原样；本轮没有新 DEB、APT、镜像或公开 Release。
自有内核工作树未修改，未提交代理配置、凭据或生成的构建输出。

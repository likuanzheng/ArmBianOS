---
record_id: CR-2026-12-03-kernel-repository-plan
date: 2026-12-03
repository: armbianos
requirements:
  - REQ-CM5-RT618-004
---
# 自有内核仓库组织与分阶段替换说明

## 需求与范围

用户要求说明替换 Linux 6.18 时如何组织自己的内核仓库并逐步替换。
延续已确认的普通 6.18/EVL 来源、先分别验证 Xenomai 4 与 Jailhouse、排除 NPU/AI、
当前无设备等条件。本轮更新迁移文档第 14 节及工作区阅读副本，保留命令和阶段判据。
不创建远端、不执行 clone/push、不切换当前分支或修改板级构建实现。

## 业务逻辑

按 G13 保留 ArmBianOS 中板级源码、配置及补丁的正式归属。自有内核仓库保存完整
stable/EVL 历史、不可变来源 tag 和短期开发分支，开发结果导出回正式补丁层。
构建以自有仓库的精确基线提交加 ArmBianOS 输入形成可复现产物，避免 DTS 或驱动
修复在来源仓库和补丁层重复应用。内核、DTB、modules、headers 和后续可选组件按
精确版本配套，普通 6.18、EVL、Jailhouse 分阶段验证并保留旧基线。

## 流程

```mermaid
flowchart TD
    A[读取当前政策和构建源码] --> B[确定自有内核仓库与板级输入职责]
    B --> C[描述 remote 来源 tag 与短期开发分支]
    C --> D[描述补丁回收和 Armbian 接入]
    D --> E[定义软件 实板和发行阶段判据]
    E --> F{文档命令与源码依据一致}
    F -->|否| G[修正文档和参数说明后重查]
    G --> F
    F -->|是| H[同步阅读副本并检查内容和门禁]
    H --> I[交付说明 后续按已定义阶段实施]
```

## 安全与失败分支

所有源码导入、分支、tag、push 和构建命令均为操作说明，本轮不执行这些变更。
首次命令遇已有目录或引用时先读现状；固定提交不可取回时停止并恢复来源，不用移动
历史 tag 解决。EVL 更新采用新快照，旧包使用的历史保持可追溯。
说明当前 A7 未提交文件不会自动进入新 worktree。源码补丁、原生 DTS 导入和已包含
在自有仓库中的改动避免重复；构建失败按来源、配置和补丁逐层恢复。
没有设备时软件候选可归档，实板测试明确保留为未执行；首次替换使用独立测试介质。

## 测试报告

| 类型 | 命令/检查 | 结果 | 证据 |
| --- | --- | --- | --- |
| static | `python3 tools/check-delivery-policy.py` 与 A1/CM5 source gate | PASS | 本轮写入前工具输出，政策及受保护路径通过 |
| source-review | 核对配置 Hook、内核 Git 引用、HTTP Makefile 读取和 DTS 导入机制 | PASS | 文档第 14 节列出本地源码入口与限制 |
| documentation | 逐个提取 Markdown 围栏，对 Bash 内容执行 `bash -n`；核对路径、固定提交及政策边界 | PASS | 迁移文档 15 个完整围栏、11 个 Bash 块通过；本记录 1 个围栏通过；两文件无尾随空白；固定提交与已有 source-audit/feasibility JSON 一致；源码入口存在，拟新增路线尚未实现 |
| delivery | `cmp -- docs/rk3576-linux618-xenomai4-jailhouse.md /home/lk/10-DShanPi/docs/rk3576-linux618-xenomai4-jailhouse.md`，并执行 `sha256sum`、回读第 14 节 | PASS | 阅读副本与仓库文档逐字节一致；两者 SHA-256 均为 `59d4e2ba0b23f607f7143d175350e748a5a812376cc68c528dfdaa80c35d277d` |
| static | `python3 tools/check-delivery-policy.py`、`bash .agents/skills/guard-dshanpi-a1-cm5/scripts/a1_cm5_gate.sh source "$PWD"`、`python3 tools/check-change-record.py`、`git diff --check` | PASS | 政策、受保护 A1 路径、CM5 隔离及语法通过；7 份变更记录通过；Git 空白检查通过，另行检查本轮未跟踪文档空白 |
| repository-operation | 建立自有远端、导入完整内核、创建 tag 和 push | NOT-RUN | 本轮仅交付操作说明，自有仓库 URL 尚未设置 |
| build | 6.18 构建目标、软件包、headers 与镜像 | NOT-RUN | 需按文档后续实现接入 |
| hardware | EL2/PSCI、基础启动、实时和 Jailhouse 验证 | NOT-RUN | 用户已确认目前无设备 |

## 未完成项

实际自有仓库地址、来源导入、6.18 板级层及构建 Hook 尚待实施，原有 6.1 分支继续保留。
本轮文档核对不等同于执行其中的 clone、tag、push 或构建命令。
配置、补丁和包验证后等待设备进行实板验收，
之后再验证 APT 升级及回滚。NPU 和 AI 不进入后续任务的完成条件。

## 交付影响

仅更新迁移操作说明并新增 G14 记录。公共政策、三仓职责、四板可执行代码、原 A1
受保护基线及 CM5 包命名空间不变。本轮无新 DEB、APT 或 Release，也没有远端写入。
源码结构和命令示意供后续实施使用，不将尚未实现的 6.18 路线表示为现有能力。

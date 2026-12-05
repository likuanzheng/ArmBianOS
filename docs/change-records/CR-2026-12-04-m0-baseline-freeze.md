---
record_id: CR-2026-12-04-m0-baseline-freeze
date: 2026-12-04
repository: armbianos
requirements:
  - REQ-CM5-RT618-009
---
# M0 输入冻结与 Git 可追踪性

## 需求与范围

用户授权执行 M0，并要求提醒 Git 无法跟踪的改动。本轮审查、验证并保存原有 A7 源码，
固定自有 Linux 6.18、引导链、主机工具和候选版本，维护输入清单与状态入口。
把仓库外必要参考资料和状态文档维护源纳入 ArmBianOS；缓存、个人配置和构建产物
分别登记来源/哈希及保存位置。范围止于 M0，不实施 6.18 板级移植或镜像构建。

## 业务逻辑

以代码、工具和证据分开的本地提交保存工作；原 A7 vendor 实现先重新验证，再进入
后续 6.18 实现分支。输入锁定完整 kernel/U-Boot/rkbin commit、固件哈希、实际工具链
包版本和二进制摘要，选择与已用包版本排序一致的候选 revision。
区分未提交源码、仓库外文件、被忽略的派生内容和 `.git/config` 等本地配置，采取纳入
源码、保存维护源、从锁定来源重建或制品归档的不同方式，不将缓存改动作为正式输入。
现有构建框架的锁定消费属于 M2，本轮保存并验证 M0 输入契约。

## 流程

```mermaid
flowchart TD
    A[读取政策 计划和真实工作树] --> B[分类源码 仓库外输入 缓存和本机状态]
    B --> C[提醒无法随源码提交保存的内容]
    C --> D[复验 A7 DTS Hook 及缓存改动来源]
    D --> E{源码和来源验证通过}
    E -->|否| F[保留现状 定位差异后复验]
    F --> D
    E -->|是| G[分开提交源码 工具 资料和证据]
    G --> H[固定来源 工具链 revision 和产物清单]
    H --> I{锁定和归档检查通过}
    I -->|否| J[补齐来源或恢复输入后重试]
    J --> H
    I -->|是| K[建立实现分支 更新 M0 状态和下一步]
```

## 安全与失败分支

保留原 A1 保护路径、默认 CM5/vendor 行为、现有历史包和镜像。只暂存明确审查的文件，
每次提交前执行 hygiene 和空白检查；不执行全量 git add，不推送远端。
原始资料按不可变来源保存，参考 DTS 的适配另行形成补丁；个人凭据、代理配置和
机器状态不进入 Git。根目录状态保留同步副本，版本维护源进入 ArmBianOS。
缓存源码的本地修改逐项对照仓库补丁和导入规则，缺少对应来源时停止将该缓存当作
可重建输入。依赖移动分支的旧框架配置在 M2 接入时改为消费锁定，M0 不宣称新路线已生效。
软件和实板结果分别记录，无设备时构建与运行项目保持明确状态。

## 测试报告

| 类型 | 命令/检查 | 结果 | 证据 |
| --- | --- | --- | --- |
| static | `python3 tools/check-delivery-policy.py` 与 CM5 source gate | PASS | 开始前原 A1、CM5 隔离、语法和政策通过 |
| source-review | A7 board diff、DTS/DTSI、工具脚本及 Git ignore 范围 | PASS | 源码仅改变 A7 入口；记录缓存/输出/userpatches、根目录及本机配置的 Git 边界 |
| software | CPP/DTC 重编 A7 vendor DTB、两种 carrier 与临时 U-Boot Hook、无效 carrier、采集器日志分类 | PASS | DTB SHA-256 为 `b29ff5df2a7ac18437596353e369d5465532bac63641d3315c74f63fde03c3e7`；两种路径、拒绝分支及六类日志测试通过 |
| source-replay | U-Boot rkcommon/CM5 DTS 补丁重放、25 个 DTS 与 30 个 defconfig 导入对比 | PASS | 缓存中对应源码差异均可由仓库输入复现；不保留缓存私改为正式输入 |
| source | kernel/U-Boot/rkbin 公开 refs、rkbin 固件与提交内容对照 | PASS | 精确来源提交可查询，三份固件及 rkbin 工具与来源提交字节一致 |
| artifact | 旧 A7 镜像和 a7.1 DEB 重算 SHA-256、产物归档核对 | NOT-RUN | 检查进行中，完成后回填 |
| baseline | 工具链实际选择、包版本、revision 排序、输入锁与 Git 维护源核对 | NOT-RUN | 固定文件完成后执行 |
| static | G14、source gate、hygiene、文档/JSON/链接/语法及空白检查 | NOT-RUN | 提交前执行并回填 |
| build/hardware | 6.18 内核/headers/镜像、实板与 EVL/Jailhouse | NOT-RUN | 本轮止于 M0，后续按计划推进，当前无设备 |

## 未完成项

M0 冻结清单、产物归档、状态同步与本地提交检查完成后回填结果。
M1–M6 实现/构建和 H1 实板测试后续执行。根目录镜像与 DEB 归档不由源码 Git 保存，
本机包环境与 Git 配置按锁定/交接说明重建；公共备份或发行状态单独记录。

## 交付影响

固定 CM5/A7 本地基线并准备后续实现分支，增加小型来源清单、不可变参考资料和
状态维护源；原 A1、其他板型可执行代码和历史产物不变。
不改变共享交付政策，不生成新内核包，不进行 APT 或 Release，不提交个人凭据。

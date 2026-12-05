---
record_id: CR-2026-12-03-armbian-workflow-doc
date: 2026-12-03
repository: armbianos
requirements:
  - REQ-ARMBIAN-DOC-001
---
# ArmBianOS 工程工作逻辑文档

## 需求与范围

按用户要求，在工作区 `/home/lk/10-DShanPi/docs/` 创建工程工作逻辑说明，
覆盖结构、配置加载、构建与缓存、内核和系统组件替换入口、失败恢复及验证范围。
仓库维护源为 `docs/armbian-project-workflow.md`，工作区阅读副本与维护源同步。
本轮仅新增文档和记录；既有 A7 板文件及未跟踪 DTS/DTSI、适配记录保留原样。

## 业务逻辑

以 HEAD `5a8a000b98b6783a3fc6dabf9ce9d2845395c779` 和当前未提交的 A7 适配为
源码依据，按入口、配置、制品、rootfs、镜像及交付顺序描述工作逻辑。
构建示例使用无 GUI 的 A7 参数，示例版本复用条件及升版要求在正文说明。
仓库维护副本供版本管理，工作区副本用于用户指定目录阅读，复制后核对字节及哈希。
文档区分源码事实、操作说明和未执行验证。阅读副本位于工作区外层，跨服务器交接需
从仓库维护副本重新生成，避免依赖个人主目录中的唯一文档。

## 流程

```mermaid
flowchart TD
    A[用户请求记录工程逻辑] --> B[读取政策 技能和现有文档]
    B --> C{源码门禁通过}
    C -->|否| D[报告具体失败并保留现场]
    C -->|是| E[核对源码并编写仓库维护副本]
    E --> F[检查路径 Shell 示例和文档结构]
    F --> G{检查通过}
    G -->|否| H[修正文档并重跑检查]
    H --> F
    G -->|是| I[按文件系统权限复制到指定 docs 目录]
    I --> J{写入和字节校验成功}
    J -->|否| K[保留维护副本并处理路径或权限后重试]
    K --> I
    J -->|是| L[回读文档 运行政策和记录检查 汇报路径]
```

## 安全与失败分支

本轮不启动构建、修改内核或板级源码、不烧录设备、不暂存提交或发布。
目标文件已存在且内容不同时，先核对既有内容再更新；复制中断时用完整维护副本恢复，
通过字节比较后确认成功。工作区阅读副本在当前仓库可写根之外，写入按执行环境的
权限流程处理；维护副本和静态验证先在仓库内完成。源码依据不明确的替换能力保留为
待验证项。文档涉及四板共享配置时说明评估范围，原 A1 基线及 CM5 命名保持不变。

## 测试报告

| 类型 | 命令/检查 | 结果 | 证据 |
| --- | --- | --- | --- |
| static | `python3 tools/check-delivery-policy.py` | PASS | 本轮写入前工具输出，政策接入通过 |
| static | `bash .agents/skills/guard-dshanpi-a1-cm5/scripts/a1_cm5_gate.sh source "$PWD"` | PASS | 本轮写入前工具输出，原 A1 四路径和 CM5 隔离通过 |
| documentation | 对照板型、家族、配置、打包、rootfs 和扩展源码 | PASS | 正文第 12 节给出可定位源码路径 |
| static | 检查 Markdown 围栏配对、20 个阅读入口及配置路径存在性，提取 Bash 代码块后逐块 `bash -n` | PASS | 7 个围栏块配对，其中 3 个 Bash 块语法通过，20 个源码路径存在；本轮工具输出 |
| delivery | `cmp docs/armbian-project-workflow.md /home/lk/10-DShanPi/docs/armbian-project-workflow.md`；回读指定目录文件并计算 SHA256 | PASS | 两份内容一致，SHA256 均为 `075c7e2fab006560cdcf5e21e0e7ff13ac66d35ef00e4057f0c0071c0e589b39` |
| static | `python3 tools/check-delivery-policy.py`、source gate、`python3 tools/check-change-record.py`、`git diff --check` 复跑 | PASS | 本轮工具输出；source gate 全部通过，记录门禁共 3 份记录通过，另检查新文件末尾换行和行尾空白 |
| build | 编译命令、DEB 与镜像构建 | NOT-RUN | 本轮为文档交付，构建实例需另行记录 |
| hardware | 启动、外设、升级后重启和回滚 | NOT-RUN | 本轮无实板操作 |

## 未完成项

本轮文档编写、阅读副本落盘及静态检查已完成。自有内核来源、目标版本、组件替换
方案尚未指定，相关编译、匹配 headers、镜像和实板验收按后续实现任务执行。
现有 A7 完整镜像、APT 和 Release 的状态继续由原适配任务追踪。

## 交付影响

新增工程说明及 G14 记录，用户指定目录增加阅读副本。四板可执行源码、软件包内容、
构建参数默认值及发布状态均不变。本轮未修改三仓公共政策，无跨仓政策同步。
维护源和记录尚未暂存或提交，后续可与本轮文档变更一起审查提交。

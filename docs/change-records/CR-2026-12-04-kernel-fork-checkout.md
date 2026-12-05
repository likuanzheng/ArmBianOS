---
record_id: CR-2026-12-04-kernel-fork-checkout
date: 2026-12-04
repository: armbianos
requirements:
  - REQ-CM5-RT618-005
---
# 自有内核仓库下载与改动跟踪

## 需求与范围

用户克隆 `https://github.com/likuanzheng/linux-6.18.git` 时出现 GnuTLS 握手中断，
随后明确要求下载自己的 kernel 仓库并跟踪改动。本轮诊断网络，准备独立内核 checkout，
将自有 fork 保持为 origin，将官方 stable 作为 upstream，并建立普通 6.18 开发分支。
保留现有 ArmBianOS 工作树和 6.1 板级输入，不开始内核移植、构建或远端发布。
随后用户转入 fork 与源码快照建仓的方案比较，补充说明完整 Git 历史的维护价值。
自有 fork 克隆已完成；分支初始化命令中断，尚未执行的步骤如实保留。

## 业务逻辑

先核对 GitHub 仓库身份和实际分支，再决定 checkout，不能根据仓库名推断内核版本。
本轮 API 证实 fork 来源为 gregkh/linux，远端仅有 master，提交为
`fe6ff8d5d675c01793b9f051d16055dd4aa75244`；该提交 Makefile 为 7.4.0-rc5。
官方 linux-6.18.y 指向 `2c7bb1d0212c23234a9f85123eb7a36eecc76776`。
TLS 中断也可在 OpenSSL curl 复现；显式 HTTP 代理曾成功获取 fork 引用，但连接有间歇性失败。
kernel.org 官方分支可正常查询，不以关闭证书验证解决网络问题。

本地以用户 fork 为 origin 获取源码及历史，复用已有内核对象时使用公共 Git 对象目录，
通过 dissociate 解除缓存依赖。随后只读获取官方 6.18 分支，在独立本地分支开发，
使用 Git status、diff 和 log 记录改动；origin/master 保持 fork 原始状态。
修改仍按 G13 回收到 ArmBianOS 的正式板级输入，Git 配置和缓存不进入源码提交。

## 流程

```mermaid
flowchart TD
    A[读取政策并检查目标目录] --> B[查询 fork 身份 分支和网络路径]
    B --> C{目录是否已有用户工作}
    C -->|是| D[读取现状 保留文件后确定恢复方式]
    C -->|否| E[从自有 origin 克隆并保留完整历史]
    E --> F{克隆是否成功}
    F -->|否| G[保留已有有效对象 修复网络后重试]
    G --> E
    F -->|是| H[添加官方 upstream 并获取 6.18 分支]
    H --> I[核对提交与 Makefile 建立独立开发分支]
    I --> J{版本 工作树和对象依赖检查通过}
    J -->|否| K[保留现场 定位引用或对象问题]
    J -->|是| L[记录复现命令和未执行项目]
```

## 安全与失败分支

对已存在的目录先读状态，不删除或覆盖用户修改；TLS 失败不使用 sslVerify=false，
不把增加 postBuffer 当作握手修复。代理参数限于本次命令或新 checkout 的本地配置，
不改用户全局 Git 设置。不同 TLS 实现出现同类错误时，将代理/网络路径列为排查方向，
不将其直接认定为 Git 或 GnuTLS 安装损坏。
6.18 分支缺失时从官方 upstream 获取，不将 fork/master 改名后当作 6.18。
缓存只用于减少传输，独立性必须确认 alternates 已解除；失败时保留可恢复状态。
创建本地开发分支不等于远端已经存在对应分支，不执行自动 push。

## 测试报告

| 类型 | 命令/检查 | 结果 | 证据 |
| --- | --- | --- | --- |
| static | `python3 tools/check-delivery-policy.py` 和 A1/CM5 source gate | PASS | 政策、原 A1 受保护路径、CM5 隔离与语法通过 |
| network-diagnostic | Git HTTP/1.1 直连、HTTP 代理、SOCKS 代理与 OpenSSL curl 对照 | PASS | 原 TLS 错误已复现；HTTP 代理可完成引用查询，后续有间歇性中断；kernel.org 直连与代理均返回相同 6.18 提交 |
| source-review | GitHub 仓库/分支 API、`git ls-remote --symref`、缓存中精确提交的 Makefile | PASS | fork 身份、只有 master、7.4.0-rc5 与官方 6.18 分支提交如业务逻辑所列 |
| repository-operation | 从自有 fork clone，`git remote -v`、`git branch -vv`、`git rev-parse --is-shallow-repository` 与 alternates 检查 | PASS | `/home/lk/10-DShanPi/linux-6.18` 的 origin 为用户 fork，master 与 origin/master 为上述提交；非浅克隆，alternates 不存在，保留 no-checkout 状态 |
| repository-operation | 获取 upstream、检出 6.18 并创建开发分支 | NOT-RUN | 命令中断后只读回查：尚无 upstream、6.18 来源和开发分支；当前目录只有 Git 数据，尚未检出源码文件 |
| repository-integrity | 在独立内核目录执行 `git fsck --connectivity-only --no-dangling` | PASS | 退出码 0，无缺失对象错误；独立对象库无 alternates，非浅克隆 |
| static | 提取文档 Bash 块执行 `bash -n`，检查围栏、`python3 tools/check-change-record.py`、政策门禁及 `git diff --check` | PASS | 迁移文档 18 个完整围栏、14 个 Bash 块通过；本记录 1 个围栏通过；8 份变更记录通过；政策与空白检查通过，另行检查未跟踪文档无尾随空白 |
| delivery | 同步指定阅读副本，执行 `cmp`、`sha256sum` 并回读第 15 节 | PASS | 两份迁移文档逐字节一致，SHA-256 为 `a4a994b45c721a14b342b77dda1e2c50d5a1a9e629868346c1e3f5448224ec3c`；阅读副本为 `/home/lk/10-DShanPi/docs/rk3576-linux618-xenomai4-jailhouse.md` |
| remote-write | 将新的 6.18 或开发分支推送到自有 fork | NOT-RUN | 本轮不执行远端写入 |
| build | 6.18 内核、headers、DEB、镜像和可选组件 | NOT-RUN | 本轮只准备源码和跟踪方式 |
| hardware | 启动、EL2/PSCI、EVL 和 Jailhouse | NOT-RUN | 用户已确认无设备；NPU 与 AI 不在验收范围 |

## 未完成项

自有 fork 的来源引用与对象已下载，后续添加 upstream、获取正确的 6.18、检出源码并建立
开发分支；自有 fork 的远端 6.18 分支仍需后续显式同步。普通 6.18 板级适配、Armbian 构建接入、
软件包和实板验证按原迁移计划推进。本轮没有新增内核修改或产生任何构建产物。

## 交付影响

变更仅涉及独立内核 checkout、迁移操作说明与本记录；四板可执行代码、公共政策、
原 A1 基线及 CM5 包命名空间不变。没有改动 APT、DEB 或 Release，也没有凭据提交。
源码下载成功只作为后续工作的输入证据，不作为板级适配或硬件能力已通过的结论。

---
record_id: CR-2026-12-04-linux618-development-branch
date: 2026-12-04
repository: armbianos
requirements:
  - REQ-CM5-RT618-006
---
# 获取 Linux 6.18 专用开发分支

## 需求与范围

用户明确要求拉取专用 6.18 分支用于后续开发适配。本轮在已下载的自有 kernel checkout
中完成官方来源获取和开发分支准备，更新迁移文档、指定阅读副本及小型来源证据。
范围为 RK3576 CM5/A7 的后续普通 6.18、EVL 和 Jailhouse 工作准备，不开始板级修改或构建。

## 业务逻辑

保留 `https://github.com/likuanzheng/linux-6.18.git` 为 origin，在独立内核 checkout 中添加
官方 stable 仓库为 upstream，并只获取 `linux-6.18.y`。获取前后核对远端与本地引用一致，
通过 Makefile 确认版本为 6.18.66，完整提交为
`2c7bb1d0212c23234a9f85123eb7a36eecc76776`。
本地 `source/linux-6.18.y` 跟踪官方来源，`work/cm5-a7-618` 作为当前开发分支；
保留 fork/master 原引用，不将 7.4-rc5 当作 6.18。当前开发分支没有额外补丁或提交，
后续使用固定来源哈希查看差异，按 G13 将正式板级输入回收到 ArmBianOS。
设置本地默认 push remote 为 origin、push 模式为 current，但本轮不执行远端写入。
upstream 后续只跟踪 6.18 来源分支，origin 保留获取自有 fork 各分支的 refspec。

## 流程

```mermaid
flowchart TD
    A[读取政策并核对目标工作树] --> B{已有文件或引用冲突}
    B -->|是| C[保留现状并读取差异后确定恢复方式]
    B -->|否| D[保留 origin 并添加官方 upstream]
    D --> E[获取 linux-6.18.y]
    E --> F{获取与版本检查通过}
    F -->|否| G[保留对象和日志 修复网络或来源后重试]
    G --> E
    F -->|是| H[建立来源分支并检出开发分支]
    H --> I[检查文件 追踪关系与对象完整性]
    I --> J{检查通过}
    J -->|否| K[保留现场 定位引用 对象或检出问题]
    J -->|是| L[保存固定提交与证据 同步使用说明]
```

## 安全与失败分支

开始前目标只有独立 `.git`，无源码文件、未提交工作或同名开发分支；来源获取使用
非强制 refspec。版本不为 6.18 时在检出前停止，不重命名其他版本伪装目标版本。
网络失败保留有效对象后重试，不关闭证书验证，不改变全局 Git 配置。
目标目录位于工作区写入范围之外，使用获批的外部写入入口；不删除目标或覆盖已有历史。
本轮没有 push、APT 或发行行为，开发分支的远端副本需后续显式同步。
四板共享代码及原 A1 受保护输入均未修改，后续构建与实板能力保持独立验收。

## 测试报告

| 类型 | 命令/检查 | 结果 | 证据 |
| --- | --- | --- | --- |
| static | `python3 tools/check-delivery-policy.py` 与 A1/CM5 source gate | PASS | 开始前政策、受保护 A1 路径、CM5 隔离与语法通过 |
| source | 官方 `git ls-remote --heads` 与 fetch 后的 `git rev-parse`、Makefile | PASS | 官方、upstream、source 与 HEAD 均为业务逻辑列出的完整提交；Makefile 为 6.18.66 |
| checkout | `git status --porcelain=v1`、`git branch -vv`、`git ls-files`、shallow/alternates 和默认 push 配置检查 | PASS | 91,273 文件检出，工作树干净，非浅克隆，无 alternates；来源分支跟踪正确，origin 保留自有 fork |
| repository-integrity | `git fsck --connectivity-only --no-dangling` | PASS | 获取和检出新来源后检查退出码 0，无缺失对象错误；独立对象库不依赖原缓存 |
| documentation | 提取 Bash 块执行 `bash -n`，检查围栏、JSON 与实际引用及文件的一致性、未跟踪文档空白 | PASS | 迁移文档 19 个完整围栏、15 个 Bash 块通过，本记录 1 个围栏通过；JSON 对照实际 refs、remote/refspec、Makefile SHA-256 和干净工作树通过；文件末尾和空白通过 |
| delivery | 指定阅读副本同步、回读第 15.5 节、`cmp` 和 `sha256sum` | PASS | 两份文档逐字节一致，SHA-256 为 `3c3756cffdb3c2ee362e5afbb6f02f14d09328af74fed69f373035d08331e913`；证据 JSON SHA-256 为 `f992b134ec68b19218143b60a8ab70b12b08fd1b2267a026a0cfb826709159b0` |
| static | `python3 tools/check-delivery-policy.py`、CM5 source gate、`python3 tools/check-change-record.py` 和 `git diff --check` | PASS | 政策、A1 四个受保护路径、CM5 隔离和语法通过；9 份变更记录通过；Git 空白检查通过 |
| remote-write | 远端 6.18 来源及开发分支同步 | NOT-RUN | 本轮范围为拉取和本地开发准备，尚未 push |
| build | 板级适配、6.18 编译、DEB/headers、Armbian 镜像 | NOT-RUN | 本轮未改变构建配置，`mainline618` 与 `evl618` 仍待实现 |
| hardware | 启动、EL2/PSCI、EVL 和 Jailhouse | NOT-RUN | 用户已确认无设备；NPU/AI 持续排除在验收范围外 |

来源和 checkout 证据保存在
`docs/evidence/rk3576-linux618-development-baseline-2026-12-04.json`。

## 未完成项

后续远端分支保存、普通 6.18 板级输入、Armbian 构建接入及软件包/实板验收继续按迁移文档
推进。本地分支可用于开发，尚未形成
可启动 6.18 镜像；EVL 和 Jailhouse 的功能验证没有随源码下载完成。

## 交付影响

独立内核目录完成本地分支与工作树准备；ArmBianOS 只更新迁移文档、小型证据和记录。
四板可执行代码、三仓政策、原 A1 基线、CM5 包命名空间与已发布包均保持原样。
没有新增 DEB、APT 或 Release，未提交个人代理配置、缓存或内核构建输出。

---
record_id: CR-2026-12-06-development-tracking-branch
date: 2026-12-06
repository: armbianos
requirements:
  - REQ-CM5-RT618-013
---
# ArmBianOS 改动跟踪分支

## 需求与范围

用户要求为 ArmBianOS 建立分支跟踪个人改动。本轮从现有保存点建立并切换到
`work/cm5-a7-618`，与独立内核仓库的开发分支同名，记录当前分支和后续工作入口。
不修改适配源码，不开始构建或远端操作。

## 业务逻辑

检查工作树干净且新分支不存在后，从 `bsp/cm5-a7-mainline618` 的
`781e83a974e409fb0bbcd6f4845eba8dcbb24192` 执行 `git switch -c work/cm5-a7-618`。
新分支完整继承现有9个相对main的提交，后续改动在该分支保存。
原实现分支继续保留当时保存点；分支切换与本轮交接提交分别核对。

## 流程

```mermaid
flowchart TD
    A[核对工作树 分支和保存点] --> B{工作树干净且新名称可用}
    B -->|否| C[保留现状 核对已有分支或未提交内容]
    B -->|是| D[建立并切换开发分支]
    D --> E{HEAD和继承提交一致}
    E -->|否| C
    E -->|是| F[保存分支交接和状态]
```

## 安全与失败分支

使用非强制创建，不重命名或覆盖已有分支。切换失败时保留原工作树，核对原因后再处理。
原A1、CM5/vendor和6.18适配源码保持原样；本轮仅提交分支交接文档。
未配置远端上游，不执行push、发布或凭据修改；本地跟踪分支不等于远端备份。

## 测试报告

| 类型 | 命令/检查 | 结果 | 证据 |
| --- | --- | --- | --- |
| static | 政策与CM5 source gate | PASS | 创建前退出0，原A1四保护路径、语法和空白通过 |
| git | `git check-ref-format --branch work/cm5-a7-618` 与 `git switch -c work/cm5-a7-618` | PASS | 名称有效，创建/切换退出0 |
| git | `git rev-list --left-right --count bsp/cm5-a7-mainline618...work/cm5-a7-618`、`git rev-parse` | PASS | 创建后为0/0，两个引用均指向781e83a97；相对main继承9个提交 |
| git | `git status --short --branch` 和 `git branch -vv` | PASS | 创建后工作树干净，当前work/cm5-a7-618，无远端上游 |
| static | G14、hygiene、Git空白和文档链接检查 | PASS | 17份G14、Git index hygiene及cached空白均退出0；6份状态/分支文档链接与空白通过；适配源码相对保存点无差异 |

## 未完成项

远端分支发布未执行。PMIC低压/关断与CPU PVTM/DVFS迁移、M2构建接入及完整镜像/实板
验证继续按现有工作计划执行，分支创建不改变这些任务的完成状态。

## 交付影响

ArmBianOS 后续改动使用work/cm5-a7-618，现有适配和证据全部继承。
独立linux-6.18仓库的同名分支保持原固定内核提交；原实现分支和产品源码均未改动。

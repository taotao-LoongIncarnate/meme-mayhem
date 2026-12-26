# 本地协作

## 共享目录期间

1. 按 [README](README.md) 认领目录。根目录规则由仓库维护者负责。跨目录使用上游文件时只读，在自己的目录另存副本。改关节名、骨架层级或动画片段名之前，先与下游对齐。
2. 开始和提交前均检查 `git status -sb`、`git diff --cached --name-status` 和 `git ls-files -u`。遇到他人暂存内容、冲突或同一文件有人编辑时，先协调，保留现场。共享目录中不要切分支、全仓暂存、清理或重置。
3. 只按文件名暂存自己核对过的改动。用 `git diff --cached --check` 和 `git diff --cached --stat` 复核，另行打开二进制文件检查。提交时再次限定路径。交接时附提交号、输入版本、产物路径和验证结果。

## 有首次提交后再建工作树

先用 `git rev-parse --verify HEAD` 确认基线存在。以下示例从仓库根目录创建同级工作树，每个任务使用独立分支和空闲路径。

```powershell
git worktree list
git worktree add -b task/relay-motion ../allstars-relay-motion HEAD
```

工作树有独立的暂存区，只带入起点提交中的文件。若首次提交仅含管理文件，须等上游提交所需模型、绑定或脚本后再从包含这些输入的提交开始。原目录中未跟踪或尚未提交的内容不会随工作树复制。各分支验证后由维护者按依赖顺序整合。

## 资产检查

- 用 `git check-ignore -v --no-index -- 路径` 定位忽略来源，用 `git check-attr text diff merge eol -- 路径` 核对文本和二进制属性。移动脚本或资源时检查配套的 `.uid` 和引用是否同步。
- 同一份 Blender、分层画稿或 GLB 同时只交给一人编辑。冲突时保留双方版本，由负责人在源工程中整合并重新导出。
- 交接 Relay 时，比对 `model/verification.json` 的 `sha256` 与 `rig/validation.json` 的 `input_sha256` 中同名输入的摘要。若不一致，先确认绑定基于哪一版。两份报告都校验 `joints.json` 的原始字节，因此该文件保留生成时的换行。分享报告前还应检查本机绝对路径和用户名。
- 大型二进制反复提交会增加历史体积。暂存前用 `Get-Item -LiteralPath 路径 | Select-Object Name,Length` 查看字节数，筛掉中间帧、重复导出和压缩包。计划纳入大文件时，先核对目标托管限制、团队 Git LFS 环境和存储配额，再决定跟踪方式。当前根属性文件未启用 LFS。

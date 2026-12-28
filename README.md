# Claude Ship demo

一个很小的 Python 示例仓库,用来演示 Claude Ship 如何处理 GitHub PR:审查、修复、审批,最后由人合并。

> **本仓库当前模式:`enforce`(执行),不是 `observe`(观察)。**
> 但 GitHub 尚未把 **Claude Approvals** 设为必需检查,所以这个检查没通过时,它本身拦不住合并。详见[本仓库的当前状态](#本仓库的当前状态)。

## Claude Ship 是什么

Claude Ship 由三个 agent 组成,最终能否合并由你的设置和 GitHub 分支规则决定 [[1]][ship]:

| Agent | 做什么 | 不做什么 |
| :- | :- | :- |
| Code Review | 审查改动,按严重程度发布行内评论 | 自身不批准,也不阻止合并 [[3]][cr-pr] |
| PR Steward | 针对审查意见、失败的检查和合并冲突推送修复 | 按设计不批准、不合并 PR [[4]][steward] |
| Claude Approvals | 按 `.claude/approvals.yml` 报告还需要谁批准;策略允许时,Claude 可提交批准 | 不读取 CI 结果,CI 需另设为必需检查 [[7]][approvals] |

Claude Ship 面向 Team 和 Enterprise 组织。PR Steward 和 Claude Approvals 目前是公开测试版。三者都按 token 用量从组织的 usage credits 扣费 [[1]][ship]。AI 审查可能漏掉问题,不能代替测试和人工判断。

## 首次设置

需要 Claude 组织的 Owner 角色或 Claude Ship Admin 权限。官方建议先在一个仓库里按以下顺序逐个开启 [[1]][ship]:

1. **Code Review**:在 [Organization settings > Claude Ship](https://claude.ai/admin-settings/claude-ship) 打开 **Review**,连接 GitHub,安装 Claude GitHub App 并选择仓库。然后开一个非草稿的测试 PR,确认出现 **Claude Code Review** 检查 [[2]][cr-setup]。
2. **PR Steward**:先设为 **Manual (@claude steward)**,并设置费用上限;它默认没有自己的上限 [[5]][steward-setup]。
3. **Claude Approvals**:把策略文件合并到默认分支,先用 `mode: observe` 观察,再决定是否执行 [[8]][approvals-setup]。

审查时机(**Review runs**)有三种:PR 创建后一次、每次推送后、手动 [[2]][cr-setup]。有了策略文件后,只有匹配规则引用了 `claude/code_review` 的 PR,通常才会继续自动审查 [[7]][approvals]。

## 日常流程

### 1. 开 PR 并查看审查结果

从新分支开一个非草稿 PR。需要手动触发审查时,单独发一条评论:

```text
@claude review
```

| 标记 | 含义 | 建议 |
| :- | :- | :- |
| 🔴 Important | 合并前应修复的 bug | 修复并推送;如属误报,回复说明理由 |
| 🟡 Nit | 小问题 | 酌情修复 |
| 🟣 Pre-existing | PR 之前就存在的 bug | 酌情另开 PR |

**Claude Code Review** 检查的结论是 neutral 或 skipped,GitHub 都视为通过。因此**检查没有变红不代表没有发现问题**,要看评论内容 [[3]][cr-pr]。

### 2. 修复

- **自己修**:改代码并推送。下一次审查确认已修好后,会关闭对应的讨论 [[3]][cr-pr]。
- **让 PR Steward 修**:在 PR 中评论 `@claude steward`;评论 `@claude stop` 可停止。它会直接推送提交,不会先征求同意,所以要检查它的改动,并在本地继续工作前先拉取分支 [[4]][steward] [[6]][steward-pr]。
- **在本地 Claude Code 中处理**:`/ship` 会开 PR、审查并持续跟进;`/steward` 跳过审查,只跟进已有的 PR。二者都由你自己合并 [[11]][ship-cmd]。

撤销 PR Steward 的修复时,先停止它,再 revert,否则它可能再次提交同样的修复 [[6]][steward-pr]。

**本仓库注意**:策略没有 `findings` 设置,所以在 `average.py` 和 `smoke_test.py` 上,仅手动点 Resolve 不会被 Approvals 认可,讨论还可能被重新打开(见 [PR #4][pr4] 中 Approvals 的说明)。请推送修复,或回复理由后评论 `@claude review`。

### 3. 审批

查看 **Claude Approvals** 检查的标题和 Claude 的说明评论 [[9]][approvals-pr]:

| 标题 | 下一步 |
| :- | :- |
| `Waiting on human review from any person (1/2)` | 请一位有写权限的人批准 |
| `Waiting for Code Review` | 等待审查完成 |
| `Held by Code Review's findings` | 修复问题并推送 |
| `Passed; no approval from Claude` | 策略已满足,但 GitHub 若要求批准,仍需找人 |
| 以 `(observe mode)` 开头 | 仅为模拟结果,策略未执行 |

需要重新评估时,评论 `@claude approvals rerun`,这可能产生费用。

有两种“批准”,不要混淆:

- **策略席位(`seats`)**:有写权限的作者通常自动占一席,无需批准。`seats: 1` 可由作者一人满足;`seats: 2` 通常是作者加另一人 [[12]][policy]。
- **GitHub 要求的批准**:作者占的席位不算,但 Claude 提交的批准可以算 [[10]][github-rules]。

推送改变 diff 后,之前的批准通常失效,需要重新获得 [[12]][policy]。

### 4. 合并

合并前确认:

- [ ] 已阅读 Code Review 的评论,重要问题已处理
- [ ] 已检查 PR Steward 推送的提交
- [ ] **Claude Approvals** 针对最新提交已通过,且标题不以 `(observe mode)` 开头
- [ ] GitHub 要求的批准已满足,讨论已全部解决
- [ ] 已运行 `python3 smoke_test.py`(本仓库没有 CI)

然后由人在 GitHub 上合并。启用 auto-merge 或 merge queue 时要小心:如果策略不要求他人批准,改动可能在无人操作的情况下合并 [[10]][github-rules]。

## observe 与 enforce 的区别

“策略是否执行”和“GitHub 是否强制要求该检查”是**两个独立的开关**:

| 策略模式 | GitHub 必需检查 | 实际效果 |
| :- | :- | :- |
| `observe` | 是或否 | 只显示策略会如何判断。Claude 不批准;检查通常为 neutral,GitHub 视为通过 |
| `enforce` | 否 **← 本仓库** | 检查给出真实结果,Claude 可以批准,但检查未通过时本身不会阻止合并 |
| `enforce` | 是 | 检查未通过时阻止合并(有绕过权限的人除外) |

依据:[[8]][approvals-setup] [[9]][approvals-pr] [[10]][github-rules]。另外注意:

- **省略 `mode` 等于 `enforce`**,不是 observe [[8]][approvals-setup]。
- **observe 也会计费** [[8]][approvals-setup]。
- observe 下也有例外:例如修改策略文件的 PR 可能要等一个人批准,策略文件无效时检查会失败 [[9]][approvals-pr]。

## 本仓库的当前状态

> 以下为 2026-12-28 的快照。策略以默认分支上的 [`.claude/approvals.yml`](.claude/approvals.yml) 为准;GitHub 设置可能随时变化。

### 策略规则

| 改动范围 | Code Review 通过 | 未通过或没有结果 |
| :- | :- | :- |
| 仅 `average.py`、`smoke_test.py` | 需 1 席,作者即可满足;Claude 可以批准 | 需 2 席;Claude 只评论 |
| 其他任何文件(包括本 README 和策略文件) | 需 2 席;Claude 只评论 | 同左 |

- PR 同时包含两类文件时,取最严格的结果:2 席,Claude 不批准 [[12]][policy]。
- 第二条规则没有引用 `claude/code_review`,所以只改其他文件的 PR 通常不会自动审查。需要时请评论 `@claude review`。
- Code Review 未通过并不会直接禁止合并,而是要求再有一人批准。

### GitHub 规则

`main` 上生效的组织规则集要求:通过 PR 合并、至少 1 个批准、推送后旧批准失效、讨论全部解决。规则中**没有**必需状态检查。

这意味着:

- **两个 Python 文件的改动可能没有第二个人看过就能合并**:审查通过时,作者满足策略席位,Claude 的批准又可满足 GitHub 的 1 个批准。
- **其他文件仍需要一个人在 GitHub 上批准**,但这是分支规则在起作用,而不是 Approvals 检查在拦截。

### 仓库中的实例

| PR | 演示内容 |
| :- | :- |
| [#1][pr1] | Code Review 发现空列表会触发 `ZeroDivisionError`;评论 `@claude steward` 后,PR Steward 推送了修复 |
| [#3][pr3] | **observe**:Approvals 检查为 neutral,Claude 没有批准 |
| [#4][pr4] | 从 observe 切换到 enforce |
| [#5][pr5] | **enforce**:Approvals 检查为 success,`claude[bot]` 提交了批准 |

### 如需调整

以下操作都会改变仓库行为,应由维护者决定:

- **让检查真正拦截合并**:先在标题以 `(observe mode)` 或 `Observe mode ended` 开头的未合并 PR 上重新运行 Approvals,再由管理员把 **Claude Approvals** 设为必需检查。来源要选 Claude App,不要选 “any source” [[8]][approvals-setup]。
- **要求作者以外的人批准**:使用 `seats: [{ count: 1, from: [humans, "!pr/authors"] }]`,完整规则见 [[10]][github-rules]。
- **退回观察模式**:先取消必需检查(如已设置),再通过 PR 将策略改为 `mode: observe` [[8]][approvals-setup]。

策略改动合并到默认分支后才生效;修改策略的 PR 本身仍按默认分支上的旧策略判断 [[12]][policy]。

## 参考资料

编号来源均为 Claude 官方文档(英文),查阅于 2026-12-28:

1. [Claude Ship 概览与设置顺序][ship]
2. [设置 Code Review][cr-setup]
3. [阅读和请求审查][cr-pr]
4. [PR Steward][steward]
5. [设置 PR Steward][steward-setup]
6. [在 PR 中使用 PR Steward][steward-pr]
7. [Claude Approvals][approvals]
8. [设置 Claude Approvals][approvals-setup]
9. [在 PR 中使用 Claude Approvals][approvals-pr]
10. [Claude Approvals 与 GitHub 规则][github-rules]
11. [`/ship` 与 `/steward`][ship-cmd]
12. [策略文件参考][policy]

“本仓库的当前状态”一节依据策略文件、上述 PR 以及 GitHub API 返回的 `main` 生效规则。Claude 组织后台的设置(审查级别、审查时机、费用上限等)无法从仓库中看到,因此未列出。

[ship]: https://code.claude.com/docs/en/claude-ship
[cr-setup]: https://code.claude.com/docs/en/code-review-setup
[cr-pr]: https://code.claude.com/docs/en/code-review-pull-requests
[steward]: https://code.claude.com/docs/en/pr-steward
[steward-setup]: https://code.claude.com/docs/en/pr-steward-setup
[steward-pr]: https://code.claude.com/docs/en/pr-steward-pull-requests
[approvals]: https://code.claude.com/docs/en/approvals
[approvals-setup]: https://code.claude.com/docs/en/approvals-setup
[approvals-pr]: https://code.claude.com/docs/en/approvals-pull-requests
[github-rules]: https://code.claude.com/docs/en/approvals-github-rules
[ship-cmd]: https://code.claude.com/docs/en/ship-command
[policy]: https://code.claude.com/docs/en/approvals-policy
[pr1]: https://github.com/topsun-bot/claude-ship-demo/pull/1
[pr3]: https://github.com/topsun-bot/claude-ship-demo/pull/3
[pr4]: https://github.com/topsun-bot/claude-ship-demo/pull/4
[pr5]: https://github.com/topsun-bot/claude-ship-demo/pull/5

# AIHOT 情报站（aihot）

页问 Tabbit 首页卡片：把 [AIHOT（aihot.news）](https://aihot.news/) 的精选、热点、模型榜和额度重置监控放进一张卡片，点条目直接跳原站。

- 文件：[`card.ai-card.json`](card.ai-card.json)（约 557 KB，其中内嵌 Inter 字体占 ~470 KB）
- 默认尺寸：`6x6`；支持 `3x3` / `6x3` / `3x6` / `6x6`
- 数据源：aihot.news 的公开接口（匿名 GET，不需要 key）
- 权限：`storage`、`requestJson`、`openUrl`（manifest 里还带着壳自带的 `openModal` / `closeModal`，当前卡片没有弹窗）
- 内置快照：2026-12-29 02:52 UTC 的一份真实数据，接口全挂时兜底显示，离线也有内容
- 实测：已在页问 Tabbit 中运行（截图见下，具体版本号待补）

## 截图

| 首页 | 重置监控 |
|---|---|
| ![首页](screenshot-home.png) | ![重置监控](screenshot-reset.png) |

## 它长什么样

- 顶栏：`AIHOT` 标识 + 当前页名 + 小字说明（精选 / 共 N 条热点 / 快照时间 / 在线 N/5）+ 状态（`HH:MM 更新`、`HH:MM 部分更新`、`快照 HH:MM`、`更新中…`、`稍后自动重试`、`链接未打开`）+ 刷新按钮。
- 底部四个页签：**首页 / 热点 / 模型 / 重置**。
- **首页**（按尺寸自适应）：
  - `6x6`：精选 3 条在上；下方左右分栏，左边模型榜 3 条、右边重置事件 3 条。
  - `6x3`：精选 / 模型 / 重置三栏（各 2 条）。
  - `3x6`：纵向堆叠（精选 3 条，模型、重置各 2 条）。
  - `3x3`：三行迷你行（精选、模型、重置各 1 条）。
  - 每条显示名次、标题、来源 + 分数（模型榜显示评分，重置显示相对时间和状态）。
- **热点**：按热度排的新闻列表，显示名次、标题、来源 + 信号数。
- **模型**：AIHOT 模型榜，显示名次、模型名、厂商、评分。
- **重置**：Claude / Codex / MiniMax / Antigravity / Grok Bot 五个额度重置监控源汇总的时间线，空心圈=预告、实心点=已确认。
- 首条标题有纵向滚字动效，`prefers-reduced-motion` 下自动关闭；新抓到的变化会在顶部出现一条「新变化」横向滚动条（悬停暂停），对应条目带「新」标记，保留 2 分钟。
- 点任意条目、分区标题、「在 AIHOT 查看」等都会调 `host.openUrl(url)` 打开 aihot.news 对应页面；失败时顶栏状态变「链接未打开」。

## 取数逻辑

所有请求都走 `host.requestJson({url, method:'GET'})`，只访问 `https://aihot.news` 一个 origin：

| 分区 | 地址 | 超时 | 说明 |
|---|---|---|---|
| 精选 | `https://aihot.news/api/v1/items?mode=selected&window=7d&limit=20` | 11 秒 | 取 `items[]` 的标题、来源、分数、时间、链接，最多 20 条 |
| 热点 | `https://aihot.news/api/v1/hot-topics` | 11 秒 | 取 `items[]` 的排名、标题、来源、信号数，最多 10 条 |
| 模型榜 | `https://aihot.news/leaderboard.md` | 10 秒 | Markdown 表格，解析名次 / 模型 / 厂商 / 评分；解析到前 10 名和「共 N 个模型」；最多每小时拉一次 |
| 重置监控 | `https://aihot.news/api/v1/<monitor>-resets/recent`（`claude`、`codex`、`minimax`、`antigravity`、`grok-bot`） | 11 秒 | 每个源取最近 8 条事件，合并去重后按时间倒序保留 12 条；`monitor.status === 'healthy'` 计入「在线 N/5」 |

- **每个请求独立超时、独立降级**：某个源失败，其他源照常显示；精选、热点、重置三组全挂才整个失败。
- **刷新节奏**：
  - 挂载后约 60ms 自动请求一次；之后每 30 分钟自动刷新（按快照时间判断，页面重新可见且超过 30 分钟也会刷新）。
  - 请求失败后 90 秒自动重试；`更新中…` 状态超过 25 秒自动恢复。
  - 每次拉取后和上一次快照做 diff，把新增的精选 / 热点 / 重置 / 榜首变化放进「新变化」条。
- **状态持久化**：整份归一化后的数据存进 `state.last`（`v: 3`），下次打开先显示它；没有 `state.last` 时显示内置的 `AH_SEED`。
- **部分更新**：只要有源没拿到就标 `partial`，顶栏显示 `HH:MM 部分更新`；缺失的分区沿用旧数据或内置快照。
- 「新」标记与「新变化」条只在当前 `ui` 会话里保留 2 分钟，不落盘。

## 权限声明

```json
"permissions": {
  "bridge": ["storage", "openModal", "closeModal", "requestJson", "openUrl"],
  "network": {
    "schemaVersion": 1,
    "mode": "allowlist",
    "origins": ["https://aihot.news"],
    "methods": ["GET"]
  }
}
```

- `storage`：存上一份快照（`state.last`）。
- `requestJson`：只读匿名 GET。
- `openUrl`：点条目时打开 aihot.news 的原始链接。
- `openModal` / `closeModal`：通用壳自带、manifest 里一并声明了，当前卡片没用到弹窗。

## 已知限制

- aihot.news 的接口**要求带压缩编码**：不带 `Accept-Encoding` 直接请求会返回 406（`curl` 实测，加 `--compressed` 才 200）。浏览器和页问的 `host.requestJson` 会自动带压缩头，不影响卡片；自己用 `curl` / 脚本调试时要加 `--compressed`。
- aihot.news 的 `/api/v1/*` 和 `leaderboard.md` 不是正式对外文档化的 API，站点改结构后对应分区会解析失败并回退到旧数据/内置快照；需要时改 `ahParseSelected` / `ahParseHot` / `ahParseBoard` / `ahParseMonitor` 即可。
- 内置 `AH_SEED` 是 2026-12-29 的静态快照，只做兜底，不会更新。
- 点击跳转依赖宿主的 `openUrl`；宿主不提供或被拦截时只会显示「链接未打开」，不会在卡片里内嵌网页。
- 内容版权归 AIHOT 与各原文出处；卡片只展示标题、来源、分数、时间，内容都跳回 aihot.news 阅读。
- 内嵌字体让 JSON 约 557 KB；导入正常。介意体积可以把 `V56_FONT_SOURCE` 置空（需自行验证排版）。

## 第三方资源

- **Inter 字体**（`V56_FONT_SOURCE`，base64 woff2）：SIL Open Font License 1.1，许可与版权声明在 `sourceCode` 顶部注释里。
- **Tabler Icons**（13 个内嵌 SVG 图标）：MIT，`Copyright (c) 2020-2026 Paweł Kuna`，声明同样在 `sourceCode` 顶部。
- 新闻/榜单/重置数据：来自 [aihot.news](https://aihot.news/) 的公开接口，卡片内只保留展示用字段和链接。

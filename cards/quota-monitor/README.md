# AI 额度速览（quota-monitor）

页问 Tabbit 首页卡片：把多个 AI 订阅的用量百分比、重置时间放在一张卡片里。

- 文件：[`card.ai-card.json`](card.ai-card.json)（约 548 KB，其中内嵌 Inter 字体占 ~470 KB）
- 默认尺寸：`6x6`；支持 `3x3` / `6x3` / `3x6` / `6x6`
- 实测版本：Tabbit 2.1.42.0（Linux），`runtimeApiVersion: 2`
- 数据源：一份公开的 `data/quota.json`（quota-feed 结构；用 `tools/set_feed.py --owner <你的GitHub用户名>` 指向自己的仓库，或任何同结构的公开 JSON，或手动粘贴）

## 截图

| 列表布局 | 卡片布局 |
|---|---|
| ![列表布局](screenshot-list.png) | ![卡片布局](screenshot-tiles.png) |

## 它长什么样

- 顶部标题「AI 额度速览」，下面一行状态：`N 个服务商 · 更新于 HH:MM`；右上角是刷新按钮（有自定义排序时还会出现「恢复默认顺序」）。
- 每个服务一行：
  - 左侧拖拽手柄（`⠿`）→ 可拖动调整顺序，顺序会存进本地状态；
  - 服务名 + 主窗口进度条和百分比；
  - 其他窗口（最多 2 个）的小字百分比；
  - 重置时间（`N 天后重置` / `N 小时后重置` / `即将重置`）。
- 点某一行 → 打开详情弹窗：该服务的所有窗口、重置时间、说明。
- 右上角刷新 → 立刻重新并行请求三个数据源。
- 请求失败但有旧数据时：状态条变成可点的按钮，点开可以**粘贴一份 `quota.json`** 顶上（存在本地，不联网）。
- 卡片渲染时如果本地快照的 `saved_at` 超过 60 秒，会自动重新取数；一天跨天时也会重绘（日期变了）。

### 主窗口怎么选

每个服务可能有多个窗口（`5h`、`weekly`、`monthly` 等）。卡片的主显示按这个顺序选：

1. 标签/ID 里含「本周」「周」「weekly」「week」的窗口；
2. 否则含「本月」「月」「monthly」「credit」的窗口；
3. 否则第一个窗口。

其他非主窗口按已用百分比从高到低取前 2 个，作为小字显示在行内；其中占用 ≥ 85% 的会额外出现一个警示小标签（`data-alert`）。

Antigravity 的配额比较特殊：它的主显示固定取 **Gemini 的周额度**，Claude & GPT 等其他窗口放在下面小字和详情弹窗里（源码里有注释和提示文案）。

## 取数逻辑

- 三个地址并行请求，每个最多等 6.5 秒，URL 上会加 `?t=Date.now()` 防本地缓存：
  1. `https://raw.githubusercontent.com/<owner>/quota-feed/<branch>/<path>`
  2. `https://cdn.jsdelivr.net/gh/<owner>/quota-feed@<branch>/<path>`
  3. `https://api.github.com/repos/<owner>/quota-feed/contents/<path>?ref=<branch>`（base64 解码）
- 谁成功就用谁；多个成功时取 `generated_at` 最新的，时间相同取 provider 更多的那份；`raw.githubusercontent.com` 的结果视为权威。
- 新数据 `generated_at` 比本地基线还旧时会被拒绝（除非手动粘贴），避免 CDN 回退把数据弄旧。
- 拿到数据后把 `{generated_at, providers, saved_at}` 存进 `state.snapshot`，下次打开先显示快照。

## 配置数据源

卡片里只有一处配置：

```js
const QUOTA_FEED={owner:'YOUR_GITHUB_USER',repo:'quota-feed',branch:'main',path:'data/quota.json'};
```

- 发布到仓库的版本里 `owner` 是占位符 `YOUR_GITHUB_USER`，不改的话三个地址都 404（卡片会显示错误状态，点状态条可以粘贴 JSON）。
- 用脚本改：

  ```bash
  python3 tools/set_feed.py cards/quota-monitor/card.ai-card.json --owner <你的GitHub用户名>
  # 可选：--repo / --branch / --path / -o 输出到新文件
  ```

- 改完重新校验：`python3 tools/validate_card.py cards/quota-monitor/card.ai-card.json`

## 数据契约（`quota.json`）

```json
{
  "schema": 1,
  "generated_at": "2026-12-29T10:02:15+08:00",
  "providers": [
    {
      "id": "volc",
      "name": "火山方舟 Agent Plan",
      "plan": "personal · medium",
      "windows": [
        { "id": "weekly", "label": "周额度", "used_percent": 5.5, "reset_at": "2027-01-04T00:00:00+08:00" },
        { "id": "monthly", "label": "月额度", "used_percent": 98.0, "reset_at": "2027-01-01T00:00:00+08:00" }
      ]
    }
  ]
}
```

| 字段 | 说明 |
|---|---|
| `generated_at` | 采集时间，ISO 8601，统一 `+08:00` |
| `providers[].id` | 稳定标识，重复时卡片会加 `#n` 区分 |
| `providers[].name` / `plan` | 显示名 / 套餐说明（可空） |
| `windows[].id` / `label` | 窗口标识 / 中文标签（用于选主窗口） |
| `windows[].used_percent` | **已用**百分比，0–100 |
| `windows[].reset_at` | 重置时间；`null` 表示没有 |
| `stale` / `error` | 该服务本轮取数失败时由 quota-feed 加上；卡片照常显示旧值，并在详情里显示错误说明 |

`quota-feed` 侧的实现：每 10 分钟跑一次采集，公开仓库只存百分比和重置时间（不存 token、key、金额），失败时保留上一次的值并标 `stale: true`，错误信息经过脱敏（家目录换 `~`、URL 换 `<url>`、token 打码、截断 160 字符）。

## 权限声明

```json
"permissions": {
  "bridge": ["storage", "openModal", "closeModal", "requestJson"],
  "network": {
    "schemaVersion": 1,
    "mode": "allowlist",
    "origins": ["https://raw.githubusercontent.com", "https://cdn.jsdelivr.net", "https://api.github.com"],
    "methods": ["GET"]
  }
}
```

- `storage`：存快照与自定义顺序。
- `openModal` / `closeModal`：详情弹窗、粘贴 JSON 弹窗。
- `requestJson`：只读，匿名 GET，不带任何请求头。

## 已知限制

- 页问的 `host.requestJson` 不支持自定义请求头，所以**不能读私有仓库、不能带 token**。
- `raw.githubusercontent.com` 和 jsDelivr 有 CDN 缓存（几分钟到十几分钟），数据最坏会有约 15 分钟延迟；卡片本身只在快照超过 60 秒时才重新取。
- 手动粘贴的 JSON 会覆盖本地快照，但下一次自动刷新成功后会被新数据替换。
- 内嵌字体让卡片 JSON 约 548 KB；导入和渲染正常，但如果你介意体积，可以把 `V56_FONT_SOURCE` 改成空字符串或删掉 `ensureVisualFont` 调用（需自行验证排版）。
- 弹窗依赖 `surfaces.modal` 和 `__v59_modal_*` 存储键，这是页问 2.1.x 的壳的行为，升级后若弹窗失效先检查这部分。

## 第三方资源

- **Inter 字体**（`V56_FONT_SOURCE`，base64 woff2）：SIL Open Font License 1.1，许可与版权声明在 `sourceCode` 顶部注释里。
- **Tabler Icons**（内嵌 SVG 路径）：MIT，`Copyright (c) 2020-2026 Paweł Kuna`，声明同样在 `sourceCode` 顶部。

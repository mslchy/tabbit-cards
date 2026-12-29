# 页问 Tabbit「AI 卡片」文件格式

> 依据：页问 Tabbit 2.1.42.0 导出的真实卡片（`AI 额度速览`，`schemaVersion: 1` / `runtimeApiVersion: 2`）逐字段整理。
> 这不是官方文档，未在文档里出现的字段不代表不存在；遇到导入失败先对照本文档和 `tools/validate_card.py`。

卡片就是一个 `.json` 文件，单行或多行都可以，结构固定为三层：`catalog`（给列表看的元信息）、`artifact`（可执行内容）、`artifact.sourceCode`（真正跑的代码）。

## 顶层结构

```json
{
  "schemaVersion": 1,
  "kind": "ai-card",
  "catalog": { ... },
  "artifact": { ... }
}
```

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `schemaVersion` | number | 是 | 固定 `1` |
| `kind` | string | 是 | 固定 `"ai-card"` |
| `catalog` | object | 是 | 卡片在列表/导入界面里的展示信息 |
| `artifact` | object | 是 | 卡片本体 |

## `catalog`

| 字段 | 类型 | 说明 |
|---|---|---|
| `title` | string | 卡片标题（首页上显示） |
| `description` | string | 一句话说明；可以为空字符串，但导入列表里就只剩标题 |
| `category` | string | 分类，已见 `"productivity"` |
| `tags` | string[] | 标签数组，可为空 |
| `icon` | object | `{ "kind": "text", "value": "A" }`，已见为单字符文本图标 |

## `artifact`

| 字段 | 类型 | 说明 |
|---|---|---|
| `version` | string | 卡片版本号，如 `"1.0.0"` |
| `runtimeApiVersion` | number | 固定 `2`（本文档对应版本） |
| `renderer` | string | 固定 `"web-component"` |
| `manifest` | object | 尺寸、权限、存储等声明 |
| `sourceCode` | string | 一段 ES module 源码，见 [runtime-api.md](runtime-api.md) |

## `artifact.manifest`

```json
{
  "surfaces": {
    "card":  { "renderer": "web-component" },
    "modal": { "renderer": "web-component" }
  },
  "catalog": {
    "defaultSize": "6x6",
    "supportedSizes": ["3x3", "6x3", "3x6", "6x6"]
  },
  "permissions": {
    "bridge": ["storage", "openModal", "closeModal", "requestJson"],
    "network": {
      "schemaVersion": 1,
      "mode": "allowlist",
      "origins": ["https://raw.githubusercontent.com", "https://cdn.jsdelivr.net", "https://api.github.com"],
      "methods": ["GET"]
    }
  },
  "storage": { "schemaVersion": 1 }
}
```

### `surfaces`

- `card`：首页卡片本体，必须声明。
- `modal`：详情弹窗，用弹窗就要声明（并且 `bridge` 里要有 `openModal` / `closeModal`）。
- 两者 `renderer` 都是 `"web-component"`。

### `catalog`（manifest 里的）

- `defaultSize`：默认尺寸，必须在 `supportedSizes` 里。
- 已知尺寸：`"3x3"`、`"6x3"`、`"3x6"`、`"6x6"`（宽 x 高，按首页网格）。

### `permissions.bridge`

卡片能调用的宿主能力白名单。已见五种：

| 名称 | 对应能力 |
|---|---|
| `storage` | `host.storage.get/set`，把状态存在浏览器本地 |
| `openModal` | `host.openModal()`，打开详情弹窗 |
| `closeModal` | `host.closeModal()`，关闭弹窗 |
| `requestJson` | `host.requestJson({url, method, body})`，匿名发 HTTP 请求 |
| `openUrl` | `host.openUrl(url)`，用浏览器打开外部链接（额度卡之后的 AIHOT 卡片用到） |

用哪个声明哪个；声明了 `modal` 表面却没给 `openModal` / `closeModal` 会被校验脚本拦下。

### `permissions.network`

- `schemaVersion`：`1`。
- `mode`：
  - `"allowlist"` —— 推荐，`origins` 列出允许访问的 origin，**只写协议 + 主机，不带路径**，例如 `https://api.github.com`。
  - `"any-https"` —— 早期卡片里见过，范围太宽，不建议。
- `methods`：允许的 HTTP 方法数组，已见 `["GET"]`。卡片里的 `host.requestJson` 调用方法必须在里面。

> `host.requestJson` **不能带自定义请求头**（不支持 `Authorization` / `headers`），所以数据源必须是匿名可读的公开地址。

### `storage`

`{ "schemaVersion": 1 }`，声明卡片会使用本地存储（`bridge` 里也要有 `storage`）。

## 最小示例

`templates/minimal-card.json` 是一张能跑的最小卡片（一个按钮 + 计数持久化 + 显示日期），约 20 KB，可直接复制。它的 `sourceCode` 只做三件事：

1. 定义 `CSS`（Shadow DOM 内样式）；
2. 写一个 `mount(ctx)` 渲染 UI，点击时 `ctx.update(s => ({ ...s, count: ... }))`；
3. 复用页问导出的通用壳（`class Card extends HTMLElement`、存储读写、弹窗路由）。

做新卡片时**不需要重写那个壳**：从模板或额度卡片里原样保留 `export default class Card ...` 那一段，只改 `CSS` 和 `mount(ctx)`。

## 常见导入失败原因

| 现象 | 可能原因 |
|---|---|
| 导入被拒 / 提示格式错误 | `schemaVersion` / `kind` / `runtimeApiVersion` / `renderer` 不是上面的值；JSON 不合法 |
| 卡片空白 | `sourceCode` 语法错误（跑 `node --check`）；`mount()` 没往 `ctx.root` 里放东西；默认导出不是继承 `HTMLElement` 的类 |
| 请求失败、`invalid_payload` | 给 `requestJson` 传了 `headers` 或其他多余字段 |
| 请求失败、域名被拒 | `permissions.network.origins` 没放行目标 origin |
| 弹窗打不开 | 没声明 `surfaces.modal`，或 `bridge` 里缺 `openModal` / `closeModal`，或不是在点击回调里直接调用 |
| 点条目/按钮打不开链接 | `bridge` 缺 `openUrl`，或没有调用 `host.openUrl(url)` |
| 数据没保存 | `bridge` 没声明 `storage`，或没通过 `ctx.update()` 改状态 |

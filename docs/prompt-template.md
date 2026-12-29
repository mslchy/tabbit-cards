# 提示词模板：让 AI 帮你做一张页问 Tabbit 卡片

把下面整段复制给你的编码 Agent（Claude Code、Codex、Hermes 等），把 `<>` 里的内容换成你的需求。
前提：Agent 能访问本仓库（或把 `templates/minimal-card.json`、`docs/card-spec.md`、`docs/runtime-api.md` 一起给它）。

---

## 模板 A：从零做一张新卡片

```text
请帮我做一张页问 Tabbit（Tabbit 浏览器 2.x）的首页 AI 卡片，输出一个可以直接导入的 .ai-card.json 文件。

【需求】
- 卡片名称：<例如：今日待办>
- 一句话描述：<例如：读取我的公开 todo.json，在首页显示未完成数量与前 3 条>
- 默认尺寸：<3x3 / 6x3 / 3x6 / 6x6>
- 数据来源：<公开 HTTPS JSON 地址，例如 https://example.com/todo.json；或「用户手动输入」；或「无网络」>
- 数据格式：<贴一段示例 JSON，或说明字段>
- 交互：<例如：点条目展开详情弹窗；点刷新按钮重新拉取；可拖拽排序>
- 状态保留：<需要记住什么，例如：上次拉取的数据、用户勾选的条目>

【约束（必须遵守）】
1. 从本仓库 templates/minimal-card.json 出发，保留 sourceCode 里的通用壳（COLOR_CSS / INFRA_CSS / 弹窗工具 / export default class Card extends HTMLElement），只改 CSS 和 mount(ctx)。
2. 网络只用 host.requestJson({url, method, body})，不能传 headers 或任何多余字段；目标 origin 写进 manifest.permissions.network.origins（只写 https://host），方法写进 methods。
3. 数据源必须匿名可读；读不到时保留旧数据并显示错误提示，不要显示 0 当成功。
4. 持久化状态走 ctx.update(fn)，fn 返回新的整个 state 对象；state 只存可 JSON 序列化的值。
5. 弹窗：点击回调里同步改 ui 并 ctx.redraw()，不要在 openModal 前 await；渲染时用 ctx.modalContent(node)；ui 里不能放 DOM/函数/Date。
6. mount(ctx) 返回清理函数，释放定时器和监听。
7. 不要使用外部 CDN、eval、内联远程字体；如需图标用内联 SVG。
8. 样式用 var(--tabbit-card-primary / -foreground / -muted / -background / -on-primary, 兜底值)。

【交付】
1. cards/<name>/card.ai-card.json（请用 Python json.dump 生成，ensure_ascii=False, separators=(",",":")）
2. cards/<name>/README.md：功能、数据源、权限、已知限制
3. 运行 `python3 tools/validate_card.py cards/<name>/card.ai-card.json` 并通过
4. 说明哪些点你在本地预览里验证过，哪些需要在页问 Tabbit 里实测
```

---

## 模板 B：改一张现有卡片

```text
请阅读本仓库的 cards/quota-monitor/card.ai-card.json 与 docs/runtime-api.md，
在不动通用壳的前提下做以下修改：

1. <例如：把顶部标题改成「我的用量」>
2. <例如：新增一个 provider 过滤开关，只显示 used_percent >= 80% 的服务>
3. <例如：把刷新间隔从 60 秒改成 5 分钟>

要求：
- 修改后重新生成 card.ai-card.json（用 json.dump 序列化，紧凑单行）
- 跑 python3 tools/validate_card.py 并通过
- 在 tools/preview.html 里验证不报错（示例数据模式即可）
- 用一段话告诉我改了哪几处、风险在哪
```

---

## 模板 C：给页问 Tabbit 内置 AI 的需求描述

页问 Tabbit 2.0+ 的首页卡片可以由它内置的 AI 生成。描述需求时说清楚「数据从哪来」和「显示什么」最有效：

```text
帮我做一张首页卡片：读取 <公开 JSON 地址>，把其中 <字段> 按 <排序/分组> 显示出来。
卡片显示：<标题> + <最多几条> + <进度条/数字/状态点>。
需要刷新按钮；点击某一条能打开弹窗看 <详情字段>。
数据取不到时保留上次的内容，并提示失败原因。
```

---

## 写提示词时的几个要点

- **给示例 JSON**：比描述字段名有效得多，Agent 不用猜结构。
- **明确「数据是公开可读的」**：页问卡片不能带请求头，别让 Agent 去设计带鉴权的方案。
- **说清失败行为**：保留旧数据？显示「—」？提示原因？默认行为往往是大忌（用 0 覆盖）。
- **弹窗算高级功能**：能不要就不要，先把主卡片做对。
- **要求跑校验脚本和本地预览**：这是唯一能在导入前发现语法/权限错误的办法。

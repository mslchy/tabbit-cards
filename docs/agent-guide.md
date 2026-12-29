# 给 Agent 的卡片制作指南

目标：让你（Agent）在**不读 1,399 行源码**的情况下，做出能导入页问 Tabbit 的首页卡片。
先读 [card-spec.md](card-spec.md)（文件长什么样）和 [runtime-api.md](runtime-api.md)（代码里能用什么），再照本文档动手。

## 0. 开工前先确认三件事

1. **数据从哪来？**
   - 公开 JSON URL（必须是 HTTPS、匿名可读、不需要请求头）→ 用 `host.requestJson`。
   - 用户手动输入/粘贴 → 用 `ctx.update()` 存进 `state`。
   - 没有外部数据（纯工具、计时、计算）→ 只做本地逻辑。
2. **要不要弹窗？** 要详情页/编辑页就得声明 `surfaces.modal` + `bridge` 里的 `openModal`/`closeModal`，并遵守第 6 节的弹窗写法。
3. **尺寸？** 从 `3x3`、`6x3`、`3x6`、`6x6` 里选 `defaultSize`，`supportedSizes` 列出支持的尺寸。

## 1. 复制骨架，不要从零写壳

```bash
cp templates/minimal-card.json cards/<你的卡片>/card.ai-card.json
```

这份 JSON 里 `artifact.sourceCode` 由三部分组成：

| 部分 | 处理方式 |
|---|---|
| `COLOR_CSS`、`INFRA_CSS`、弹窗工具、`class Card extends HTMLElement`（约 180 行） | **原样保留**，不要改 |
| `const CSS = ...` | 改成你的样式（Shadow DOM 内生效） |
| `function mount(ctx){ ... }` | 改成你的 UI 和逻辑 |

改 `catalog`（标题、描述、标签、图标）和 `artifact.manifest`（尺寸、权限、允许访问的域名）。

> 手工编辑 JSON 时建议用脚本改 `sourceCode` 字段，再把整个 JSON 重新序列化（`json.dump(..., ensure_ascii=False, separators=(",",":"))`）。卡片是单行 JSON 也没关系。

## 2. 写 `mount(ctx)`

### 基本结构

```js
function mount(ctx){
  const {root, el, state, ui, update, redraw, surface} = ctx;

  // 弹窗表面：只画弹窗内容
  if (surface === 'modal' || ui.view) {
    const node = buildMyModal(ctx);          // 返回一个 DOM 节点或 null
    if (node) { root.append(ctx.modalContent(node)); return; }
  }

  // 主卡片
  root.append(el('div', {class:'my-card'},
    el('div', {class:'my-title'}, '标题'),
    el('button', {class:'my-btn', type:'button', onclick: onRefresh}, '刷新')
  ));

  function onRefresh(){ /* ... */ }
  return ()=>{ /* 清理定时器、事件监听 */ };
}
```

### 读网络数据（GET JSON）

```js
async function load(){
  try {
    const res = await host.requestJson({ url: 'https://example.com/data.json?t=' + Date.now(), method: 'GET' });
    if (!res.ok || res.status < 200 || res.status >= 300) throw new Error('HTTP ' + res.status);
    // res.data 已经是解析好的 JSON
  } catch (err) {
    // 展示错误；err.errorCode 可能是 invalid_payload / network_origin_not_allowed 等
  }
}
```

- `host.requestJson` **只接受 `{url, method, body}`**。不要传 `headers`。
- 目标 origin（协议 + 主机）必须写进 `manifest.permissions.network.origins`，方法写进 `methods`。
- 并发多个数据源时，用 `Promise.allSettled` 或带超时的竞速；每个请求自己设超时（`setTimeout` + 忽略迟到结果）。
- 失败时不要清空旧数据：把旧数据留着，标一个 `stale` 提示。

### 改状态（持久化）

```js
onclick: () => update(s => ({ ...s, count: (Number(s.count) || 0) + 1 }))
```

`update` 返回 Promise；`fn` 必须返回**新的整个 state 对象**。不要直接改 `state`。

### 弹窗

1. 点击回调里改 `ui`（例如 `ui.view = {kind:'detail', key}`）并 `redraw()`；**回调里不要在 `openModal` 之前 `await`**。
2. `render` 里（也就是 `mount` 顶部）检查 `surface === 'modal' || ui.view`，把弹窗节点用 `ctx.modalContent(node)` 包一下 append 到 `root`，然后 `return`。
3. 关闭：`ctx.closeModal()`（同时清掉 `ui.view` 再 `redraw()`）。
4. `ui` 里只能放可 JSON 序列化的值（不能有 DOM、函数、`Date`、循环引用）。

### 定时器

`mount` 每次重绘都会重新执行，所以定时器要放在 `mount` 里创建，并在返回的清理函数里 `clearInterval/clearTimeout`。不要用 `setInterval` 轮询网络，除非需求明确；页问的卡片通常「渲染时检查快照年龄 → 过期才请求」。

## 3. 校验

```bash
python3 tools/validate_card.py cards/<name>/card.ai-card.json
```

它会检查：

- 顶层字段、`catalog`、`artifact`、`manifest` 的取值
- `surfaces.modal` 与 `bridge` 是否配套
- `origins` 格式（只写 `https://host`）、`methods` 合法性
- `sourceCode` 是否导出继承 `HTMLElement` 的类、是否 `node --check` 语法通过
- 是否误用 `headers:`、是否疑似包含 token/密钥
- 体积告警（> 1 MB）

## 4. 本地预览

```bash
python3 -m http.server 8791
```

浏览器打开 `http://127.0.0.1:8791/tools/preview.html?card=../cards/<name>/card.ai-card.json`

- 默认「示例数据（离线）」模式：任何 `requestJson` 都返回内置的示例 quota 数据，用来验证渲染/交互/弹窗，不依赖网络。
- 切到「真实请求（走卡片里的 URL）」才会真的发请求（受浏览器 CORS 限制，和页问宿主里不一样；所以真实数据验证最终要在页问里做）。
- 预览器会校验 `requestJson` 的字段白名单和 origin allowlist，和真实宿主一致。
- 点开卡片、点按钮、开弹窗、关弹窗，看 `#log` 有没有报错；刷新页面看 `state` 是否保留。

**注意**：示例数据是额度卡片的结构（`{schema, generated_at, providers}`）。如果卡片需要别的数据形状，可以在 `tools/preview.html` 的 `SAMPLE` 里改，或者用「选择本地 JSON」加载卡片后自行在控制台改。

## 5. 导入页问 Tabbit

1. 打开页问 Tabbit（2.x）首页的卡片入口 → 导入 AI 卡片（选择 JSON 文件或粘贴 JSON 文本）。
2. 卡片出现后，确认：默认尺寸正确、数据能读到、刷新按钮/弹窗/持久化都正常。
3. 把实测的页问版本号写进 `cards/<name>/README.md`。

> 导入入口的具体文案可能随版本变化；如果菜单里找不到，把 JSON 文件拖给页问的 AI 助手让它导入也是官方支持的路径（官方博客提到 2.0 起支持导入第三方 AI 卡片）。

## 6. 坑清单（按踩到概率排序）

1. **给 `requestJson` 传 `headers`** → `invalid_payload`。页问不支持自定义请求头，换公开数据源或改成用户粘贴。
2. **域名没进 `origins`** → 请求被拒。origin 不带路径、不带通配符，只写 `https://host`。
3. **`bridge` 漏声明** → `storage` / `requestJson` / `openModal` / `openUrl` 用了却没声明，直接失败；跳外链用 `host.openUrl(url)`，不要用 `window.open`。
4. **`ui` 里塞了 DOM/函数/Date** → 弹窗报「弹窗ui只能保存JSON数据」。
5. **弹窗在 `await` 之后才触发** → 打开失败；必须从原始点击同步触发 `redraw()`。
6. **`mount` 里没返回清理函数** → 定时器、拖拽监听越积越多。
7. **改 `state` 不通过 `update`** → 不持久化、不重绘。
8. **在模块顶层访问 `document` / 发请求** → 导入或加载时报错。
9. **用了外部 CDN 脚本 / 字体 URL** → 不可控，尽量内联；大字体让 JSON 膨胀（额度卡片内嵌字体就有 470 KB）。
10. **`surface === 'modal'` 时还去画主视图** → 弹窗里出现两份内容；`mount` 顶部先判断 `surface`。
11. **在 `state` 里存 `generated_at` 之外还存整个大响应** → 存储膨胀；只存展示需要的字段。
12. **JSON 里 `sourceCode` 的换行/引号** → 用 `json.dump` 生成，别手拼。

## 7. 交付清单

- [ ] `cards/<name>/card.ai-card.json`
- [ ] `cards/<name>/README.md`：卡片做什么、数据源、需要的权限、已知限制、页问实测版本
- [ ] `python3 tools/validate_card.py` 通过
- [ ] `tools/preview.html` 里渲染、交互、弹窗、刷新保留都跑过
- [ ] 页问 Tabbit 实际导入过
- [ ] 更新仓库根 `README.md` 的卡片目录表

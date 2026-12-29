# `sourceCode` 运行时接口（给写卡片的人 / Agent）

> 依据：页问 Tabbit 2.1.42.0 导出的真实卡片源码（1,399 行，含一份通用壳）。
> 通用壳不用自己写 —— 从 [`templates/minimal-card.json`](../templates/minimal-card.json) 或额度卡片的 `sourceCode` 里原样保留，**只改 `CSS` 和 `mount(ctx)`**。

## 1. 模块约定

```js
export default class Card extends HTMLElement { ... }
```

- 单文件 ES module，**默认导出**一个继承 `HTMLElement` 的类。
- 页问会：创建这个自定义元素 → 赋给它 `tabbitHost`（宿主对象）→ 调用它的生命周期。
- 卡片用 Shadow DOM 渲染（模板里的壳已经 `attachShadow({ mode: 'open' })`）。
- 壳在每次重绘时：`shadowRoot.replaceChildren(style, <section class="card">)`，然后调用 `mount(ctx)` 往里填内容。
- **不要**在模块顶层做副作用（`document.querySelector`、定时器、网络请求）；只定义常量和函数，逻辑都放进 `mount`。
- `mount(ctx)` 可以返回一个清理函数（每次重绘前调用），定时器、拖拽监听要在这里释放。

## 2. 宿主对象 `host`（壳通过 `this.host` 拿到）

| 成员 | 说明 |
|---|---|
| `host.ctx` | `{ surface: 'card' \| 'modal', size: '3x3' \| '6x3' \| '3x6' \| '6x6', colors }`，`colors` 原样传给 `mount` 的 `ctx.colors` |
| `host.storage.get(key)` | 返回 `{ entry: { key, value } \| null }`；壳用它读写 `state`（key 固定 `'state'`） |
| `host.storage.set(key, value)` | 写入并返回 `{ entry: { key, value } }`；会触发 `tabbit:storage-change` 事件通知其他表面 |
| `host.requestJson(payload)` | 唯一合法的网络入口，见第 5 节 |
| `host.openModal()` | 打开弹窗（壳替你调用，别自己在卡片里调） |
| `host.closeModal()` | 关闭弹窗 |
| `host.openUrl(url)` | 用浏览器打开外部链接（要 `bridge` 里有 `openUrl`）；调用后用 `.catch()` 处理失败，或 try/catch |
| `host.fetchData(id, params?)` | 读取平台预置的数据源，没见过实际例子；普通卡片用不到 |

## 3. `mount(ctx)` 的 `ctx` 参数

模板里的壳会把下面这些传进来（按字母序）：

| 字段 | 类型 | 用途 |
|---|---|---|
| `root` | `HTMLElement` | `<section class="card">`，你的 UI 往这里放 |
| `el` | `(tag, attrs?, ...children) => Element` | 建 DOM 的小工具：`onclick` 这类 `on*` 属性自动变事件监听，子节点可以是字符串 |
| `state` | object | 持久化状态（来自 `storage` 的 `'state'`），初始 `{}` |
| `ui` | object | 临时 UI 状态（不落盘）；弹窗路由也放这里，**必须可 JSON 序列化**（不能放 DOM、函数、Date 对象或循环引用） |
| `update(fn)` | `(s) => nextState` → Promise | 改 `state` 并持久化、重绘。`fn` 里拿到旧 state，**返回新的整个对象**（浅拷贝） |
| `commit(fn, next)` | | 底层版本，返回 Promise；一般只用 `update` |
| `redraw()` | `() => void` | 立刻重绘（改了 `ui` 之后调用） |
| `pending` | boolean | 是否正在保存 |
| `surface` | `'card' \| 'modal'` | 当前是首页卡片还是弹窗 |
| `size` | string | 当前卡片尺寸 |
| `host` | object | 宿主对象（上面第 2 节） |
| `requestData(input)` | `(payload) => Promise<any>` | 包了 `host.requestJson` 的便捷封装：校验 `ok` 和 2xx，返回 `data`；失败抛 `Error('HTTP xxx')` |
| `fetchSource(id, params?)` | | 包了 `host.fetchData` 的便捷封装；普通卡片用不到 |
| `day()` | `() => 'YYYY-MM-DD'` | 本地日期字符串 |
| `percent(v, t?)` | | 百分比工具，模板里定义 |
| `modalContent(node)` | `(node) => node` | **给节点打上弹窗标记**（`data-v59-modal-content`）。壳看到这个标记就知道要进弹窗模式 |
| `closeModal()` | `() => void` | 关闭弹窗 |
| `panel({title, body, actions, onBack})` | | 弹窗里常用的标准面板；`actions` 形如 `[{label, onClick, primary?, disabled?}]` |
| `editor({title, draft, fields, onSave, onBack, submitLabel})` | | 标准表单编辑器；`fields` 形如 `[{key, label, type: 'text'/'number'/'select'/'textarea'/'checkbox', ...}]` |
| `uid()` | `() => string` | 生成唯一 id |
| `runAsync(key, work)` | `(key, () => Promise) => Promise<boolean>` | 以 `ui.jobs[key]`（`loading`/`ok`/`error`）跟踪一个异步任务并自动重绘 |
| `icon(id, options?)` | 仅壳注入 | 图标；额度卡用的是 Tabler 图标（内嵌 SVG 映射），模板里不依赖它 |
| `colors` / `onColorsChanged(fn)` | | 宿主颜色对象 / 订阅颜色变化（高级用法，模板未用） |

### 最小 `mount` 示例（来自 `templates/minimal-card.json`）

```js
function mount(ctx){
  const {root, el, state, update, surface} = ctx;
  if(surface!=='card')return ()=>{};
  const count=Number(state.count)||0;
  root.append(el('div',{class:'demo'},
    el('div',{class:'demo-title'},'示例卡片'),
    el('div',{class:'demo-count'},'已点击 '+count+' 次'),
    el('button',{class:'demo-btn',type:'button',
      onclick:()=>update(s=>({...s,count:(Number(s.count)||0)+1}))},'点我 +1')
  ));
  return ()=>{};
}
```

## 4. 状态与存储

- 壳把整个 `state` 对象存在 `host.storage` 的 `'state'` 键下；`ctx.update(fn)` 做完 `set` 后会重绘。
- `state` 里放**可 JSON 序列化的数据**（字符串、数字、布尔、数组、普通对象）。
- 首次加载时 `state` 是 `{}`；记得给默认值。
- 想在弹窗和主卡片之间传数据，用 `state` 或 `ui`（壳会同步 `ui` 的 JSON 副本过去）。
- 其他表面改了存储会派发 `tabbit:storage-change`（`event.detail.keys` 是变化的键名数组），壳已经处理弹窗路由的同步；你自己的跨表面同步可以监听它。

## 5. 网络：`host.requestJson`

```js
const res = await host.requestJson({ url, method: 'GET' });
// res = { status, ok, data }   —— data 是解析后的 JSON（或文本）
```

**硬约束（实测 Tabbit 2.1.42.0-1）：**

- payload **只允许** `url`、`method`、`body` 三个键；多一个（例如 `headers`）直接报 `invalid_payload`。
- **不能带自定义请求头**，没有 `Authorization`，也没有 cookie —— 数据源必须匿名可读。
- 宿主固定发：`Accept: application/json`；有 `body` 时补 `Content-Type: application/json`；`credentials: "omit"`；`redirect: "error"`。
- 目标 origin 必须在 `artifact.manifest.permissions.network.origins` 里，方法在 `methods` 里。
- 返回的 `res.ok` 为 false 时要自己处理错误（`ctx.requestData` 会替你抛 `Error('HTTP <status>')`）。
- 每次读数据都直接读公网；GitHub raw / jsDelivr 有 CDN 缓存，延迟可能到十几分钟。额度卡的做法是同时请求三个地址 + 加 `?t=Date.now()` 防本地缓存，并在快照超过 60 秒时才重新取。
- 服务器看到的请求头由宿主决定（`Accept: application/json`，其余由浏览器补全，例如 `Accept-Encoding`）。个别接口对缺少压缩头的请求返回 406（aihot.news 实测如此）；在页问里正常，自己用 `curl` 调试时加 `--compressed`。

## 6. 弹窗（详情页）

额度卡的做法（也是推荐做法）：

1. 在 `ui` 里放一个可序列化的「当前视图」描述，比如 `ui.view = { kind: 'detail', key }`。
2. 点击回调里改 `ui` 然后 `ctx.redraw()` —— **不要先 `await` 再触发**，弹窗要求从原始点击里打开。
3. 你的 `render()` 里：`if (surface === 'modal' || ui.view) { const node = 你的视图节点; if (node) { root.append(ctx.modalContent(node)); return; } }`
4. 壳（`class Card`）发现 `root` 里有 `data-v59-modal-content` 标记，就自动 `openModal()` 并把 `ui` 的 JSON 副本传到弹窗表面；弹窗里的 `render()` 会以 `surface === 'modal'` 再跑一遍。
5. 弹窗里点「关闭」→ `ctx.closeModal()`；`ui.view` 清空、`redraw()` 回到主视图。

`ui` 里绝不能塞 DOM 节点、函数、`Date` 或循环引用，否则会报「弹窗ui只能保存JSON数据」。

## 7. 主题与样式

宿主给卡片元素注入了一组 CSS 变量，Shadow DOM 里直接用：

| 变量 | 含义 |
|---|---|
| `--tabbit-card-primary` | 主色 |
| `--tabbit-card-secondary` | 次色 |
| `--tabbit-card-foreground` | 正文色 |
| `--tabbit-card-muted` | 次要文字色 |
| `--tabbit-card-background` | 卡片背景 |
| `--tabbit-card-on-primary` | 主色上的文字色 |

写样式时用 `var(--tabbit-card-xxx, 兜底值)`，这样本地预览（没有宿主注入）也能看。尺寸用容器查询（`container: card / size`）或者 `root` 上的 `data-surface` 区分 `card` / `modal`。

## 8. 壳里自带的几个全局变量（改 `mount` 时别删）

- `COLOR_CSS`、`CSS`、`INFRA_CSS`：三段样式，壳在 `render()` 里拼进 `<style>`。`CSS` 是你该改的那段。
- `V62_DEFAULT_SOURCE`：置 `null`；模板保留它是因为壳的 `fetchSource` 引用了它。
- `MODAL_*_KEY`、`modalToken`、`modalUiCopy`：弹窗路由用的工具，别删。
- `class Card extends HTMLElement`：通用壳，**整段保留**。

## 9. 本地预览器模拟了什么、没模拟什么

[`tools/preview.html`](../tools/preview.html) 模拟了：

- 自定义元素注册 + `tabbitHost` 赋值 + 存储（`localStorage`）+ `tabbit:storage-change` 广播
- `requestJson`：同样的字段白名单校验（多传 `headers` 会抛 `invalid_payload`）+ origin allowlist 校验 + 示例数据/真实请求两种模式
- `openModal` / `closeModal`：一个覆盖层 + 第二个弹窗表面实例，走同一套 `__v59_modal_*` 存储键
- `openUrl`：不真开窗口，只在日志里记录会被打开的地址
- 主题 CSS 变量（固定一组示例颜色）

没模拟 / 与真实宿主可能不同：

- 真实的首页网格尺寸、字体、宿主菜单；尺寸只是近似比例
- 宿主的页面级 CSP、真实错误码文案、权限弹窗
- 真实存储实现（IndexedDB 等）与容量限制

所以：**预览通过 ≠ 导入一定成功**，最终以页问里的效果为准。

# tabbit-cards · 页问 Tabbit 首页卡片合集

给 [页问 Tabbit](https://www.tabbit.com/) 浏览器首页用的 **AI 卡片** 与 **妙用** 合集：每张卡片是一个可直接导入的 JSON 文件，配一份说明；仓库里的 [docs/](docs/) 写给 Agent 看，照着做就能从零做出一张新卡片。

- 卡片清单见下方「卡片目录」
- 妙用（Tabbit 的本地小应用）先放在 [magic/](magic/)，成熟一个收一个
- 卡片的文件格式、运行时 API、容易踩的坑都是**从页问导出的真实卡片里逐行整理**出来的，不是官方文档；版本变化时以实际导入效果为准

## 卡片目录

| 卡片 | 用途 | 依赖 | 文件 |
|---|---|---|---|
| **AI 额度速览** `quota-monitor` | 在首页用进度条汇总多个 AI 订阅（火山方舟、ChatGPT、Antigravity、OpenCode Go、阿里云百炼……）的已用百分比与重置时间 | 一个公开的 [quota-feed](https://github.com/mslclaw/quota-feed) 数据地址（或手动粘贴 JSON） | [`cards/quota-monitor/card.ai-card.json`](cards/quota-monitor/card.ai-card.json) |
| **AIHOT 情报站** `aihot` | 首页卡片看 AIHOT 的精选、热点、AI 模型榜和各家额度重置监控，点条目跳转 aihot.news | 无（直连 aihot.news 公开接口；内置离线快照兜底） | [`cards/aihot/card.ai-card.json`](cards/aihot/card.ai-card.json) |
| **示例卡片（最小骨架）** `minimal-card` | 模板：一个按钮、计数持久化、显示日期。做新卡片时从它改 | 无 | [`templates/minimal-card.json`](templates/minimal-card.json) |

## 快速开始：装上额度监控卡片

1. 下载 [`cards/quota-monitor/card.ai-card.json`](cards/quota-monitor/card.ai-card.json)。
2. 告诉卡片去哪读数据 —— 把里面的 `YOUR_GITHUB_USER` 换成你自己的 GitHub 用户名（quota-feed 仓库所在账号）：

   ```bash
   python3 tools/set_feed.py cards/quota-monitor/card.ai-card.json --owner <你的GitHub用户名>
   ```

   没有自己的 quota-feed？先看下面「没有 quota-feed 怎么办」。
3. 在页问 Tabbit（2.x）首页的卡片入口导入这份 JSON（选择文件或粘贴 JSON 文本）。`runtimeApiVersion` 为 2，导出自 Tabbit 2.1.42.0。
4. 第一次打开，卡片会**同时**读三个地址（`raw.githubusercontent.com`、`cdn.jsdelivr.net`、GitHub Contents API），谁先返回就用谁、取 `generated_at` 最新的那份。读不到时点状态条，可以直接粘贴一份 `quota.json` 顶上。

> 卡片只发匿名 GET，不带任何请求头 —— 页问的 `host.requestJson` 不支持自定义 header，所以数据源必须是**公开可读**的。

**AIHOT 情报站**不需要配置：下载 [`cards/aihot/card.ai-card.json`](cards/aihot/card.ai-card.json) 直接导入，卡片自己读 aihot.news 的公开接口，读不到时用内置快照兜底。

## 截图

| 卡片 | 预览 |
|---|---|
| AI 额度速览 | ![额度列表](cards/quota-monitor/screenshot-list.png) ![额度卡片](cards/quota-monitor/screenshot-tiles.png) |
| AIHOT 情报站 | ![首页](cards/aihot/screenshot-home.png) ![重置监控](cards/aihot/screenshot-reset.png) |

## 没有 quota-feed 怎么办

卡片接受两种数据来源：

1. **公开 JSON 地址**：自己部署一份 [quota-feed](https://github.com/mslclaw/quota-feed)（定时把各家用量写进仓库的 `data/quota.json`），然后用 `tools/set_feed.py --owner <你>` 指过去。
2. **手动粘贴**：在卡片里点状态条 → 粘贴一份符合下面结构的 JSON（存在浏览器本地，不走网络）。

```json
{
  "schema": 1,
  "generated_at": "2026-12-29T10:00:00+08:00",
  "providers": [
    {
      "id": "demo",
      "name": "示例服务",
      "plan": "个人版",
      "windows": [
        { "id": "weekly", "label": "本周", "used_percent": 42, "reset_at": "2027-01-01T08:00:00+08:00" },
        { "id": "5h", "label": "5 小时", "used_percent": 18, "reset_at": null }
      ]
    }
  ]
}
```

- `used_percent` 是**已用**百分比，0–100。
- `reset_at` 为 `null` 表示没有重置时间；时间统一带 `+08:00` 偏移。
- 某个服务取数失败时，quota-feed 会保留上一次的值并加 `"stale": true` 与 `"error"`；卡片照常显示旧值。

完整数据规范见 [`cards/quota-monitor/README.md`](cards/quota-monitor/README.md)。

## 给 Agent：从零做一张卡片

最短路径（详细版在 [docs/agent-guide.md](docs/agent-guide.md)）：

1. **先读** [docs/card-spec.md](docs/card-spec.md)（文件结构、manifest）和 [docs/runtime-api.md](docs/runtime-api.md)（`sourceCode` 里能用的 `ctx` / `host` / 主题变量）。
2. **复制骨架** [`templates/minimal-card.json`](templates/minimal-card.json)，改 `catalog`、`artifact.manifest`，在 `sourceCode` 的 `mount(ctx)` 里写 UI。
3. **校验 + 本地预览**：

   ```bash
   python3 tools/validate_card.py my-card.json
   python3 -m http.server 8791          # 然后打开 http://127.0.0.1:8791/tools/preview.html?card=../my-card.json
   ```

4. 预览通过再导入页问 Tabbit。

写卡片时的硬约束（细节和原因在 docs 里）：

- `sourceCode` 是单个 ES module，默认导出继承 `HTMLElement` 的类；样式写在 Shadow DOM 里。
- 网络只能走 `host.requestJson({url, method, body})`，**不能加 headers**，多一个字段会报 `invalid_payload`；目标域名必须在 `manifest.permissions.network.origins` 里。
- 要存数据就在 `manifest.permissions.bridge` 里加 `storage`，用 `ctx.update(fn)` 改状态，宿主会帮你持久化。
- 弹窗必须由主视图里的点击直接触发，并且 `manifest.surfaces` 要有 `modal`、`bridge` 要有 `openModal` / `closeModal`。
- 点条目跳外链用 `host.openUrl(url)`，`bridge` 里要有 `openUrl`；别用 `window.open`。

直接对 AI 说话时，可以用 [docs/prompt-template.md](docs/prompt-template.md) 里的提示词。

## 工具

| 工具 | 作用 |
|---|---|
| [`tools/validate_card.py`](tools/validate_card.py) | 校验卡片 JSON 结构、manifest、`sourceCode` 语法（需要 node）、扫明显密钥 |
| [`tools/set_feed.py`](tools/set_feed.py) | 改额度卡片的 quota-feed 数据源 owner/repo/branch/path |
| [`tools/preview.html`](tools/preview.html) | 本地预览：模拟宿主存储 / 弹窗 / `requestJson` / `openUrl`，支持示例数据离线跑；带尺寸切换。需要从仓库根目录起 HTTP 服务 |

预览示例：

```bash
python3 -m http.server 8791
# 浏览器打开：
# http://127.0.0.1:8791/tools/preview.html?card=../cards/quota-monitor/card.ai-card.json
# http://127.0.0.1:8791/tools/preview.html?card=../cards/aihot/card.ai-card.json
# http://127.0.0.1:8791/tools/preview.html?card=../templates/minimal-card.json
# 默认用「示例数据」离线跑；把「数据源」切到「真实请求」才会访问卡片里的 URL
```

## 仓库结构

```
tabbit-cards/
├── cards/                  # 能直接用的首页卡片
│   ├── quota-monitor/      # 每张卡一个目录：卡片 JSON + README + 截图
│   └── aihot/              # AIHOT 情报站
├── magic/                  # 妙用（Tabbit 本地小应用）合集，先占位
├── templates/              # 起步模板
├── tools/                  # 校验 / 改数据源 / 本地预览
├── docs/                   # 给 Agent 和开发者的规格与指南
└── LICENSE
```

## 新增一张卡片的提交清单

- [ ] 放 `cards/<name>/card.ai-card.json` + `cards/<name>/README.md`（说明、数据源、权限、限制）
- [ ] `python3 tools/validate_card.py cards/<name>/card.ai-card.json` 通过
- [ ] 用 `tools/preview.html` 至少跑通「渲染 + 交互 + 刷新后状态保留」
- [ ] 导入页问 Tabbit 实测过一次，把版本号写进 README
- [ ] 没有硬编码个人信息、token、内网地址

## 已知边界

- 这些格式来自页问导出的卡片（`schemaVersion: 1`、`runtimeApiVersion: 2`、`renderer: "web-component"`）。页问升级后字段可能变，以实际导入为准。
- `host.requestJson` 只接受 `{url, method, body}`；宿主固定 `Accept: application/json`、`credentials: "omit"`、`redirect: "error"`。
- 个别数据接口对缺少 `Accept-Encoding` 的请求返回 406（aihot.news 即如此）；浏览器/宿主自带压缩头不受影响，`curl` 调试请加 `--compressed`。
- 数据源必须有公网 HTTPS、匿名可读；私有仓库读不到。
- raw.githubusercontent / jsDelivr 有几分钟 CDN 缓存（最坏约 15 分钟延迟），卡片本身也只在本地快照超过 60 秒时才重新取数。

## 许可

本仓库的文档和工具是 MIT（见 [LICENSE](LICENSE)）。
额度卡片内嵌了两份第三方资源，各自的原许可声明写在该卡片的 `sourceCode` 头部注释里：Inter 字体（SIL Open Font License 1.1）、Tabler Icons（MIT）。

#!/usr/bin/env python3
"""校验页问 Tabbit「AI 卡片」JSON 文件的结构与常见坑。

用法：
    python3 tools/validate_card.py cards/quota-monitor/card.ai-card.json
    python3 tools/validate_card.py *.json          # 可一次校验多个

退出码：0 全部通过；1 有错误。
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

KNOWN_SIZES = {"3x3", "6x3", "3x6", "6x6"}
KNOWN_BRIDGE = {"storage", "openModal", "closeModal", "requestJson", "openUrl", "fetchData"}
KNOWN_METHODS = {"GET", "POST", "PUT", "PATCH", "DELETE"}
SECRET_PATTERNS = [
    (re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"), "GitHub token"),
    (re.compile(r"github_pat_[A-Za-z0-9_]{20,}"), "GitHub fine-grained token"),
    (re.compile(r"sk-[A-Za-z0-9_-]{20,}"), "API key (sk-...)"),
    (re.compile(r"AKIA[0-9A-Z]{16}"), "AWS access key"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), "private key"),
    (re.compile(r"Authorization\s*[:=]\s*['\"]?Bearer\s+\S+", re.I), "Authorization header"),
]


class Report:
    def __init__(self, path: Path):
        self.path = path
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def err(self, msg: str) -> None:
        self.errors.append(msg)

    def warn(self, msg: str) -> None:
        self.warnings.append(msg)

    def check(self, cond: bool, msg: str) -> bool:
        if not cond:
            self.err(msg)
        return cond


def check_source_syntax(src: str, rep: Report) -> None:
    node = shutil.which("node")
    if not node:
        rep.warn("未找到 node，跳过 sourceCode 语法检查（建议安装 Node.js 后再跑一次）")
        return
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / "card-source.mjs"
        f.write_text(src, encoding="utf-8")
        proc = subprocess.run([node, "--check", str(f)], capture_output=True, text=True)
        if proc.returncode != 0:
            detail = (proc.stderr or proc.stdout).strip().splitlines()
            rep.err("sourceCode 语法错误：\n    " + "\n    ".join(detail[-6:]))


def validate(path: Path) -> Report:
    rep = Report(path)
    try:
        raw = path.read_text(encoding="utf-8")
        data = json.loads(raw)
    except Exception as exc:  # noqa: BLE001
        rep.err(f"不是合法 JSON：{exc}")
        return rep

    if not isinstance(data, dict):
        rep.err("顶层必须是对象")
        return rep

    rep.check(data.get("schemaVersion") == 1, "schemaVersion 应为 1")
    rep.check(data.get("kind") == "ai-card", "kind 应为 \"ai-card\"")

    catalog = data.get("catalog")
    if isinstance(catalog, dict):
        rep.check(bool(catalog.get("title")), "catalog.title 不能为空")
        if catalog.get("description") == "":
            rep.warn("catalog.description 为空，导入列表里只有标题")
        if not isinstance(catalog.get("tags", []), list):
            rep.err("catalog.tags 应为字符串数组")
        icon = catalog.get("icon")
        if icon is not None and not isinstance(icon, dict):
            rep.err("catalog.icon 应为对象，如 {\"kind\":\"text\",\"value\":\"A\"}")
    else:
        rep.err("缺少 catalog 对象")
        catalog = {}

    artifact = data.get("artifact")
    if not isinstance(artifact, dict):
        rep.err("缺少 artifact 对象")
        return rep

    rep.check(isinstance(artifact.get("version"), str) and bool(artifact.get("version")),
              "artifact.version 应为版本字符串（如 1.0.0）")
    rep.check(artifact.get("runtimeApiVersion") == 2, "artifact.runtimeApiVersion 应为 2")
    rep.check(artifact.get("renderer") == "web-component", "artifact.renderer 应为 \"web-component\"")

    manifest = artifact.get("manifest")
    if not isinstance(manifest, dict):
        rep.err("缺少 artifact.manifest 对象")
        manifest = {}

    surfaces = manifest.get("surfaces")
    if isinstance(surfaces, dict):
        card = surfaces.get("card")
        if not isinstance(card, dict):
            rep.err("manifest.surfaces.card 缺失")
        elif card.get("renderer") != "web-component":
            rep.err("manifest.surfaces.card.renderer 应为 \"web-component\"")
        if "modal" in surfaces:
            m = surfaces["modal"]
            if not isinstance(m, dict) or m.get("renderer") != "web-component":
                rep.err("manifest.surfaces.modal.renderer 应为 \"web-component\"")
    else:
        rep.err("manifest.surfaces 缺失")

    mcat = manifest.get("catalog")
    if isinstance(mcat, dict):
        supported = mcat.get("supportedSizes")
        default = mcat.get("defaultSize")
        if not isinstance(supported, list) or not supported:
            rep.err("manifest.catalog.supportedSizes 应为非空数组")
            supported = []
        for s in supported:
            if s not in KNOWN_SIZES:
                rep.warn(f"supportedSizes 含未知尺寸 {s!r}（已知：{sorted(KNOWN_SIZES)}）")
        rep.check(default in supported if supported else False,
                  "manifest.catalog.defaultSize 必须在 supportedSizes 里")
    else:
        rep.err("manifest.catalog 缺失")

    perms = manifest.get("permissions")
    bridge: list = []
    if isinstance(perms, dict):
        bridge = perms.get("bridge", [])
        if not isinstance(bridge, list):
            rep.err("manifest.permissions.bridge 应为数组")
            bridge = []
        for name in bridge:
            if name not in KNOWN_BRIDGE:
                rep.warn(f"bridge 含未记录的能力 {name!r}（已见：{sorted(KNOWN_BRIDGE)}）")
        for need in ("openModal", "closeModal"):
            if isinstance(surfaces, dict) and "modal" in surfaces and need not in bridge:
                rep.err(f"声明了 surfaces.modal 但 bridge 里没有 {need}")
        net = perms.get("network")
        if net is not None:
            if not isinstance(net, dict):
                rep.err("manifest.permissions.network 应为对象")
            else:
                rep.check(net.get("schemaVersion") == 1, "permissions.network.schemaVersion 应为 1")
                mode = net.get("mode")
                if mode == "allowlist":
                    origins = net.get("origins")
                    if not isinstance(origins, list) or not origins:
                        rep.err("network.mode=allowlist 时 origins 必须是非空数组")
                    else:
                        for o in origins:
                            if not isinstance(o, str) or not re.match(r"^https://[^/\s]+$", o):
                                rep.err(f"origin 应形如 https://host（不带路径），实际：{o!r}")
                elif mode == "any-https":
                    rep.warn("network.mode=any-https 较宽；新版卡片建议改用 allowlist 只列需要的域名")
                else:
                    rep.warn(f"未知的 network.mode：{mode!r}")
                methods = net.get("methods", [])
                if not isinstance(methods, list):
                    rep.err("network.methods 应为数组")
                else:
                    for m in methods:
                        if m not in KNOWN_METHODS:
                            rep.err(f"network.methods 含未知方法 {m!r}")
    else:
        rep.err("manifest.permissions 缺失（读网络或存本地都需要声明）")

    storage = manifest.get("storage")
    if storage is not None:
        if not isinstance(storage, dict) or storage.get("schemaVersion") != 1:
            rep.err("manifest.storage.schemaVersion 应为 1")

    src = artifact.get("sourceCode")
    if not isinstance(src, str) or len(src) < 50:
        rep.err("artifact.sourceCode 为空或过短")
        src = ""
    else:
        if "export default class" not in src or "extends HTMLElement" not in src:
            rep.err("sourceCode 应导出继承 HTMLElement 的默认类（export default class Card extends HTMLElement）")
        if "host.requestJson" in src and "requestJson" not in bridge:
            rep.err("sourceCode 调用了 host.requestJson，但 manifest.permissions.bridge 没声明 requestJson")
        if "host.storage" in src and "storage" not in bridge:
            rep.err("sourceCode 用了 host.storage，但 manifest.permissions.bridge 没声明 storage")
        if re.search(r"\bheaders\s*:", src) and "requestJson" in src:
            rep.warn("sourceCode 里出现了 headers：host.requestJson 只接受 {url, method, body}，多一个键会报 invalid_payload")
        check_source_syntax(src, rep)
        for pat, label in SECRET_PATTERNS:
            if pat.search(raw):
                rep.err(f"卡片里疑似包含 {label}，不要发布任何凭据")

    size_kb = len(raw.encode("utf-8")) / 1024
    if size_kb > 1024:
        rep.warn(f"卡片 JSON 体积 {size_kb:.0f} KB，偏大（内嵌字体/资源会拖慢导入）")
    return rep


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__.strip())
        return 2
    bad = 0
    for arg in argv:
        path = Path(arg)
        if not path.exists():
            print(f"✗ {path}：文件不存在")
            bad += 1
            continue
        rep = validate(path)
        status = "✓ 通过" if not rep.errors else "✗ 未通过"
        print(f"{status}  {path}")
        for w in rep.warnings:
            print(f"  ⚠ {w}")
        for e in rep.errors:
            print(f"  ✗ {e}")
        if rep.errors:
            bad += 1
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

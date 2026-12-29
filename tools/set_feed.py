#!/usr/bin/env python3
"""把额度监控卡片里的数据源 owner 改成你自己的 GitHub 用户名。

卡片里有一段可配置常量：
    const QUOTA_FEED={owner:'YOUR_GITHUB_USER',repo:'quota-feed',branch:'main',path:'data/quota.json'};

用法：
    python3 tools/set_feed.py cards/quota-monitor/card.ai-card.json --owner your-github-name
    python3 tools/set_feed.py card.ai-card.json --owner your-github-name --repo quota-feed \
        --branch main --path data/quota.json -o my-card.json

改完后建议再跑一次 tools/validate_card.py。
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

PATTERN = re.compile(
    r"const QUOTA_FEED=\{owner:'[^']*',repo:'[^']*',branch:'[^']*',path:'[^']*'\};"
)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("card", help="卡片 JSON 路径")
    ap.add_argument("--owner", required=True, help="GitHub 用户名（quota-feed 仓库所在账号）")
    ap.add_argument("--repo", default="quota-feed")
    ap.add_argument("--branch", default="main")
    ap.add_argument("--path", default="data/quota.json")
    ap.add_argument("-o", "--output", help="输出路径（默认原地改写）")
    args = ap.parse_args()

    card_path = Path(args.card)
    data = json.loads(card_path.read_text(encoding="utf-8"))
    src = data["artifact"]["sourceCode"]

    found = PATTERN.findall(src)
    if len(found) != 1:
        print(f"✗ 在 sourceCode 里找到 {len(found)} 处 QUOTA_FEED 配置（期望 1 处）。这个脚本只适用于额度监控卡片。")
        return 1

    new_line = (
        "const QUOTA_FEED={owner:'%s',repo:'%s',branch:'%s',path:'%s'};"
        % (args.owner, args.repo, args.branch, args.path)
    )
    data["artifact"]["sourceCode"] = PATTERN.sub(new_line, src)

    out_path = Path(args.output) if args.output else card_path
    out_path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"✓ 已写入 {out_path}")
    print(f"  数据源：{args.owner}/{args.repo}@{args.branch} → {args.path}")
    print("  三个读取地址：")
    print(f"    https://raw.githubusercontent.com/{args.owner}/{args.repo}/{args.branch}/{args.path}")
    print(f"    https://cdn.jsdelivr.net/gh/{args.owner}/{args.repo}@{args.branch}/{args.path}")
    print(f"    https://api.github.com/repos/{args.owner}/{args.repo}/contents/{args.path}?ref={args.branch}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

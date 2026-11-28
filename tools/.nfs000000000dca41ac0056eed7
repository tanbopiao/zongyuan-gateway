#!/usr/bin/env python3
"""枢纽网关 · 命令行工具

用法：
  python tools/zongyuan_gateway.py stats   <ledger.json>   造册：通行簿清点
  python tools/zongyuan_gateway.py digest  <ledger.json>   摘要：SHA-256
  python tools/zongyuan_gateway.py replay  <ledger.json>   重放：输出裁决序 JSON

通行簿文件为裁决记录数组，每条 {"seq","path","route","verdict"}，按序追加。
"""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from zongyuan_gateway import ALLOW, DENY, Gateway, GatewayError  # noqa: E402


def load_gateway(path):
    with open(path, encoding="utf-8") as fh:
        entries = json.load(fh)
    gw = Gateway()
    for entry in entries:
        if entry.get("route"):
            gw.register(entry["path"], entry["route"],
                        prefix=not entry["path"].endswith(entry["route"]) and entry.get("prefix", False))
        gw._ledger.append(dict(entry))  # 重建留痕（含拒绝记录）
    return gw


def cmd_stats(args):
    print(json.dumps(load_gateway(args.ledger).stats(), ensure_ascii=False, indent=2))


def cmd_digest(args):
    print(load_gateway(args.ledger).digest())


def cmd_replay(args):
    print(json.dumps(load_gateway(args.ledger).replay(), ensure_ascii=False, indent=2))


def main():
    parser = argparse.ArgumentParser(description="枢纽网关 · 路由网关内核")
    sub = parser.add_subparsers(dest="command", required=True)

    for name, func, help_text in (
        ("stats", cmd_stats, "造册：通行簿清点"),
        ("digest", cmd_digest, "摘要：SHA-256"),
        ("replay", cmd_replay, "重放：输出裁决序 JSON"),
    ):
        p = sub.add_parser(name, help=help_text)
        p.add_argument("ledger")
        p.set_defaults(func=func)

    args = parser.parse_args()
    try:
        args.func(args)
    except GatewayError as exc:
        print(f"门不合制：{exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

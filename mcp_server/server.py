"""枢纽网关 MCP 服务器（stdio）：路由网关内核的 MCP 工具面。

工具面八件：
  register_route  注册路由：精确/前缀分册，重复注册即拒
  match_route     匹配路由：精确优先，前缀取最长；无册可依得 null
  handle_path     过门裁决：在册放行、默认拒绝，裁决一律留痕
  ledger_view     通行簿：只追加留痕副本
  replay_ledger   重放：按通行簿逐位重建裁决序
  digest          摘要：SHA-256(canonical 通行簿)，篡改现形
  stats           造册：路由数与放行/拒绝计数
  describe        自述：网关角色与规模

状态：进程内持有网关正本（单服务器持有，勿并行手改）；
通行簿随进程累积，进程退出即散——内核无持久化契约，门面如实继承。
依赖：mcp>=1.0（仅本门面需要，内核保持纯标准库）。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mcp.server.fastmcp import FastMCP

from zongyuan_gateway import Gateway, GatewayError

mcp = FastMCP("zongyuan-gateway")

_gateway = Gateway()


@mcp.tool()
def register_route(path: str, route: str, prefix: bool = False) -> dict:
    """注册路由：路径须以 / 开头；prefix=True 注册前缀路由。重复注册即拒。"""
    return _gateway.register(path, route, prefix=prefix)


@mcp.tool()
def match_route(path: str) -> dict:
    """匹配路由：精确优先于前缀，前缀取最长者；未注册返回 {"route": null}。"""
    return {"route": _gateway.match(path)}


@mcp.tool()
def handle_path(path: str) -> dict:
    """过门：在册者放行，未注册路径默认拒绝；裁决留痕并返回。"""
    verdict = _gateway.handle(path)
    entry = _gateway.ledger()[-1]
    return {"seq": entry["seq"], "path": path, "verdict": verdict}


@mcp.tool()
def ledger_view() -> list:
    """通行簿：只追加留痕副本（seq/path/route/verdict）。"""
    return _gateway.ledger()


@mcp.tool()
def replay_ledger() -> list:
    """重放：从空状态按通行簿重演，逐位重建裁决序。"""
    return _gateway.replay()


@mcp.tool()
def digest() -> str:
    """摘要：SHA-256(canonical 通行簿)；簿上一字被改必现形。"""
    return _gateway.digest()


@mcp.tool()
def stats() -> dict:
    """造册清点：精确/前缀路由数、通行条数、放行与拒绝计数。"""
    return _gateway.stats()


@mcp.tool()
def describe() -> dict:
    """自述：网关名称、角色与当前规模。"""
    return _gateway.describe()


def main():
    mcp.run()


if __name__ == "__main__":
    main()

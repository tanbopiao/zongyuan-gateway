"""枢纽网关 · MCP 门面回归（注册/过门/留痕/重放/摘要经门面走通）

门面工具经 @mcp.tool() 装饰仍可直接调用（FastMCP 返回原函数）。
mcp SDK 缺失时整组跳过，内核测试保持 mcp 无关。
"""

import unittest

try:
    import mcp  # noqa: F401
    HAS_MCP = True
except ImportError:
    HAS_MCP = False


@unittest.skipUnless(HAS_MCP, "mcp SDK 不可用，跳过门面回归")
class McpFacadeDomain(unittest.TestCase):
    """门面域：经 MCP 工具面走通注册、匹配、过门、留痕、重放、摘要全链。"""

    def setUp(self):
        import mcp_server.server as srv
        srv._gateway = srv.Gateway()
        self.srv = srv

    def test_register_and_match(self):
        r = self.srv.register_route(path="/api", route="api-route", prefix=True)
        self.assertEqual(r, {"path": "/api", "route": "api-route", "prefix": True})
        self.assertEqual(self.srv.match_route(path="/api/users")["route"], "api-route")
        self.assertIsNone(self.srv.match_route(path="/other")["route"])

    def test_duplicate_register_rejected(self):
        self.srv.register_route(path="/api", route="一", prefix=True)
        with self.assertRaises(self.srv.GatewayError):
            self.srv.register_route(path="/api", route="二", prefix=True)

    def test_handle_default_deny_and_ledger(self):
        self.srv.register_route(path="/open", route="门")
        self.assertEqual(self.srv.handle_path(path="/open")["verdict"], "放行")
        self.assertEqual(self.srv.handle_path(path="/nope")["verdict"], "拒绝")
        book = self.srv.ledger_view()
        self.assertEqual([e["verdict"] for e in book], ["放行", "拒绝"])
        self.assertEqual([e["seq"] for e in book], [1, 2])

    def test_replay_and_digest(self):
        self.srv.register_route(path="/a", route="甲")
        self.srv.handle_path(path="/a")
        self.srv.handle_path(path="/b")
        self.assertEqual(self.srv.replay_ledger(), self.srv.ledger_view())
        self.assertEqual(len(self.srv.digest()), 64)

    def test_stats_and_nonstr_path(self):
        self.srv.register_route(path="/a", route="甲")
        self.srv.handle_path(path="/a")
        self.srv.handle_path(path="/x")
        s = self.srv.stats()
        self.assertEqual((s["allowed"], s["denied"]), (1, 1))
        with self.assertRaises(self.srv.GatewayError):
            self.srv.handle_path(path=None)  # 非字符串路径拒以 GatewayError


if __name__ == "__main__":
    unittest.main()

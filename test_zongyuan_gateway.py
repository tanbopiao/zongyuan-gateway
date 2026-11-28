"""枢纽网关 · 五域回归（路由/匹配/拒绝/日志/摘要）

回归铁律见 regression.md。全部夹具现场构筑，不依赖外部服务。
"""

import hashlib
import json
import unittest

from zongyuan_gateway import ALLOW, DENY, Gateway, GatewayError


class RouteDomain(unittest.TestCase):
    """路由域：注册制——精确与前缀分册，重复注册即拒。"""

    def test_register_exact(self):
        gw = Gateway()
        gw.register("/health", "体检门")
        self.assertEqual(gw.match("/health"), "体检门")

    def test_register_prefix(self):
        gw = Gateway()
        gw.register("/api/", "总门", prefix=True)
        self.assertEqual(gw.match("/api/users"), "总门")

    def test_duplicate_registration_rejected(self):
        gw = Gateway()
        gw.register("/a", "一门")
        with self.assertRaises(GatewayError):
            gw.register("/a", "二门")  # 精确重复

    def test_prefix_collision_rejected(self):
        gw = Gateway()
        gw.register("/a", "精确门")
        with self.assertRaises(GatewayError):
            gw.register("/a", "前缀门", prefix=True)  # 跨册同路径也拒

    def test_bad_path_rejected(self):
        gw = Gateway()
        with self.assertRaises(GatewayError):
            gw.register("api", "门")  # 不以 / 开头
        with self.assertRaises(GatewayError):
            gw.register("/x", "")  # 空路由名


class MatchDomain(unittest.TestCase):
    """匹配域：精确优先于前缀，前缀最长者胜。"""

    def test_exact_beats_prefix(self):
        gw = Gateway()
        gw.register("/api/", "前缀门", prefix=True)
        gw.register("/api/health", "精确门")
        self.assertEqual(gw.match("/api/health"), "精确门")
        self.assertEqual(gw.match("/api/users"), "前缀门")

    def test_longest_prefix_wins(self):
        gw = Gateway()
        gw.register("/api/", "总门", prefix=True)
        gw.register("/api/v2/", "二版门", prefix=True)
        self.assertEqual(gw.match("/api/v2/users"), "二版门")
        self.assertEqual(gw.match("/api/v1/users"), "总门")

    def test_unmatched_returns_none(self):
        gw = Gateway()
        gw.register("/api/", "总门", prefix=True)
        self.assertIsNone(gw.match("/web/index"))

    def test_nonstring_path_rejected_as_gateway_error(self):
        gw = Gateway()
        gw.register("/api/", "总门", prefix=True)
        for bad in (None, 42, b"/api/x"):
            with self.assertRaises(GatewayError):
                gw.match(bad)  # 非字符串路径拒以 GatewayError，不撞裸异常
            with self.assertRaises(GatewayError):
                gw.handle(bad)  # 过门同样拒收且不留痕
        self.assertEqual(len(gw.ledger()), 0)


class DenyDomain(unittest.TestCase):
    """拒绝域：未注册路径默认拒绝，不静默放行。"""

    def test_unregistered_denied(self):
        gw = Gateway()
        self.assertEqual(gw.handle("/secret"), DENY)

    def test_registered_allowed(self):
        gw = Gateway()
        gw.register("/open", "公开门")
        self.assertEqual(gw.handle("/open"), ALLOW)

    def test_prefix_path_allowed(self):
        gw = Gateway()
        gw.register("/pub/", "公告门", prefix=True)
        self.assertEqual(gw.handle("/pub/notice/1"), ALLOW)

    def test_empty_registry_all_deny(self):
        gw = Gateway()
        for path in ("/a", "/b/c", "/"):
            self.assertEqual(gw.handle(path), DENY)


class LedgerDomain(unittest.TestCase):
    """日志域：只追加通行簿，序号连续；簿上一字被改，重放必现形。"""

    def test_ledger_appends_in_order(self):
        gw = Gateway()
        gw.register("/ok", "门")
        gw.handle("/ok")
        gw.handle("/no")
        book = gw.ledger()
        self.assertEqual([e["seq"] for e in book], [1, 2])
        self.assertEqual(book[0]["verdict"], ALLOW)
        self.assertEqual(book[1]["verdict"], DENY)

    def test_ledger_records_route(self):
        gw = Gateway()
        gw.register("/api/", "总门", prefix=True)
        gw.handle("/api/x")
        self.assertEqual(gw.ledger()[0]["route"], "总门")

    def test_tampered_ledger_manifests_in_replay(self):
        gw = Gateway()
        gw.register("/ok", "门")
        gw.handle("/ok")
        honest = gw.digest()
        gw._ledger[0]["verdict"] = DENY  # 簿上裁决被偷换
        self.assertNotEqual(gw.digest(), honest)  # 篡改必现形

    def test_tampered_path_manifests(self):
        gw = Gateway()
        gw.handle("/a")
        honest = gw.digest()
        gw._ledger[0]["path"] = "/b"
        self.assertNotEqual(gw.digest(), honest)


class DigestDomain(unittest.TestCase):
    """摘要域：同态同摘；重放与通行簿逐位一致。"""

    def test_digest_stable(self):
        gw = Gateway()
        gw.register("/ok", "门")
        gw.handle("/ok")
        expected = hashlib.sha256(json.dumps(
            [{"seq": 1, "path": "/ok", "route": "门", "verdict": ALLOW}],
            sort_keys=True, ensure_ascii=False, separators=(",", ":"),
        ).encode("utf-8")).hexdigest()
        self.assertEqual(gw.digest(), expected)

    def test_replay_matches_ledger(self):
        gw = Gateway()
        gw.register("/ok", "门")
        gw.register("/pub/", "公告门", prefix=True)
        gw.handle("/ok")
        gw.handle("/pub/x")
        gw.handle("/no")
        self.assertEqual(gw.replay(), gw.ledger())  # 重放逐位一致

    def test_stats_counts(self):
        gw = Gateway()
        gw.register("/ok", "门")
        gw.register("/pub/", "公告门", prefix=True)
        gw.handle("/ok")
        gw.handle("/no")
        stats = gw.stats()
        self.assertEqual(stats["exact_routes"], 1)
        self.assertEqual(stats["prefix_routes"], 1)
        self.assertEqual(stats["allowed"], 1)
        self.assertEqual(stats["denied"], 1)


if __name__ == "__main__":
    unittest.main()

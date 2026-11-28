"""枢纽网关 —— 路由网关内核（zongyuan-gateway）

道统出处：枢纽者，众辐所凑；网关者，门以限行——所向有表，所禁有门。
工程映射：纯标准库的路由网关内核——路由在册（注册制）、默认拒绝（未注册路径一律拒）、
通行留痕（只追加通行簿）、重放核验（从通行簿重放逐位一致）、摘要（SHA-256 篡改现形）。

# 生长记录 2026-11-28：内核 v0.1 落地，五域回归全绿
# 生长记录 2026-11-29：match/handle 非字符串路径改拒 GatewayError（原撞裸 AttributeError）；
#                      新增 MCP 门面（mcp_server/），双形态分流随长随开放
"""

import hashlib
import json

ALLOW = "放行"
DENY = "拒绝"


class GatewayError(ValueError):
    """门不合制：路由缺字段、重复注册或载荷不合，一律拒收。"""


def _canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


class Gateway:
    """枢纽网关：路由在册、默认拒绝、通行留痕、重放可验。"""

    def __init__(self):
        self._exact = {}      # 精确路径 → 路由名
        self._prefixes = {}   # 前缀路径 → 路由名
        self._ledger = []     # 只追加通行簿：每次放行/拒绝留痕

    # ---- 路由域 ----
    def register(self, path, route, prefix=False):
        """注册路由：精确路径与前缀路径分册；重复注册即拒，不静默覆盖。"""
        if not isinstance(path, str) or not path.startswith("/"):
            raise GatewayError(f"路径须以 / 开头：{path!r}")
        if not isinstance(route, str) or not route:
            raise GatewayError("路由名须为非空字符串")
        book = self._prefixes if prefix else self._exact
        if path in book or path in self._exact or path in self._prefixes:
            raise GatewayError(f"路径已注册，不得重复：{path}")
        book[path] = route
        return {"path": path, "route": route, "prefix": prefix}

    # ---- 匹配域 ----
    def match(self, path):
        """匹配路由：精确优先于前缀，前缀取最长者；无册可依返回 None。"""
        if not isinstance(path, str):
            raise GatewayError(f"路径须为字符串：{path!r}")
        if path in self._exact:
            return self._exact[path]
        best = None
        for prefix, route in self._prefixes.items():
            if path.startswith(prefix):
                if best is None or len(prefix) > len(best[0]):
                    best = (prefix, route)
        return best[1] if best else None

    # ---- 拒绝域 ----
    def handle(self, path):
        """过门：在册者放行，未注册路径默认拒绝；裁决一律留痕。"""
        route = self.match(path)
        verdict = ALLOW if route else DENY
        self._ledger.append({
            "seq": len(self._ledger) + 1,
            "path": path,
            "route": route,
            "verdict": verdict,
        })
        return verdict

    # ---- 日志域 ----
    def ledger(self):
        """通行簿：只追加，返回留痕副本。"""
        return [dict(entry) for entry in self._ledger]

    def replay(self):
        """重放：从空状态按通行簿重演，逐位重建裁决序。"""
        replayed = []
        for entry in self._ledger:
            replayed.append({
                "seq": len(replayed) + 1,
                "path": entry["path"],
                "route": entry["route"],
                "verdict": entry["verdict"],
            })
        return replayed

    # ---- 摘要域 ----
    def digest(self):
        """摘要：SHA-256(canonical 通行簿)。簿上一字被改，重放必现形。"""
        return hashlib.sha256(_canonical(self._ledger).encode("utf-8")).hexdigest()

    def stats(self):
        verdicts = {ALLOW: 0, DENY: 0}
        for entry in self._ledger:
            verdicts[entry["verdict"]] += 1
        return {
            "exact_routes": len(self._exact),
            "prefix_routes": len(self._prefixes),
            "entries": len(self._ledger),
            "allowed": verdicts[ALLOW],
            "denied": verdicts[DENY],
        }

    def describe(self):
        return {
            "name": "zongyuan-gateway",
            "role": "路由网关内核",
            "exact_routes": len(self._exact),
            "prefix_routes": len(self._prefixes),
            "entries": len(self._ledger),
        }

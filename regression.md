# 回归铁律 · zongyuan-gateway

五域契约，任何改动不得破例：

| 域 | 铁律 | 用例 |
|----|------|------|
| 路由域 | 注册制：路径以 / 开头、路由名非空；重复注册即拒，跨册同路径也拒 | test_register_exact / test_duplicate_registration_rejected / test_prefix_collision_rejected |
| 匹配域 | 精确优先于前缀；前缀最长者胜；无册可依返回 None | test_exact_beats_prefix / test_longest_prefix_wins |；非字符串路径拒以 GatewayError 不撞裸异常（过门拒收不留痕）
| 拒绝域 | 未注册路径默认拒绝，不静默放行；空册全拒 | test_unregistered_denied / test_empty_registry_all_deny |
| 日志域 | 通行簿只追加、序号连续、裁决与路由如实留痕；簿上一字被改必现形 | test_ledger_appends_in_order / test_tampered_ledger_manifests_in_replay |
| 摘要域 | 同态同摘；重放与通行簿逐位一致 | test_digest_stable / test_replay_matches_ledger |

| 门面域 | MCP 工具面走通注册、匹配、过门、留痕、重放、摘要全链；mcp SDK 缺失整组跳过，内核测试保持 mcp 无关 | test_mcp_server.py |

运行：

```bash
python3 -m unittest discover -s . -p "test_*.py"
```

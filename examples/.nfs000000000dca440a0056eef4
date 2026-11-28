"""示例：注册路由、过门裁决、通行留痕、重放核验——拿到手即可跑通。"""

from zongyuan_gateway import Gateway

# 1) 注册路由：精确路径与前缀路径分册
gw = Gateway()
gw.register("/health", "体检门")
gw.register("/api/", "总门", prefix=True)
gw.register("/api/v2/", "二版门", prefix=True)

# 2) 过门裁决：精确优先于前缀，前缀最长者胜；未注册路径默认拒绝
for path in ("/health", "/api/v2/users", "/api/v1/users", "/secret"):
    verdict = gw.handle(path)
    print(f"{path} → {verdict}（{gw.match(path) or '无册可依'}）")

# 3) 通行留痕与重放核验：簿上一字被改，摘要必现形
print("通行簿：", gw.ledger())
print("重放一致：", gw.replay() == gw.ledger())
print("摘要：", gw.digest())
print("造册：", gw.stats())

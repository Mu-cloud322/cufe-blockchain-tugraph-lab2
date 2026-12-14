# -*- coding: utf-8 -*-
"""BitcoinOTC 数据分析 + 生成 TuGraph 导入 CSV。"""
import gzip
import io
import os

import pandas as pd

src = "soc-sign-bitcoinotc.csv.gz"
with gzip.open(src, "rt", encoding="utf-8") as f:
    first = [next(f) for _ in range(3)]
print("前 3 行:")
for l in first:
    print("  ", l.rstrip())

df = pd.read_csv(src, names=["src", "dst", "rating", "ts"])
print("\n形状:", df.shape)
print("列类型:\n", df.dtypes)
print("\n节点数:", len(set(df["src"]) | set(df["dst"])))
print("边数:", len(df))
print("自环:", int((df["src"] == df["dst"]).sum()))
print("重复边(src,dst):", int(df.duplicated(subset=["src", "dst"]).sum()))

print("\n评分分布:")
print(df["rating"].value_counts().sort_index().to_string())
print("\n正/零/负:")
print("  >0:", int((df["rating"] > 0).sum()),
      " =0:", int((df["rating"] == 0).sum()),
      " <0:", int((df["rating"] < 0).sum()))

outdeg = df.groupby("src").size()
indeg = df.groupby("dst").size()
print("\n出度 max/mean:", int(outdeg.max()), round(float(outdeg.mean()), 2))
print("入度 max/mean:", int(indeg.max()), round(float(indeg.mean()), 2))

received = df.groupby("dst")["rating"].agg(["count", "mean"])
print("\n被评分用户数:", len(received))
print("平均收到评分最高前5:")
print(received.sort_values("mean", ascending=False).head(5).to_string())
print("\n收到负评分数最多的前5:")
neg = df[df["rating"] < 0].groupby("dst").size().sort_values(ascending=False)
print(neg.head(5).to_string())

ts_min, ts_max = df["ts"].min(), df["ts"].max()
print("\n时间范围:", pd.to_datetime(ts_min, unit="s"), "~", pd.to_datetime(ts_max, unit="s"))

# 导出
os.makedirs("otc_import", exist_ok=True)
users = pd.DataFrame({"id": sorted(set(df["src"]) | set(df["dst"]))})
users.to_csv("otc_import/User.csv", index=False, encoding="utf-8")

edges = pd.DataFrame({
    "src": df["src"].astype("int64"),
    "dst": df["dst"].astype("int64"),
    "rating": df["rating"].astype("int32"),
    "ts": df["ts"].astype("int64"),
})
edges.to_csv("otc_import/Rate.csv", index=False, encoding="utf-8")

print("\n已导出:")
print("  otc_import/User.csv  ", len(users), "行")
print("  otc_import/Rate.csv  ", len(edges), "行")

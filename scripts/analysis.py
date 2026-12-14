# -*- coding: utf-8 -*-
"""PageRank 结果与信任评分交叉分析。"""
import gzip
import io
import json

import numpy as np
import pandas as pd

out = io.StringIO()
def p(s=""):
    out.write(str(s) + "\n")

df = pd.read_csv("soc-sign-bitcoinotc.csv.gz", names=["src", "dst", "rating", "ts"])
pr = pd.DataFrame(json.load(open("_pagerank.json", encoding="utf-8"))["result"], columns=["id", "pr"])
pr["id"] = pr["id"].astype("int64")
p(f"PageRank 行数: {len(pr)}, 校验和: {pr['pr'].sum():.6f}")

indeg = df.groupby("dst").size().rename("indeg")
outdeg = df.groupby("src").size().rename("outdeg")
avgR = df.groupby("dst")["rating"].mean().rename("avgR")
negN = df[df["rating"] < 0].groupby("dst").size().rename("negN")
posN = df[df["rating"] > 0].groupby("dst").size().rename("posN")

nodes = pd.DataFrame({"id": sorted(set(df["src"]) | set(df["dst"]))}).set_index("id")
nodes = nodes.join([indeg, outdeg, avgR, negN, posN]).fillna({"indeg": 0, "outdeg": 0, "negN": 0, "posN": 0})
g = nodes.join(pr.set_index("id"), how="left")
g["pr_rank"] = g["pr"].rank(ascending=False).astype(int)

p("\n===== 全图概况 =====")
p(f"节点 {len(g)}, 边 {len(df)}")
p(f"收到过评分的用户: {int((g['indeg'] > 0).sum())}")
p(f"PageRank 均值 {g['pr'].mean():.8f}, 最大 {g['pr'].max():.6f}, 最小 {g['pr'].min():.6f}")
p(f"最大/最小 比值: {g['pr'].max()/g['pr'].min():.1f}")
p(f"评分均值(全部) {df['rating'].mean():.3f}")

p("\n===== Top 20 by PageRank =====")
top = g.sort_values("pr", ascending=False).head(20)
p(top[["pr", "indeg", "outdeg", "avgR", "negN", "posN"]].round(4).to_string())

p("\n===== 相关性（Spearman） =====")
sub = g[g["indeg"] > 0]
def spearman(a, b):
    return a.rank().corr(b.rank())
for a, b in [("pr", "indeg"), ("pr", "outdeg"), ("pr", "avgR")]:
    r = spearman(sub[a], sub[b])
    p(f"  {a} vs {b}: {r:+.3f}")

p("\n===== 按 PageRank 分位分组 =====")
q99 = g["pr"].quantile(0.99)
q90 = g["pr"].quantile(0.90)
q50 = g["pr"].quantile(0.50)
groups = [
    ("Top 1%", g["pr"] >= q99),
    ("1%-10%", (g["pr"] < q99) & (g["pr"] >= q90)),
    ("10%-50%", (g["pr"] < q90) & (g["pr"] >= q50)),
    ("Bottom 50%", g["pr"] < q50),
]
p(f"{'分组':<12}{'人数':>6}{'平均入度':>10}{'平均出度':>10}{'平均收到评分':>13}{'负评分占比':>12}")
for name, mask in groups:
    sub2 = g[mask]
    avg_r = sub2["avgR"].mean()
    neg_ratio = sub2["negN"].sum() / max(sub2["indeg"].sum(), 1)
    p(f"{name:<12}{len(sub2):>6}{sub2['indeg'].mean():>10.2f}{sub2['outdeg'].mean():>10.2f}{avg_r:>13.3f}{neg_ratio*100:>11.1f}%")

p("\n===== 有影响力但口碑差（PR 前 10% 且平均评分为负） =====")
bad = g[(g["pr"] >= q90) & (g["avgR"] < 0)].sort_values("pr", ascending=False)
p(f"共 {len(bad)} 人")
if len(bad):
    p(bad[["pr", "pr_rank", "indeg", "avgR", "negN"]].head(10).round(4).to_string())

p("\n===== 被负评分最多 Top 10 =====")
worst = g.sort_values("negN", ascending=False).head(10)
p(worst[["negN", "indeg", "avgR", "pr", "pr_rank"]].round(4).to_string())

p("\n===== 负评分最多的用户，其 PageRank 排名分布 =====")
p(f"负评分 Top10 的平均 PR 排名: {worst['pr_rank'].mean():.0f} / {len(g)}")
p(f"全图平均 PR 排名: {g['pr_rank'].mean():.0f}")

p("\n===== 评分极值 =====")
p(f"收到 -10 最多的用户: {int(g['negN'].idxmax())} 共 {int(g['negN'].max())} 条负评分")
p(f"PageRank 第一: 用户 {int(top.index[0])}, pr={top['pr'].iloc[0]:.6f}, 入度={int(top['indeg'].iloc[0])}")

g.to_csv("_otc_analysis.csv", encoding="utf-8-sig")
open("_otc_result.txt", "w", encoding="utf-8").write(out.getvalue())
print("ok")

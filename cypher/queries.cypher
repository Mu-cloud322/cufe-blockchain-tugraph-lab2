// ============================================================
// 实验2 作业2 —— PageRank 分析 BitcoinOTC 信任网络
// 子图：otc    顶点：User(id)    边：RATE(rating, ts)
// 以下语句均已在 TuGraph 4.3.1 上实际执行，注释为真实返回结果
// ============================================================

// ---------- 1. 导入结果校验 ----------

MATCH (n:User) RETURN count(n) AS users;
// => 5881

MATCH ()-[r:RATE]->() RETURN count(r) AS edges;
// => 35592

// 确认 schema
CALL db.vertexLabels();
CALL db.edgeLabels();


// ---------- 2. PageRank ----------

// 前 20 名（20 次迭代，实测 0.18 秒）
CALL algo.pagerank(20) YIELD node, pr
RETURN node.id AS userId, pr
ORDER BY pr DESC
LIMIT 20;
// => 35 0.4373 / 2642 0.3982 / 1810 0.2853 / 2028 0.2572 / 7 0.2542 ...

// 全量导出（供本地与入度、评分做交叉分析）
CALL algo.pagerank(20) YIELD node, pr
RETURN node.id AS id, pr;
// => 5881 行


// ---------- 3. 反例核查 ----------

// 2705 只有 4 条入边，PageRank 却排第 11，看看是谁打的分
MATCH (a:User)-[r:RATE]->(b:User {id:2705})
RETURN a.id AS rater, r.rating AS rating;
// => 1386 -10 / 1810 -10 / 2691 -10 / 2704 +1
//    其中 1810 是全网第 3 名，1386 是第 24 名

// 2704 同理
MATCH (a:User)-[r:RATE]->(b:User {id:2704})
RETURN a.id AS rater, r.rating AS rating;
// => 1386 -10 / 1810 -10 / 2691 -10 / 2703 +4 / 2705 +3

// 负评分最多的用户 Top 10（只统计负分，平均分因此为负分均值）
MATCH (n:User)<-[r:RATE]-(o)
WHERE r.rating < 0
RETURN n.id AS userId, count(r) AS negCount, avg(r.rating) AS avgRating
ORDER BY negCount DESC
LIMIT 10;
// => 3744 75 -9.67 / 2028 45 -7.60 / 1383 45 -7.51 / 1810 41 -9.39 / 905 38 -7.63 ...


// ---------- 4. 已知限制 ----------

// 下面这种写法在 TuGraph 4.3.1 上会报
// CypherException: Function not implemented yet: _BuildExpandOps
// 即 CALL 之后不能再接 MATCH 展开，只能拆成两次查询后本地合并
//
// CALL algo.pagerank(20) YIELD node, pr
// MATCH (node)<-[r:RATE]-()
// RETURN node.id, pr, count(r)

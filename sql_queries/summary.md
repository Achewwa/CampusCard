# 分析

最耗时间的查询是**3.5-1**，这个查询做了交易聚合+最近门禁排序两件事。

使用**EXPLAIN ANALYZE**发现查询主要耗时集中在：

- txn 表访问：先按 card_id 查找，再对 txn_type 与 txn_time 过滤，导致扫描行数较多；

- access_event 的最近门禁计算：窗口函数 ROW_NUMBER() 触发排序与物化，增加 CPU 与临时空间开销。

# 索引优化

- 在 txn(card_id, txn_type, txn_time) 上建立复合索引，使过滤条件可下推到索引访问阶段，减少无效行扫描与回表。

```sql
CREATE INDEX idx_txn_card_type_time ON txn(card_id, txn_type, txn_time);
```

- 在 access_event(card_id, result, event_time) 上建立复合索引，使按卡号与结果筛选并按时间取最近记录的访问更高效。

```sql
CREATE INDEX idx_ae_card_result_time ON access_event(card_id, result, event_time);
```
WITH ap_counts AS (
    SELECT
        ae.access_point_id,
        COUNT(*) AS cnt
    FROM access_event ae
    WHERE ae.event_time <= '2025-12-21 23:59:59'
      AND ae.result = 'SUCCESS'
    GROUP BY ae.access_point_id
),
max_cnt AS (
    SELECT MAX(cnt) AS mx
    FROM ap_counts
)
SELECT
    ap.unit_id AS manage_unit_id,
    apc.cnt AS access_count,
    ap.access_point_id
FROM ap_counts apc
JOIN max_cnt m ON apc.cnt = m.mx
JOIN access_point ap ON ap.access_point_id = apc.access_point_id
ORDER BY ap.unit_id ASC;

/*
    无优化: 4ms
*/
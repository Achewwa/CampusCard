WITH target_student AS (
    SELECT s.student_id, s.name
    FROM student s
    WHERE s.name LIKE '王_明%'
),
student_cards AS (
    SELECT ts.student_id, ts.name, sc.card_id
    FROM target_student ts
    JOIN student_card sc ON sc.student_id = ts.student_id
),
consumption AS (
    SELECT
        sc.student_id,
        COALESCE(SUM(t.amount), 0) AS total_pay_amount
    FROM student_cards sc
    LEFT JOIN txn t
        ON t.card_id = sc.card_id
       AND t.txn_type = 'PAY'
       AND t.txn_time <= '2025-12-21 23:59:59'
    GROUP BY sc.student_id
),
latest_time AS (
    SELECT
        sc.student_id,
        MAX(ae.event_time) AS last_arrival_time
    FROM student_cards sc
    JOIN access_event ae
      ON ae.card_id = sc.card_id
     AND ae.result = 'SUCCESS'
    GROUP BY sc.student_id
),
latest_access AS (
    SELECT
        lt.student_id,
        ae.access_point_id,
        ae.event_time
    FROM latest_time lt
    JOIN student_cards sc ON sc.student_id = lt.student_id
    JOIN access_event ae
      ON ae.card_id = sc.card_id
     AND ae.result = 'SUCCESS'
     AND ae.event_time = lt.last_arrival_time
)
SELECT
    ts.student_id,
    ts.name,
    c.total_pay_amount,
    ap.access_point_id,
    b.building_name,
    ap.point_name,
    ap.unit_id AS manage_unit_id,
    u.unit_name AS manage_unit_name,
    la.event_time AS last_arrival_time
FROM target_student ts
LEFT JOIN consumption c ON c.student_id = ts.student_id
LEFT JOIN latest_access la ON la.student_id = ts.student_id
LEFT JOIN access_point ap ON ap.access_point_id = la.access_point_id
LEFT JOIN building b ON b.building_id = ap.building_id
LEFT JOIN unit u ON u.unit_id = ap.unit_id
ORDER BY ts.student_id;

/*
    无优化: 29ms
*/
WITH person_base AS (
    SELECT 'STUDENT' AS person_type, s.student_id AS person_id, s.name, s.unit_id
    FROM student s
    UNION ALL
    SELECT 'STAFF' AS person_type, f.staff_id AS person_id, f.name, f.unit_id
    FROM staff f
),
bind AS (
    SELECT 'STUDENT' AS person_type, sc.student_id AS person_id, sc.card_id
    FROM student_card sc
    UNION ALL
    SELECT 'STAFF' AS person_type, tc.staff_id AS person_id, tc.card_id
    FROM staff_card tc
),
pay_daily AS (
    SELECT
        b.person_type,
        b.person_id,
        DATE(t.txn_time) AS d,
        COUNT(*) AS pay_cnt
    FROM bind b
    JOIN txn t
      ON t.card_id = b.card_id
     AND t.txn_type = 'PAY'
    GROUP BY b.person_type, b.person_id, DATE(t.txn_time)
),
intel_avg AS (
    SELECT AVG(pd.pay_cnt) AS avg_cnt
    FROM pay_daily pd
    JOIN person_base pb
      ON pb.person_type = pd.person_type AND pb.person_id = pd.person_id
    JOIN unit u ON u.unit_id = pb.unit_id
    WHERE u.unit_name = '智能学院'
)
SELECT
    pb.name,
    pb.person_id AS id_number,
    u.unit_name,
    pd.d AS day,
    pd.pay_cnt
FROM pay_daily pd
JOIN intel_avg ia ON pd.pay_cnt >= 2 * ia.avg_cnt
JOIN person_base pb
  ON pb.person_type = pd.person_type AND pb.person_id = pd.person_id
JOIN unit u ON u.unit_id = pb.unit_id
ORDER BY pd.pay_cnt DESC, pb.name ASC, pd.d ASC;

/*
    无优化: 5ms
*/
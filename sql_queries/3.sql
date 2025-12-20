WITH person_cards AS (
    SELECT
        'STUDENT' AS person_type,
        s.student_id AS person_id,
        s.name,
        s.phone
    FROM student s
    UNION ALL
    SELECT
        'STAFF' AS person_type,
        f.staff_id AS person_id,
        f.name,
        f.phone
    FROM staff f
),
bind AS (
    SELECT sc.student_id AS person_id, sc.card_id, 'STUDENT' AS person_type
    FROM student_card sc
    UNION ALL
    SELECT tc.staff_id AS person_id, tc.card_id, 'STAFF' AS person_type
    FROM staff_card tc
),
pay_after AS (
    SELECT
        b.person_type,
        b.person_id,
        t.amount
    FROM bind b
    JOIN txn t
      ON t.card_id = b.card_id
     AND t.txn_type = 'PAY'
     AND t.txn_time >= '2025-12-15 00:00:00'
),
agg AS (
    SELECT
        pa.person_type,
        pa.person_id,
        SUM(pa.amount) AS total_amount,
        COUNT(*) AS pay_count
    FROM pay_after pa
    GROUP BY pa.person_type, pa.person_id
),
top10 AS (
    SELECT *
    FROM agg
    ORDER BY total_amount DESC
    LIMIT 10
)
SELECT
    pc.name,
    pc.phone,
    t.pay_count,
    t.total_amount
FROM top10 t
JOIN person_cards pc
  ON pc.person_type = t.person_type AND pc.person_id = t.person_id
ORDER BY
    t.pay_count DESC,
    pc.name ASC;

/*
    无优化: 6ms
    
*/
WITH intel_students AS (
    SELECT s.student_id, s.name, s.phone
    FROM student s
    JOIN unit u ON u.unit_id = s.unit_id
    WHERE u.unit_name = '智能学院'
),
intel_cards AS (
    SELECT istd.student_id, istd.name, istd.phone, sc.card_id
    FROM intel_students istd
    JOIN student_card sc ON sc.student_id = istd.student_id
),
pay_range AS (
    SELECT
        DATE(t.txn_time) AS d,
        t.merchant_id,
        t.txn_id,
        t.txn_time,
        t.card_id,
        t.amount
    FROM txn t
    JOIN intel_cards ic ON ic.card_id = t.card_id
    WHERE t.txn_type = 'PAY'
      AND t.txn_time >= '2025-12-14 00:00:00'
      AND t.txn_time <= '2025-12-19 23:59:59'
),
merchant_day_avg AS (
    SELECT
        d,
        merchant_id,
        AVG(amount) AS avg_amount
    FROM pay_range
    GROUP BY d, merchant_id
),
best_merchant_each_day AS (
    SELECT
        mda.*,
        ROW_NUMBER() OVER (PARTITION BY d ORDER BY avg_amount DESC) AS rn
    FROM merchant_day_avg mda
)
SELECT
    bm.d AS day,
    m.merchant_name,
    pr.txn_id,
    pr.txn_time,
    ic.student_id,
    ic.name AS student_name,
    ic.phone,
    pr.card_id,
    pr.amount
FROM best_merchant_each_day bm
JOIN merchant m ON m.merchant_id = bm.merchant_id
JOIN pay_range pr ON pr.d = bm.d AND pr.merchant_id = bm.merchant_id
JOIN intel_cards ic ON ic.card_id = pr.card_id
WHERE bm.rn = 1
ORDER BY bm.d ASC, pr.txn_time ASC, pr.txn_id ASC;

/*
    无优化: 5ms
*/

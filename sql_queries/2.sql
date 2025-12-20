WITH person_cards AS (
    SELECT
        'STUDENT' AS person_type,
        s.student_id AS person_id,
        s.name,
        s.phone,
        s.unit_id
    FROM student s
    UNION ALL
    SELECT
        'STAFF' AS person_type,
        f.staff_id AS person_id,
        f.name,
        f.phone,
        f.unit_id
    FROM staff f
),
person_txn AS (
    SELECT
        pc.person_type,
        pc.person_id,
        pc.name,
        pc.phone,
        pc.unit_id,
        t.amount
    FROM person_cards pc
    JOIN (
        SELECT sc.student_id AS person_id, sc.card_id, 'STUDENT' AS person_type
        FROM student_card sc
        UNION ALL
        SELECT tc.staff_id AS person_id, tc.card_id, 'STAFF' AS person_type
        FROM staff_card tc
    ) bind ON bind.person_type = pc.person_type AND bind.person_id = pc.person_id
    JOIN txn t
      ON t.card_id = bind.card_id
     AND t.txn_type = 'PAY'
),
overall_avg AS (
    SELECT AVG(amount) AS avg_all
    FROM person_txn
),
person_avg AS (
    SELECT
        person_type,
        person_id,
        name,
        phone,
        unit_id,
        AVG(amount) AS avg_per_person
    FROM person_txn
    GROUP BY person_type, person_id, name, phone, unit_id
)
SELECT
    pa.person_type,
    pa.person_id,
    pa.name,
    pa.phone,
    u.unit_name,
    pa.avg_per_person
FROM person_avg pa
JOIN overall_avg oa ON pa.avg_per_person < oa.avg_all
LEFT JOIN unit u ON u.unit_id = pa.unit_id
ORDER BY pa.avg_per_person DESC;
 
 /*
    无优化: 22ms
 */
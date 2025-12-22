WITH cs_students AS (
    SELECT s.student_id, s.name
    FROM student s
    JOIN unit u ON u.unit_id = s.unit_id
    WHERE u.unit_name = '计算机学院'
),
cs_cards AS (
    SELECT css.student_id, css.name, sc.card_id
    FROM cs_students css
    JOIN student_card sc ON sc.student_id = css.student_id
),
lab2_points AS (
    SELECT ap.access_point_id
    FROM access_point ap
    JOIN building b ON b.building_id = ap.building_id
    WHERE b.building_name = '理科二号楼'
),
night_events AS (
    SELECT
        cc.student_id,
        cc.name,
        ae.event_time
    FROM cs_cards cc
    JOIN access_event ae ON ae.card_id = cc.card_id
    JOIN lab2_points lp ON lp.access_point_id = ae.access_point_id
    WHERE ae.decision = 'ALLOW'
      AND (
            TIME(ae.event_time) >= '22:00:00'
         OR TIME(ae.event_time) <  '06:00:00'
      )
)
SELECT
    student_id,
    name,
    COUNT(*) AS night_access_count
FROM night_events
GROUP BY student_id, name
ORDER BY
    night_access_count DESC,
    CONVERT(name USING gbk) ASC;

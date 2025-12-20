USE campus_card;

INSERT INTO
    merchant_type (type_code, type_name)
VALUES ('CANTEEN', '食堂'),
    ('SUPERMARKET', '超市'),
    ('SERVICE', '生活服务')
ON DUPLICATE KEY UPDATE
    type_name = VALUES(type_name);

INSERT INTO
    merchant (
        merchant_name,
        merchant_type,
        default_fee
    )
VALUES ('农园', 'CANTEEN', 15.00),
    ('学五', 'CANTEEN', 12.00),
    ('物美超市', 'SUPERMARKET', 20.00),
    ('文印店', 'SERVICE', 5.00)
ON DUPLICATE KEY UPDATE
    merchant_type = VALUES(merchant_type),
    default_fee = VALUES(default_fee);

INSERT INTO
    building (building_name)
VALUES ('宿舍A栋'),
    ('宿舍B栋'),
    ('理科二号楼'),
    ('图书馆'),
    ('体育馆'),
    ('计算中心'),
    ('俄文楼'),
    ('新奥工学大楼')
ON DUPLICATE KEY UPDATE
    building_name = VALUES(building_name);

INSERT INTO
    unit (unit_name)
VALUES ('后勤管理部'),
    ('保卫部'),
    ('智能学院'),
    ('计算机学院'),
    ('元培学院'),
    ('工学院')
ON DUPLICATE KEY UPDATE
    unit_name = VALUES(unit_name);

INSERT INTO access_point (building_id, point_name, unit_id)
SELECT b.building_id, '北门', u.unit_id
FROM building b, unit u
WHERE b.building_name = '宿舍A栋'
  AND u.unit_name = '后勤管理部'
ON DUPLICATE KEY UPDATE unit_id = VALUES(unit_id);

INSERT INTO access_point (building_id, point_name, unit_id)
SELECT b.building_id, '北门', u.unit_id
FROM building b, unit u
WHERE b.building_name = '宿舍B栋'
  AND u.unit_name = '后勤管理部'
ON DUPLICATE KEY UPDATE unit_id = VALUES(unit_id);

INSERT INTO access_point (building_id, point_name, unit_id)
SELECT b.building_id, '西门', u.unit_id
FROM building b, unit u
WHERE b.building_name = '理科二号楼'
  AND u.unit_name = '保卫部'
ON DUPLICATE KEY UPDATE unit_id = VALUES(unit_id);

INSERT INTO access_point (building_id, point_name, unit_id)
SELECT b.building_id, '东门', u.unit_id
FROM building b, unit u
WHERE b.building_name = '图书馆'
  AND u.unit_name = '保卫部'
ON DUPLICATE KEY UPDATE unit_id = VALUES(unit_id);

INSERT INTO access_point (building_id, point_name, unit_id)
SELECT b.building_id, '南门', u.unit_id
FROM building b, unit u
WHERE b.building_name = '图书馆'
  AND u.unit_name = '保卫部'
ON DUPLICATE KEY UPDATE unit_id = VALUES(unit_id);

INSERT INTO access_point (building_id, point_name, unit_id)
SELECT b.building_id, '南门', u.unit_id
FROM building b, unit u
WHERE b.building_name = '体育馆'
  AND u.unit_name = '保卫部'
ON DUPLICATE KEY UPDATE unit_id = VALUES(unit_id);

INSERT INTO access_point (building_id, point_name, unit_id)
SELECT b.building_id, '北门', u.unit_id
FROM building b, unit u
WHERE b.building_name = '体育馆'
  AND u.unit_name = '保卫部'
ON DUPLICATE KEY UPDATE unit_id = VALUES(unit_id);

INSERT INTO access_point (building_id, point_name, unit_id)
SELECT b.building_id, '西门', u.unit_id
FROM building b, unit u
WHERE b.building_name = '俄文楼'
  AND u.unit_name = '元培学院'
ON DUPLICATE KEY UPDATE unit_id = VALUES(unit_id);

INSERT INTO access_point (building_id, point_name, unit_id)
SELECT b.building_id, '西1门', u.unit_id
FROM building b, unit u
WHERE b.building_name = '计算中心'
  AND u.unit_name = '计算机学院'
ON DUPLICATE KEY UPDATE unit_id = VALUES(unit_id);

INSERT INTO access_point (building_id, point_name, unit_id)
SELECT b.building_id, '西2门', u.unit_id
FROM building b, unit u
WHERE b.building_name = '计算中心'
  AND u.unit_name = '计算机学院'
ON DUPLICATE KEY UPDATE unit_id = VALUES(unit_id);

INSERT INTO access_point (building_id, point_name, unit_id)
SELECT b.building_id, '西门', u.unit_id
FROM building b, unit u
WHERE b.building_name = '新奥工学大楼'
  AND u.unit_name = '工学院'
ON DUPLICATE KEY UPDATE unit_id = VALUES(unit_id);

INSERT INTO access_point (building_id, point_name, unit_id)
SELECT b.building_id, '南门', u.unit_id
FROM building b, unit u
WHERE b.building_name = '新奥工学大楼'
  AND u.unit_name = '工学院'
ON DUPLICATE KEY UPDATE unit_id = VALUES(unit_id);

/* 管理员 */
INSERT INTO admin (username, password_hash)
VALUES
('admin', '$2b$12$Z2BxwQ066m8XOhDQV0pB8eIfBTbjPsn3ojU1EYyy6Oe.dgDaCUkwO')
ON DUPLICATE KEY UPDATE
password_hash = VALUES(password_hash);

-- 学生(test)
INSERT INTO student (
    student_id, name, gender, phone, email,
    password_hash, unit_id, grade
)
SELECT
    '2300000001', '张三', 'M', '13800000001', 'zhangsan@pku.edu.cn',
    '$2b$12$a1FJbxVkWk5ssv2E3v2RLuZ0qnRLrtv7/sqoMPXaUgqiRQqX48rCO',
    u.unit_id, '2023'
FROM unit u
WHERE u.unit_name = '计算机学院'
ON DUPLICATE KEY UPDATE
phone = VALUES(phone),
email = VALUES(email),
password_hash = VALUES(password_hash);

-- 卡
INSERT INTO card (card_id, wallet_balance)
VALUES ('CARD_STU_001', 0.00)
ON DUPLICATE KEY UPDATE
wallet_balance = wallet_balance;

-- 绑定
INSERT INTO student_card (student_id, card_id)
VALUES ('2300000001', 'CARD_STU_001')
ON DUPLICATE KEY UPDATE
card_id = VALUES(card_id);

-- 初始充值（触发器会自动加余额）
INSERT INTO txn (card_id, txn_time, txn_type, amount)
VALUES ('CARD_STU_001', NOW(), 'RECHARGE', 200.00);

-- 教职工
INSERT INTO staff (
    staff_id, name, gender, id_number, phone, email,
    password_hash, unit_id
)
SELECT
    'T0001', '李子明', 'F', '110101198001010022',
    '13900000001', 'li@pku.edu.cn',
    '$2b$12$qDyyrOOAr82alVvs52xZJe.BmryF1jLT2o/Wt/6aDiHLFFHZsW3fq',
    u.unit_id
FROM unit u
WHERE u.unit_name = '智能学院'
ON DUPLICATE KEY UPDATE
phone = VALUES(phone),
email = VALUES(email),
password_hash = VALUES(password_hash);

-- 卡
INSERT INTO card (card_id, wallet_balance)
VALUES ('CARD_STAFF_001', 0.00)
ON DUPLICATE KEY UPDATE
wallet_balance = wallet_balance;

-- 绑定
INSERT INTO staff_card (staff_id, card_id)
VALUES ('T0001', 'CARD_STAFF_001')
ON DUPLICATE KEY UPDATE
card_id = VALUES(card_id);

-- 初始充值
INSERT INTO txn (card_id, txn_time, txn_type, amount)
VALUES ('CARD_STAFF_001', NOW(), 'RECHARGE', 300.00);

-- ============================================================
-- Access rules init (DENY-only logging model; TIME rules are allow-windows)
-- Assumes access_rule / access_event tables already created.
-- ============================================================

-- If rerunning init scripts, ensure no events reference rules yet.
DELETE FROM access_rule;

SET @ALL_DAYS := 127;  -- Mon..Sun bitmask (bit0=Mon ... bit6=Sun)

-- 0) Global CARD_STATUS deny anchor (for CARD_STATUS_INVALID)
INSERT INTO access_rule (
    rule_type, enabled, rule_name,
    access_point_id, card_id,
    person_type, unit_id, gender, direction,
    start_time, end_time, days_mask
) VALUES (
    'CARD_STATUS', 1, 'GLOBAL_CARD_STATUS_INVALID',
    NULL, NULL,
    NULL, NULL, NULL, NULL,
    NULL, NULL, NULL
);

-- 0) DEFAULT_DENY for every access_point (for NO_APPLICABLE_RULE anchor)
INSERT INTO access_rule (rule_type, enabled, rule_name, access_point_id)
SELECT
    'DEFAULT_DENY',
    1,
    CONCAT('DEFAULT_DENY_', b.building_name, '_', ap.point_name),
    ap.access_point_id
FROM access_point ap
JOIN building b ON b.building_id = ap.building_id;

-- ============================================================
-- 1) Dorm A - North Gate
--   Female students: 05:00-23:00 BOTH
--   Female staff:    09:00-12:00 BOTH; 15:00-18:00 BOTH
--   Logistics staff: full day BOTH
-- ============================================================

-- Female students
INSERT INTO access_rule (rule_type, enabled, rule_name, access_point_id, person_type, unit_id, gender, direction, start_time, end_time, days_mask)
SELECT
    'TIME_WINDOW', 1, 'DORM_A_NORTH_FEMALE_STUDENT_0500_2300',
    ap.access_point_id, 'STUDENT', NULL, 'F', 'BOTH', '05:00:00', '23:00:00', @ALL_DAYS
FROM access_point ap
JOIN building b ON b.building_id = ap.building_id
WHERE b.building_name = '宿舍A栋' AND ap.point_name = '北门';

-- Female staff 09:00-12:00
INSERT INTO access_rule (rule_type, enabled, rule_name, access_point_id, person_type, unit_id, gender, direction, start_time, end_time, days_mask)
SELECT
    'TIME_WINDOW', 1, 'DORM_A_NORTH_FEMALE_STAFF_0900_1200',
    ap.access_point_id, 'STAFF', NULL, 'F', 'BOTH', '09:00:00', '12:00:00', @ALL_DAYS
FROM access_point ap
JOIN building b ON b.building_id = ap.building_id
WHERE b.building_name = '宿舍A栋' AND ap.point_name = '北门';

-- Female staff 15:00-18:00
INSERT INTO access_rule (rule_type, enabled, rule_name, access_point_id, person_type, unit_id, gender, direction, start_time, end_time, days_mask)
SELECT
    'TIME_WINDOW', 1, 'DORM_A_NORTH_FEMALE_STAFF_1500_1800',
    ap.access_point_id, 'STAFF', NULL, 'F', 'BOTH', '15:00:00', '18:00:00', @ALL_DAYS
FROM access_point ap
JOIN building b ON b.building_id = ap.building_id
WHERE b.building_name = '宿舍A栋' AND ap.point_name = '北门';

-- Logistics staff full day
INSERT INTO access_rule (rule_type, enabled, rule_name, access_point_id, person_type, unit_id, gender, direction, start_time, end_time, days_mask)
SELECT
    'TIME_WINDOW', 1, 'DORM_A_NORTH_LOGISTICS_STAFF_FULLDAY',
    ap.access_point_id, 'STAFF',
    u.unit_id, 'ALL', 'BOTH', '00:00:00', '23:59:59', @ALL_DAYS
FROM access_point ap
JOIN building b ON b.building_id = ap.building_id
JOIN unit u ON u.unit_name = '后勤管理部'
WHERE b.building_name = '宿舍A栋' AND ap.point_name = '北门';


-- ============================================================
-- 2) Dorm B - North Gate
--   Male students: 05:00-23:00 BOTH
--   Staff ALL:     09:00-12:00 BOTH; 15:00-18:00 BOTH
--   Logistics staff: full day BOTH
-- ============================================================

-- Male students
INSERT INTO access_rule (rule_type, enabled, rule_name, access_point_id, person_type, unit_id, gender, direction, start_time, end_time, days_mask)
SELECT
    'TIME_WINDOW', 1, 'DORM_B_NORTH_MALE_STUDENT_0500_2300',
    ap.access_point_id, 'STUDENT', NULL, 'M', 'BOTH', '05:00:00', '23:00:00', @ALL_DAYS
FROM access_point ap
JOIN building b ON b.building_id = ap.building_id
WHERE b.building_name = '宿舍B栋' AND ap.point_name = '北门';

-- Staff 09:00-12:00 (all genders)
INSERT INTO access_rule (rule_type, enabled, rule_name, access_point_id, person_type, unit_id, gender, direction, start_time, end_time, days_mask)
SELECT
    'TIME_WINDOW', 1, 'DORM_B_NORTH_STAFF_0900_1200',
    ap.access_point_id, 'STAFF', NULL, 'ALL', 'BOTH', '09:00:00', '12:00:00', @ALL_DAYS
FROM access_point ap
JOIN building b ON b.building_id = ap.building_id
WHERE b.building_name = '宿舍B栋' AND ap.point_name = '北门';

-- Staff 15:00-18:00 (all genders)
INSERT INTO access_rule (rule_type, enabled, rule_name, access_point_id, person_type, unit_id, gender, direction, start_time, end_time, days_mask)
SELECT
    'TIME_WINDOW', 1, 'DORM_B_NORTH_STAFF_1500_1800',
    ap.access_point_id, 'STAFF', NULL, 'ALL', 'BOTH', '15:00:00', '18:00:00', @ALL_DAYS
FROM access_point ap
JOIN building b ON b.building_id = ap.building_id
WHERE b.building_name = '宿舍B栋' AND ap.point_name = '北门';

-- Logistics staff full day
INSERT INTO access_rule (rule_type, enabled, rule_name, access_point_id, person_type, unit_id, gender, direction, start_time, end_time, days_mask)
SELECT
    'TIME_WINDOW', 1, 'DORM_B_NORTH_LOGISTICS_STAFF_FULLDAY',
    ap.access_point_id, 'STAFF',
    u.unit_id, 'ALL', 'BOTH', '00:00:00', '23:59:59', @ALL_DAYS
FROM access_point ap
JOIN building b ON b.building_id = ap.building_id
JOIN unit u ON u.unit_name = '后勤管理部'
WHERE b.building_name = '宿舍B栋' AND ap.point_name = '北门';


-- ============================================================
-- 3) Science Building No.2 - West Gate
--   All persons: 06:00-22:00 BOTH
-- ============================================================

INSERT INTO access_rule (rule_type, enabled, rule_name, access_point_id, person_type, unit_id, gender, direction, start_time, end_time, days_mask)
SELECT
    'TIME_WINDOW', 1, 'SCI2_WEST_ALL_0600_2200',
    ap.access_point_id, 'ALL', NULL, 'ALL', 'BOTH', '06:00:00', '22:00:00', @ALL_DAYS
FROM access_point ap
JOIN building b ON b.building_id = ap.building_id
WHERE b.building_name = '理科二号楼' AND ap.point_name = '西门';


-- ============================================================
-- 4-5) Library East/South
--   All persons: 06:00-22:00 BOTH
--   Security staff: full day BOTH
-- ============================================================

-- Library East all
INSERT INTO access_rule (rule_type, enabled, rule_name, access_point_id, person_type, unit_id, gender, direction, start_time, end_time, days_mask)
SELECT
    'TIME_WINDOW', 1, 'LIB_EAST_ALL_0600_2200',
    ap.access_point_id, 'ALL', NULL, 'ALL', 'BOTH', '06:00:00', '22:00:00', @ALL_DAYS
FROM access_point ap
JOIN building b ON b.building_id = ap.building_id
WHERE b.building_name = '图书馆' AND ap.point_name = '东门';

-- Library East security staff full day
INSERT INTO access_rule (rule_type, enabled, rule_name, access_point_id, person_type, unit_id, gender, direction, start_time, end_time, days_mask)
SELECT
    'TIME_WINDOW', 1, 'LIB_EAST_SECURITY_STAFF_FULLDAY',
    ap.access_point_id, 'STAFF', u.unit_id, 'ALL', 'BOTH', '00:00:00', '23:59:59', @ALL_DAYS
FROM access_point ap
JOIN building b ON b.building_id = ap.building_id
JOIN unit u ON u.unit_name = '保卫部'
WHERE b.building_name = '图书馆' AND ap.point_name = '东门';

-- Library South all
INSERT INTO access_rule (rule_type, enabled, rule_name, access_point_id, person_type, unit_id, gender, direction, start_time, end_time, days_mask)
SELECT
    'TIME_WINDOW', 1, 'LIB_SOUTH_ALL_0600_2200',
    ap.access_point_id, 'ALL', NULL, 'ALL', 'BOTH', '06:00:00', '22:00:00', @ALL_DAYS
FROM access_point ap
JOIN building b ON b.building_id = ap.building_id
WHERE b.building_name = '图书馆' AND ap.point_name = '南门';

-- Library South security staff full day
INSERT INTO access_rule (rule_type, enabled, rule_name, access_point_id, person_type, unit_id, gender, direction, start_time, end_time, days_mask)
SELECT
    'TIME_WINDOW', 1, 'LIB_SOUTH_SECURITY_STAFF_FULLDAY',
    ap.access_point_id, 'STAFF', u.unit_id, 'ALL', 'BOTH', '00:00:00', '23:59:59', @ALL_DAYS
FROM access_point ap
JOIN building b ON b.building_id = ap.building_id
JOIN unit u ON u.unit_name = '保卫部'
WHERE b.building_name = '图书馆' AND ap.point_name = '南门';


-- ============================================================
-- 6-7) Gym South/North
--   South: All 06:00-22:00 BOTH; Security staff full day
--   North: All 08:00-20:00 BOTH; Security staff full day
-- ============================================================

-- Gym South all
INSERT INTO access_rule (rule_type, enabled, rule_name, access_point_id, person_type, unit_id, gender, direction, start_time, end_time, days_mask)
SELECT
    'TIME_WINDOW', 1, 'GYM_SOUTH_ALL_0600_2200',
    ap.access_point_id, 'ALL', NULL, 'ALL', 'BOTH', '06:00:00', '22:00:00', @ALL_DAYS
FROM access_point ap
JOIN building b ON b.building_id = ap.building_id
WHERE b.building_name = '体育馆' AND ap.point_name = '南门';

-- Gym South security staff full day
INSERT INTO access_rule (rule_type, enabled, rule_name, access_point_id, person_type, unit_id, gender, direction, start_time, end_time, days_mask)
SELECT
    'TIME_WINDOW', 1, 'GYM_SOUTH_SECURITY_STAFF_FULLDAY',
    ap.access_point_id, 'STAFF', u.unit_id, 'ALL', 'BOTH', '00:00:00', '23:59:59', @ALL_DAYS
FROM access_point ap
JOIN building b ON b.building_id = ap.building_id
JOIN unit u ON u.unit_name = '保卫部'
WHERE b.building_name = '体育馆' AND ap.point_name = '南门';

-- Gym North all
INSERT INTO access_rule (rule_type, enabled, rule_name, access_point_id, person_type, unit_id, gender, direction, start_time, end_time, days_mask)
SELECT
    'TIME_WINDOW', 1, 'GYM_NORTH_ALL_0800_2000',
    ap.access_point_id, 'ALL', NULL, 'ALL', 'BOTH', '08:00:00', '20:00:00', @ALL_DAYS
FROM access_point ap
JOIN building b ON b.building_id = ap.building_id
WHERE b.building_name = '体育馆' AND ap.point_name = '北门';

-- Gym North security staff full day
INSERT INTO access_rule (rule_type, enabled, rule_name, access_point_id, person_type, unit_id, gender, direction, start_time, end_time, days_mask)
SELECT
    'TIME_WINDOW', 1, 'GYM_NORTH_SECURITY_STAFF_FULLDAY',
    ap.access_point_id, 'STAFF', u.unit_id, 'ALL', 'BOTH', '00:00:00', '23:59:59', @ALL_DAYS
FROM access_point ap
JOIN building b ON b.building_id = ap.building_id
JOIN unit u ON u.unit_name = '保卫部'
WHERE b.building_name = '体育馆' AND ap.point_name = '北门';


-- ============================================================
-- 8) Russian Building West
--   Yuanpei students: 06:00-22:00 BOTH
--   Yuanpei staff:    06:00-24:00 BOTH (implemented as 06:00-23:59:59)
--   Security staff: full day
-- ============================================================

-- Yuanpei students
INSERT INTO access_rule (rule_type, enabled, rule_name, access_point_id, person_type, unit_id, gender, direction, start_time, end_time, days_mask)
SELECT
    'TIME_WINDOW', 1, 'RUS_WEST_YUANPEI_STUDENT_0600_2200',
    ap.access_point_id, 'STUDENT', u.unit_id, 'ALL', 'BOTH', '06:00:00', '22:00:00', @ALL_DAYS
FROM access_point ap
JOIN building b ON b.building_id = ap.building_id
JOIN unit u ON u.unit_name = '元培学院'
WHERE b.building_name = '俄文楼' AND ap.point_name = '西门';

-- Yuanpei staff 06:00-24:00 (use 23:59:59)
INSERT INTO access_rule (rule_type, enabled, rule_name, access_point_id, person_type, unit_id, gender, direction, start_time, end_time, days_mask)
SELECT
    'TIME_WINDOW', 1, 'RUS_WEST_YUANPEI_STAFF_0600_2400',
    ap.access_point_id, 'STAFF', u.unit_id, 'ALL', 'BOTH', '06:00:00', '23:59:59', @ALL_DAYS
FROM access_point ap
JOIN building b ON b.building_id = ap.building_id
JOIN unit u ON u.unit_name = '元培学院'
WHERE b.building_name = '俄文楼' AND ap.point_name = '西门';

-- Security staff full day
INSERT INTO access_rule (rule_type, enabled, rule_name, access_point_id, person_type, unit_id, gender, direction, start_time, end_time, days_mask)
SELECT
    'TIME_WINDOW', 1, 'RUS_WEST_SECURITY_STAFF_FULLDAY',
    ap.access_point_id, 'STAFF', u.unit_id, 'ALL', 'BOTH', '00:00:00', '23:59:59', @ALL_DAYS
FROM access_point ap
JOIN building b ON b.building_id = ap.building_id
JOIN unit u ON u.unit_name = '保卫部'
WHERE b.building_name = '俄文楼' AND ap.point_name = '西门';


-- ============================================================
-- 9) Computing Center West-1
--   CS/AI students: 06:00-22:00 BOTH
--   CS/AI staff:    06:00-24:00 BOTH (use 23:59:59)
--   Security staff: full day
-- ============================================================

-- CS students
INSERT INTO access_rule (rule_type, enabled, rule_name, access_point_id, person_type, unit_id, gender, direction, start_time, end_time, days_mask)
SELECT
    'TIME_WINDOW', 1, 'CC_W1_CS_STUDENT_0600_2200',
    ap.access_point_id, 'STUDENT', u.unit_id, 'ALL', 'BOTH', '06:00:00', '22:00:00', @ALL_DAYS
FROM access_point ap
JOIN building b ON b.building_id = ap.building_id
JOIN unit u ON u.unit_name = '计算机学院'
WHERE b.building_name = '计算中心' AND ap.point_name = '西1门';

-- AI students
INSERT INTO access_rule (rule_type, enabled, rule_name, access_point_id, person_type, unit_id, gender, direction, start_time, end_time, days_mask)
SELECT
    'TIME_WINDOW', 1, 'CC_W1_AI_STUDENT_0600_2200',
    ap.access_point_id, 'STUDENT', u.unit_id, 'ALL', 'BOTH', '06:00:00', '22:00:00', @ALL_DAYS
FROM access_point ap
JOIN building b ON b.building_id = ap.building_id
JOIN unit u ON u.unit_name = '智能学院'
WHERE b.building_name = '计算中心' AND ap.point_name = '西1门';

-- CS staff 06:00-24:00
INSERT INTO access_rule (rule_type, enabled, rule_name, access_point_id, person_type, unit_id, gender, direction, start_time, end_time, days_mask)
SELECT
    'TIME_WINDOW', 1, 'CC_W1_CS_STAFF_0600_2400',
    ap.access_point_id, 'STAFF', u.unit_id, 'ALL', 'BOTH', '06:00:00', '23:59:59', @ALL_DAYS
FROM access_point ap
JOIN building b ON b.building_id = ap.building_id
JOIN unit u ON u.unit_name = '计算机学院'
WHERE b.building_name = '计算中心' AND ap.point_name = '西1门';

-- AI staff 06:00-24:00
INSERT INTO access_rule (rule_type, enabled, rule_name, access_point_id, person_type, unit_id, gender, direction, start_time, end_time, days_mask)
SELECT
    'TIME_WINDOW', 1, 'CC_W1_AI_STAFF_0600_2400',
    ap.access_point_id, 'STAFF', u.unit_id, 'ALL', 'BOTH', '06:00:00', '23:59:59', @ALL_DAYS
FROM access_point ap
JOIN building b ON b.building_id = ap.building_id
JOIN unit u ON u.unit_name = '智能学院'
WHERE b.building_name = '计算中心' AND ap.point_name = '西1门';

-- Security staff full day
INSERT INTO access_rule (rule_type, enabled, rule_name, access_point_id, person_type, unit_id, gender, direction, start_time, end_time, days_mask)
SELECT
    'TIME_WINDOW', 1, 'CC_W1_SECURITY_STAFF_FULLDAY',
    ap.access_point_id, 'STAFF', u.unit_id, 'ALL', 'BOTH', '00:00:00', '23:59:59', @ALL_DAYS
FROM access_point ap
JOIN building b ON b.building_id = ap.building_id
JOIN unit u ON u.unit_name = '保卫部'
WHERE b.building_name = '计算中心' AND ap.point_name = '西1门';

-- ============================================================
-- 10) Computing Center West-2
--   CS/AI students: 06:00-22:00 BOTH
--   CS/AI staff:    06:00-24:00 BOTH (use 23:59:59)
--   Security staff: full day
-- ============================================================

-- CS students
INSERT INTO access_rule (rule_type, enabled, rule_name, access_point_id, person_type, unit_id, gender, direction, start_time, end_time, days_mask)
SELECT
    'TIME_WINDOW', 1, 'CC_W1_CS_STUDENT_0600_2200',
    ap.access_point_id, 'STUDENT', u.unit_id, 'ALL', 'BOTH', '06:00:00', '22:00:00', @ALL_DAYS
FROM access_point ap
JOIN building b ON b.building_id = ap.building_id
JOIN unit u ON u.unit_name = '计算机学院'
WHERE b.building_name = '计算中心' AND ap.point_name = '西2门';

-- AI students
INSERT INTO access_rule (rule_type, enabled, rule_name, access_point_id, person_type, unit_id, gender, direction, start_time, end_time, days_mask)
SELECT
    'TIME_WINDOW', 1, 'CC_W1_AI_STUDENT_0600_2200',
    ap.access_point_id, 'STUDENT', u.unit_id, 'ALL', 'BOTH', '06:00:00', '22:00:00', @ALL_DAYS
FROM access_point ap
JOIN building b ON b.building_id = ap.building_id
JOIN unit u ON u.unit_name = '智能学院'
WHERE b.building_name = '计算中心' AND ap.point_name = '西2门';

-- CS staff 06:00-24:00
INSERT INTO access_rule (rule_type, enabled, rule_name, access_point_id, person_type, unit_id, gender, direction, start_time, end_time, days_mask)
SELECT
    'TIME_WINDOW', 1, 'CC_W1_CS_STAFF_0600_2400',
    ap.access_point_id, 'STAFF', u.unit_id, 'ALL', 'BOTH', '06:00:00', '23:59:59', @ALL_DAYS
FROM access_point ap
JOIN building b ON b.building_id = ap.building_id
JOIN unit u ON u.unit_name = '计算机学院'
WHERE b.building_name = '计算中心' AND ap.point_name = '西2门';

-- AI staff 06:00-24:00
INSERT INTO access_rule (rule_type, enabled, rule_name, access_point_id, person_type, unit_id, gender, direction, start_time, end_time, days_mask)
SELECT
    'TIME_WINDOW', 1, 'CC_W1_AI_STAFF_0600_2400',
    ap.access_point_id, 'STAFF', u.unit_id, 'ALL', 'BOTH', '06:00:00', '23:59:59', @ALL_DAYS
FROM access_point ap
JOIN building b ON b.building_id = ap.building_id
JOIN unit u ON u.unit_name = '智能学院'
WHERE b.building_name = '计算中心' AND ap.point_name = '西2门';

-- Security staff full day
INSERT INTO access_rule (rule_type, enabled, rule_name, access_point_id, person_type, unit_id, gender, direction, start_time, end_time, days_mask)
SELECT
    'TIME_WINDOW', 1, 'CC_W1_SECURITY_STAFF_FULLDAY',
    ap.access_point_id, 'STAFF', u.unit_id, 'ALL', 'BOTH', '00:00:00', '23:59:59', @ALL_DAYS
FROM access_point ap
JOIN building b ON b.building_id = ap.building_id
JOIN unit u ON u.unit_name = '保卫部'
WHERE b.building_name = '计算中心' AND ap.point_name = '西2门';


-- ============================================================
-- 11) New Ao Engineering West Gate
--   Engineering students: 06:00-22:00 BOTH
--   Engineering staff:    06:00-24:00 BOTH (use 23:59:59)
--   Security staff: full day
-- ============================================================

-- Engineering students
INSERT INTO access_rule (rule_type, enabled, rule_name, access_point_id, person_type, unit_id, gender, direction, start_time, end_time, days_mask)
SELECT
    'TIME_WINDOW', 1, 'NAE_WEST_ENG_STUDENT_0600_2200',
    ap.access_point_id, 'STUDENT', u.unit_id, 'ALL', 'BOTH', '06:00:00', '22:00:00', @ALL_DAYS
FROM access_point ap
JOIN building b ON b.building_id = ap.building_id
JOIN unit u ON u.unit_name = '工学院'
WHERE b.building_name = '新奥工学大楼' AND ap.point_name = '西门';

-- Engineering staff 06:00-24:00
INSERT INTO access_rule (rule_type, enabled, rule_name, access_point_id, person_type, unit_id, gender, direction, start_time, end_time, days_mask)
SELECT
    'TIME_WINDOW', 1, 'NAE_WEST_ENG_STAFF_0600_2400',
    ap.access_point_id, 'STAFF', u.unit_id, 'ALL', 'BOTH', '06:00:00', '23:59:59', @ALL_DAYS
FROM access_point ap
JOIN building b ON b.building_id = ap.building_id
JOIN unit u ON u.unit_name = '工学院'
WHERE b.building_name = '新奥工学大楼' AND ap.point_name = '西门';

-- Security staff full day
INSERT INTO access_rule (rule_type, enabled, rule_name, access_point_id, person_type, unit_id, gender, direction, start_time, end_time, days_mask)
SELECT
    'TIME_WINDOW', 1, 'NAE_WEST_SECURITY_STAFF_FULLDAY',
    ap.access_point_id, 'STAFF', u.unit_id, 'ALL', 'BOTH', '00:00:00', '23:59:59', @ALL_DAYS
FROM access_point ap
JOIN building b ON b.building_id = ap.building_id
JOIN unit u ON u.unit_name = '保卫部'
WHERE b.building_name = '新奥工学大楼' AND ap.point_name = '西门';


-- ============================================================
-- 12) New Ao Engineering South Gate
--   Engineering students: 08:00-23:00 BOTH
--   Engineering staff:    06:00-24:00 BOTH (use 23:59:59)
--   Security staff: full day
-- ============================================================

-- Engineering students 08:00-23:00
INSERT INTO access_rule (rule_type, enabled, rule_name, access_point_id, person_type, unit_id, gender, direction, start_time, end_time, days_mask)
SELECT
    'TIME_WINDOW', 1, 'NAE_SOUTH_ENG_STUDENT_0800_2300',
    ap.access_point_id, 'STUDENT', u.unit_id, 'ALL', 'BOTH', '08:00:00', '23:00:00', @ALL_DAYS
FROM access_point ap
JOIN building b ON b.building_id = ap.building_id
JOIN unit u ON u.unit_name = '工学院'
WHERE b.building_name = '新奥工学大楼' AND ap.point_name = '南门';

-- Engineering staff 06:00-24:00
INSERT INTO access_rule (rule_type, enabled, rule_name, access_point_id, person_type, unit_id, gender, direction, start_time, end_time, days_mask)
SELECT
    'TIME_WINDOW', 1, 'NAE_SOUTH_ENG_STAFF_0600_2400',
    ap.access_point_id, 'STAFF', u.unit_id, 'ALL', 'BOTH', '06:00:00', '23:59:59', @ALL_DAYS
FROM access_point ap
JOIN building b ON b.building_id = ap.building_id
JOIN unit u ON u.unit_name = '工学院'
WHERE b.building_name = '新奥工学大楼' AND ap.point_name = '南门';

-- Security staff full day
INSERT INTO access_rule (rule_type, enabled, rule_name, access_point_id, person_type, unit_id, gender, direction, start_time, end_time, days_mask)
SELECT
    'TIME_WINDOW', 1, 'NAE_SOUTH_SECURITY_STAFF_FULLDAY',
    ap.access_point_id, 'STAFF', u.unit_id, 'ALL', 'BOTH', '00:00:00', '23:59:59', @ALL_DAYS
FROM access_point ap
JOIN building b ON b.building_id = ap.building_id
JOIN unit u ON u.unit_name = '保卫部'
WHERE b.building_name = '新奥工学大楼' AND ap.point_name = '南门';



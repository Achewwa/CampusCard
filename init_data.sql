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


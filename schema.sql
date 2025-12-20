-- Active: 1765874459205@@127.0.0.1@3306@campus_card
USE campus_card;

/* 学院/管理单位 */
CREATE TABLE IF NOT EXISTS unit (
    unit_id int auto_increment PRIMARY KEY,
    unit_name varchar(100) NOT NULL UNIQUE
) engine = InnoDB DEFAULT CHARSET = utf8mb4;

/* 学生 */
CREATE TABLE IF NOT EXISTS student (
    student_id varchar(20) NOT NULL comment '学号（主键）',
    name varchar(50) NOT NULL comment '姓名',
    gender enum('M', 'F') NOT NULL comment '性别',
    phone varchar(30) NULL comment '电话',
    email varchar(100) NULL comment '邮箱',
    password_hash varchar(255) NOT NULL comment '密码哈希',
    unit_id int NOT NULL comment '学院',
    grade varchar(20) NOT NULL comment '年级',
    created_at datetime NOT NULL comment '注册时间' DEFAULT CURRENT_TIMESTAMP,
    updated_at datetime NOT NULL comment '更新时间' DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (student_id),
    CONSTRAINT fk_student_unit FOREIGN KEY (unit_id) REFERENCES unit (unit_id)
) engine = InnoDB DEFAULT CHARSET = utf8mb4;

/* 教职工 */
CREATE TABLE IF NOT EXISTS staff (
    staff_id varchar(20) NOT NULL comment '工号（主键）',
    name varchar(50) NOT NULL comment '姓名',
    gender enum('M', 'F') NOT NULL comment '性别',
    id_number varchar(30) NOT NULL UNIQUE comment '身份证号',
    phone varchar(30) NULL comment '电话',
    email varchar(100) NULL comment '邮箱',
    password_hash varchar(255) NOT NULL comment '密码哈希',
    unit_id int NOT NULL comment '学院/单位',
    created_at datetime NOT NULL comment '注册时间' DEFAULT CURRENT_TIMESTAMP,
    updated_at datetime NOT NULL comment '更新时间' DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (staff_id),
    CONSTRAINT fk_staff_unit FOREIGN KEY (unit_id) REFERENCES unit (unit_id)
) engine = InnoDB DEFAULT CHARSET = utf8mb4;

/* 系统管理员 */
CREATE TABLE IF NOT EXISTS admin (
    admin_id int auto_increment PRIMARY KEY,
    username varchar(50) NOT NULL UNIQUE comment '管理员登录名',
    password_hash varchar(255) NOT NULL comment '密码哈希',
    created_at datetime NOT NULL comment '注册时间' DEFAULT CURRENT_TIMESTAMP,
    updated_at datetime NOT NULL comment '更新时间' DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) engine = InnoDB DEFAULT CHARSET = utf8mb4;

/* 校园卡 */
CREATE TABLE IF NOT EXISTS card (
    card_id VARCHAR(30) NOT NULL COMMENT '卡片编号（主键）',
    status ENUM('ACTIVE', 'LOST', 'FROZEN') NOT NULL DEFAULT 'ACTIVE' COMMENT '状态',
    open_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '开户时间',
    wallet_balance DECIMAL(12, 2) NOT NULL DEFAULT 0.00 COMMENT '钱包余额',
    subsidy_balance DECIMAL(12, 2) NOT NULL DEFAULT 0.00 COMMENT '补贴余额',
    PRIMARY KEY (card_id)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4;

/* 联系：学生校园卡  */
CREATE TABLE IF NOT EXISTS student_card (
    student_id VARCHAR(20) NOT NULL,
    card_id VARCHAR(30) NOT NULL UNIQUE,
    bound_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (student_id, card_id),
    CONSTRAINT fk_sc_student FOREIGN KEY (student_id) REFERENCES student (student_id),
    CONSTRAINT fk_sc_card FOREIGN KEY (card_id) REFERENCES card (card_id)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4;

/* 联系：教职工校园卡 */
CREATE TABLE IF NOT EXISTS staff_card (
    staff_id VARCHAR(20) NOT NULL,
    card_id VARCHAR(30) NOT NULL UNIQUE,
    bound_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (staff_id, card_id),
    CONSTRAINT fk_tc_staff FOREIGN KEY (staff_id) REFERENCES staff (staff_id),
    CONSTRAINT fk_tc_card FOREIGN KEY (card_id) REFERENCES card (card_id)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4;

/* 商户类型 */
CREATE TABLE IF NOT EXISTS merchant_type (
    type_code VARCHAR(30) PRIMARY KEY,
    type_name VARCHAR(50) NOT NULL UNIQUE
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4;

/* 商户 */
CREATE TABLE IF NOT EXISTS merchant (
    merchant_id INT AUTO_INCREMENT PRIMARY KEY,
    merchant_name VARCHAR(100) NOT NULL UNIQUE COMMENT '商户名称',
    merchant_type VARCHAR(30) NOT NULL COMMENT '商户类型',
    default_fee DECIMAL(10, 2) NOT NULL DEFAULT 0.00 COMMENT '默认扣费金额',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    constraint fk_merchant_type foreign key (merchant_type) REFERENCES merchant_type(type_code)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4;

/* 建筑 */
CREATE TABLE IF NOT EXISTS building (
  building_id    INT AUTO_INCREMENT PRIMARY KEY,
  building_name  VARCHAR(100) NOT NULL UNIQUE COMMENT '建筑名称'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

/* 门禁点 */
CREATE TABLE IF NOT EXISTS access_point (
  access_point_id INT AUTO_INCREMENT PRIMARY KEY,
  building_id     INT NOT NULL,
  point_name      VARCHAR(100) NOT NULL COMMENT '门禁点名称：北门/西门/东门/南门等',
  unit_id         INT NOT NULL COMMENT '所属管理单位',
  UNIQUE (building_id, point_name),
  CONSTRAINT fk_ap_building FOREIGN KEY (building_id) REFERENCES building(building_id),
  CONSTRAINT fk_ap_unit     FOREIGN KEY (unit_id) REFERENCES unit(unit_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- =========================
-- 拒绝规则表：access_rule
--   仅用于拒绝解释/判定依据：
--     A) 卡状态非 active（全局）
--     B) 门禁点黑名单
--     C) 不在允许时段（按身份/单位/性别/方向/门禁点定义允许时间段）
-- =========================

-- =========================
-- 1) access_rule
-- =========================
CREATE TABLE IF NOT EXISTS access_rule (
    rule_id         BIGINT AUTO_INCREMENT PRIMARY KEY,

    rule_type       ENUM('CARD_STATUS', 'BLACKLIST', 'TIME_WINDOW', 'DEFAULT_DENY') NOT NULL COMMENT '规则类型：卡状态/黑名单/允许时段/默认拒绝',
    enabled         TINYINT(1) NOT NULL DEFAULT 1 COMMENT '是否启用',

    rule_name       VARCHAR(100) NOT NULL COMMENT '规则名称（便于管理员识别）',
    created_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    -- Scope: access point (CARD_STATUS may be global => NULL)
    access_point_id INT NULL COMMENT '门禁点编号（全局规则可为空）',
    -- BLACKLIST target
    card_id         VARCHAR(30) NULL COMMENT '黑名单规则对应的卡片编号',
    -- TIME_WINDOW match dimensions
    person_type     ENUM('STUDENT', 'STAFF', 'ALL') NULL COMMENT '适用身份（TIME_WINDOW 使用）',
    unit_id         INT NULL COMMENT '适用单位（NULL 表示 ALL；TIME_WINDOW 使用）',
    gender          ENUM('M', 'F', 'ALL') NULL COMMENT '适用性别（TIME_WINDOW 使用）',
    direction       ENUM('IN', 'OUT', 'BOTH') NULL COMMENT '适用进出方向（TIME_WINDOW 使用）',
    -- TIME_WINDOW allow schedule definition
    start_time      TIME NULL COMMENT '允许开始时间（TIME_WINDOW 使用）',
    end_time        TIME NULL COMMENT '允许结束时间（TIME_WINDOW 使用，可跨日）',
    days_mask       TINYINT UNSIGNED NULL COMMENT '允许星期掩码：bit0=Mon ... bit6=Sun（TIME_WINDOW 使用）',
    CONSTRAINT fk_ar_point FOREIGN KEY (access_point_id) REFERENCES access_point(access_point_id),
    CONSTRAINT fk_ar_unit  FOREIGN KEY (unit_id) REFERENCES unit(unit_id),
    -- CARD_STATUS: strictly global deny rule
    CONSTRAINT chk_ar_card_status_fields CHECK (
        rule_type <> 'CARD_STATUS'
        OR (access_point_id IS NULL AND card_id IS NULL
            AND person_type IS NULL AND unit_id IS NULL AND gender IS NULL AND direction IS NULL
            AND start_time IS NULL AND end_time IS NULL AND days_mask IS NULL)
    ),
    -- BLACKLIST: deny rule binds to (access_point_id, card_id)
    CONSTRAINT chk_ar_blacklist_fields CHECK (
        rule_type <> 'BLACKLIST'
        OR (access_point_id IS NOT NULL AND card_id IS NOT NULL
            AND person_type IS NULL AND unit_id IS NULL AND gender IS NULL AND direction IS NULL
            AND start_time IS NULL AND end_time IS NULL AND days_mask IS NULL)
    ),
    -- TIME_WINDOW: allow-window rule binds to a point + match dims + schedule
    CONSTRAINT chk_ar_time_window_fields CHECK (
        rule_type <> 'TIME_WINDOW'
        OR (access_point_id IS NOT NULL
            AND person_type IS NOT NULL AND gender IS NOT NULL AND direction IS NOT NULL
            AND start_time IS NOT NULL AND end_time IS NOT NULL AND days_mask IS NOT NULL
            AND card_id IS NULL)
    ),
    -- DEFAULT_DENY: per-point deny anchor for NO_APPLICABLE_RULE (no extra dims)
    CONSTRAINT chk_ar_default_deny_fields CHECK (
        rule_type <> 'DEFAULT_DENY'
        OR (access_point_id IS NOT NULL AND card_id IS NULL
            AND person_type IS NULL AND unit_id IS NULL AND gender IS NULL AND direction IS NULL
            AND start_time IS NULL AND end_time IS NULL AND days_mask IS NULL)
    ),
    CONSTRAINT chk_ar_days_mask CHECK (
        days_mask IS NULL OR (days_mask BETWEEN 1 AND 127)
    )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;


-- Indexes
CREATE INDEX idx_ar_point_type_enabled
    ON access_rule(access_point_id, rule_type, enabled);

CREATE INDEX idx_ar_blacklist_lookup
    ON access_rule(access_point_id, card_id, enabled);

CREATE INDEX idx_ar_time_window_lookup
    ON access_rule(access_point_id, person_type, unit_id, gender, direction, enabled);

CREATE INDEX idx_ar_default_deny_lookup
    ON access_rule(access_point_id, rule_type, enabled);



-- =========================
-- 2) access_event
-- =========================
CREATE TABLE IF NOT EXISTS access_event (
    access_event_id  BIGINT AUTO_INCREMENT PRIMARY KEY,

    card_id          VARCHAR(30) NOT NULL COMMENT '卡片编号',
    access_point_id  INT NOT NULL COMMENT '门禁点编号',
    event_time       DATETIME NOT NULL COMMENT '通行时间',
    direction        ENUM('IN', 'OUT') NOT NULL COMMENT '进出方向',

    decision         ENUM('ALLOW', 'DENY') NOT NULL COMMENT '判定结果',

    deny_reason_code ENUM(
        'CARD_STATUS_INVALID',
        'BLACKLISTED',
        'NO_APPLICABLE_RULE',
        'OUT_OF_SCHEDULE'
    ) NULL COMMENT '拒绝原因码（仅在拒绝时填写）',

    rule_id          BIGINT NULL COMMENT '命中的规则编号（仅在拒绝时填写）',

    CONSTRAINT fk_ae_card  FOREIGN KEY (card_id) REFERENCES card(card_id),
    CONSTRAINT fk_ae_point FOREIGN KEY (access_point_id) REFERENCES access_point(access_point_id),
    CONSTRAINT fk_ae_rule  FOREIGN KEY (rule_id) REFERENCES access_rule(rule_id),

    CONSTRAINT chk_ae_decision_rule_reason CHECK (
        (decision = 'ALLOW' AND deny_reason_code IS NULL AND rule_id IS NULL) OR
        (decision = 'DENY'  AND deny_reason_code IS NOT NULL AND rule_id IS NOT NULL)
    )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;


-- Indexes
CREATE INDEX idx_ae_point_time
    ON access_event(access_point_id, event_time);

CREATE INDEX idx_ae_card_time
    ON access_event(card_id, event_time);

CREATE INDEX idx_ae_decision_reason_time
    ON access_event(decision, deny_reason_code, event_time);

CREATE INDEX idx_ae_rule_time
    ON access_event(rule_id, event_time);

/* 消费/充值流水（统一表） */
CREATE TABLE IF NOT EXISTS txn (
    txn_id      BIGINT AUTO_INCREMENT PRIMARY KEY,
    card_id     VARCHAR(30) NOT NULL COMMENT '卡片编号',
    txn_time    DATETIME NOT NULL COMMENT '交易时间',
    txn_type    ENUM('PAY','RECHARGE') NOT NULL COMMENT '交易类型：消费/充值',
    amount      DECIMAL(10,2) NOT NULL COMMENT '交易金额（恒为正数）',
    merchant_id INT NULL COMMENT '商户（消费必填，充值为空）',

    CONSTRAINT fk_txn_card
      FOREIGN KEY (card_id) REFERENCES card(card_id),
    CONSTRAINT fk_txn_merchant
      FOREIGN KEY (merchant_id) REFERENCES merchant(merchant_id),
    -- T1: amount > 0
    -- T2: PAY => merchant_id IS NOT NULL
    -- T3: RECHARGE => merchant_id IS NULL
    CONSTRAINT chk_txn_rules CHECK (
      amount > 0 AND
      (
        (txn_type = 'PAY' AND merchant_id IS NOT NULL) OR
        (txn_type = 'RECHARGE' AND merchant_id IS NULL)
      )
    )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 推荐索引：按卡查账单、按时间范围统计、按商户统计
CREATE INDEX idx_txn_card_time     ON txn(card_id, txn_time);
CREATE INDEX idx_txn_time          ON txn(txn_time);
CREATE INDEX idx_txn_merchant_time ON txn(merchant_id, txn_time);
CREATE INDEX idx_txn_type_time     ON txn(txn_type, txn_time);

/* 触发器（消费不能超过校园卡余额）*/
DROP TRIGGER IF EXISTS trg_txn_before_insert;

DELIMITER $$

CREATE TRIGGER trg_txn_before_insert
BEFORE INSERT ON txn
FOR EACH ROW
BEGIN
    DECLARE v_status ENUM('ACTIVE','LOST','FROZEN');
    DECLARE v_balance DECIMAL(12,2);

    -- 1) 锁定卡记录，避免并发下余额被同时扣减导致透支
    SELECT status, wallet_balance
      INTO v_status, v_balance
    FROM card
    WHERE card_id = NEW.card_id
    FOR UPDATE;

    -- 2) 卡状态必须为 ACTIVE
    IF v_status <> 'ACTIVE' THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Card is not active; transaction denied.';
    END IF;

    -- 3) 金额必须为正（与 CHECK 一致，再兜底）
    IF NEW.amount <= 0 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Amount must be positive.';
    END IF;

    -- 4) 根据类型更新余额（只走钱包）
    IF NEW.txn_type = 'PAY' THEN
        -- 余额不足：拒绝插入
        IF v_balance < NEW.amount THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Insufficient balance; payment denied.';
        END IF;

        UPDATE card
        SET wallet_balance = wallet_balance - NEW.amount
        WHERE card_id = NEW.card_id;

    ELSEIF NEW.txn_type = 'RECHARGE' THEN
        UPDATE card
        SET wallet_balance = wallet_balance + NEW.amount
        WHERE card_id = NEW.card_id;

    ELSE
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Invalid txn_type.';
    END IF;
END$$

DELIMITER ;

/* 触发器（一个人只能绑定一张ACTIVE的卡） */
DROP TRIGGER IF EXISTS trg_student_card_one_active;

DELIMITER $$

CREATE TRIGGER trg_student_card_one_active
BEFORE INSERT ON student_card
FOR EACH ROW
BEGIN
    -- 如果要绑定的这张卡是 ACTIVE，检查该学生是否已有 ACTIVE 卡
    IF EXISTS (
        SELECT 1
        FROM card c
        WHERE c.card_id = NEW.card_id
          AND c.status = 'ACTIVE'
    ) THEN
        IF EXISTS (
            SELECT 1
            FROM student_card sc
            JOIN card c2 ON c2.card_id = sc.card_id
            WHERE sc.student_id = NEW.student_id
              AND c2.status = 'ACTIVE'
        ) THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Student already has an ACTIVE card; report loss before binding a new one.';
        END IF;
    END IF;
END$$

DELIMITER ;

DROP TRIGGER IF EXISTS trg_staff_card_one_active;

DELIMITER $$

CREATE TRIGGER trg_staff_card_one_active
BEFORE INSERT ON staff_card
FOR EACH ROW
BEGIN
    IF EXISTS (
        SELECT 1
        FROM card c
        WHERE c.card_id = NEW.card_id
          AND c.status = 'ACTIVE'
    ) THEN
        IF EXISTS (
            SELECT 1
            FROM staff_card tc
            JOIN card c2 ON c2.card_id = tc.card_id
            WHERE tc.staff_id = NEW.staff_id
              AND c2.status = 'ACTIVE'
        ) THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Staff already has an ACTIVE card; report loss before binding a new one.';
        END IF;
    END IF;
END$$

DELIMITER ;

/* 触发器（改变卡状态为ACTIVE时不能有别的ACTIVE卡） */
DROP TRIGGER IF EXISTS trg_card_status_one_active;

DELIMITER $$

CREATE TRIGGER trg_card_status_one_active
BEFORE UPDATE ON card
FOR EACH ROW
BEGIN
    -- 仅在把状态改成 ACTIVE 时检查
    IF NEW.status = 'ACTIVE' AND OLD.status <> 'ACTIVE' THEN

        -- 若该卡属于某学生，检查该学生其他卡是否已有 ACTIVE
        IF EXISTS (
            SELECT 1
            FROM student_card sc
            WHERE sc.card_id = NEW.card_id
        ) THEN
            IF EXISTS (
                SELECT 1
                FROM student_card sc2
                JOIN card c2 ON c2.card_id = sc2.card_id
                WHERE sc2.student_id = (SELECT sc3.student_id FROM student_card sc3 WHERE sc3.card_id = NEW.card_id LIMIT 1)
                  AND c2.status = 'ACTIVE'
                  AND c2.card_id <> NEW.card_id
            ) THEN
                SIGNAL SQLSTATE '45000'
                    SET MESSAGE_TEXT = 'Cannot activate this card: student already has another ACTIVE card.';
            END IF;
        END IF;

        -- 若该卡属于某教职工，检查该教职工其他卡是否已有 ACTIVE
        IF EXISTS (
            SELECT 1
            FROM staff_card tc
            WHERE tc.card_id = NEW.card_id
        ) THEN
            IF EXISTS (
                SELECT 1
                FROM staff_card tc2
                JOIN card c2 ON c2.card_id = tc2.card_id
                WHERE tc2.staff_id = (SELECT tc3.staff_id FROM staff_card tc3 WHERE tc3.card_id = NEW.card_id LIMIT 1)
                  AND c2.status = 'ACTIVE'
                  AND c2.card_id <> NEW.card_id
            ) THEN
                SIGNAL SQLSTATE '45000'
                    SET MESSAGE_TEXT = 'Cannot activate this card: staff already has another ACTIVE card.';
            END IF;
        END IF;

    END IF;
END$$

DELIMITER ;

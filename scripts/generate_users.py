# scripts/generate_users.py
import random
from datetime import datetime
import bcrypt

from db import get_conn, execute, commit, rollback

def gen_password_hash(password: str) -> str:
    return bcrypt.hashpw(
        password.encode('utf-8'),
        bcrypt.gensalt()
    ).decode('utf-8')


def student():
    # ========= 配置区 =========
    NUM_STUDENTS = 30
    START_STUDENT_ID = 2300000100  # 避开你手工建的 2300000001
    DEFAULT_PASSWORD = 'stu123'
    INITIAL_BALANCE = 200.0
    UNIT_NAMES = ['计算机学院', '元培学院', '智能学院', '工学院']
    GRADE = '2023'
    NAME_LIST = ['罗阳旭', '贾智勇', '吴经义', 
                '咸浩波', '马宏浚', '茹宾白', 
                '瞿宇寰', '蔚立轩', '苏锐翰', 
                '汤承弼', '漕康盛', '王盛明翰', 
                '双嘉德', '王以明', '夏伟兆',
                '任琴心', '石怡然', '程念露',
                '王明明', '杨平夏', '董晓灵',
                '顾晏然', '林谷枫', '周言文',
                '邵丽泽', '王子明', '唐安娜', 
                '赖滢莹', '刘皎洁', '宋赫然'
                ]
    # ==========================
    conn = get_conn()
    try:
        cur = conn.cursor()

        pwd_hash = gen_password_hash(DEFAULT_PASSWORD)

        for i in range(NUM_STUDENTS):
            UNIT_NAME = random.choice(UNIT_NAMES)
            # 1. 查 unit_id
            cur.execute(
                "SELECT unit_id FROM unit WHERE unit_name = %s",
                (UNIT_NAME, )
            )
            row = cur.fetchone()
            if not row:
                raise RuntimeError(f'Unit {UNIT_NAME} not found')
            print(row)
            unit_id = row[0]
            student_id = str(START_STUDENT_ID + i)
            
            name = NAME_LIST[i]
            card_id = f'CARD_STU_{student_id}'

            # --- student ---
            execute(conn, """
                INSERT INTO student (
                    student_id, name, gender, phone, email,
                    password_hash, unit_id, grade
                )
                VALUES (%s, %s, %s, NULL, %s, %s, %s, %s)
            """, (
                student_id,
                name,
                'M' if i < 15 else 'F',
                f'{student_id}@stu.pku.edu.cn',
                pwd_hash,
                unit_id,
                GRADE
            ))

            # --- card（默认 ACTIVE）---
            execute(conn, """
                INSERT INTO card (card_id, status, wallet_balance)
                VALUES (%s, 'ACTIVE', 0.00)
            """, (card_id,))

            # --- 绑定（触发“一人一 ACTIVE 卡”检查）---
            execute(conn, """
                INSERT INTO student_card (student_id, card_id)
                VALUES (%s, %s)
            """, (student_id, card_id))

            # --- 初始充值（触发器自动加余额）---
            execute(conn, """
                INSERT INTO txn (card_id, txn_time, txn_type, amount)
                VALUES (%s, %s, 'RECHARGE', %s)
            """, (
                card_id,
                datetime.now(),
                INITIAL_BALANCE
            ))

            print(f'✔ created student {student_id}, card {card_id}')

        commit(conn)
        print('🎉 generate_users completed')

    except Exception as e:
        rollback(conn)
        print('❌ error occurred, rollback')
        raise e

    finally:
        conn.close()

def staff():
    # ========= 配置区 =========
    NUM_STAFFS = 10
    START_STAFF_ID = 10  # 避开你手工建的 2300000001
    DEFAULT_PASSWORD = 'staff123'
    INITIAL_BALANCE = 300.0

    NAME_LIST = [
        '宋俊英', '林阳成', '马弘', '沈擎', '袁孜', 
        '张兰娜', '何玲琳', '黄曼安', '刘亿', '林嵘'
    ]
    ID_NUMBER_LIST = [
        '13053319910801387X',
        '140623199302086698',
        '530102199406126854',
        '371722197701261557',
        '230505197508073694',
        '141027198112283729',
        '410311199411261348',
        '220421197601157940',
        '210224198307022763',
        '371426198208197604'
    ]
    # ==========================
    conn = get_conn()
    try:
        cur = conn.cursor()

        pwd_hash = gen_password_hash(DEFAULT_PASSWORD)

        for i in range(NUM_STAFFS):
            unit_id = str(random.choice(range(1, 7)))
            staff_id = f"T{START_STAFF_ID + i:04d}"
            
            name = NAME_LIST[i]
            card_id = f'CARD_STAFF_{START_STAFF_ID + i:03d}'
            id_number = ID_NUMBER_LIST[i]

            # --- student ---
            execute(conn, """
                INSERT INTO staff (
                    staff_id, name, gender, id_number, phone, email,
                    password_hash, unit_id
                )
                VALUES (%s, %s, %s, %s, NULL, %s, %s, %s)
            """, (
                staff_id,
                name,
                'M' if i < 5 else 'F',
                id_number,
                f'{staff_id}@pku.edu.cn',
                pwd_hash,
                unit_id,
            ))

            # --- card（默认 ACTIVE）---
            execute(conn, """
                INSERT INTO card (card_id, status, wallet_balance)
                VALUES (%s, 'ACTIVE', 0.00)
            """, (card_id,))

            # --- 绑定（触发“一人一 ACTIVE 卡”检查）---
            execute(conn, """
                INSERT INTO staff_card (staff_id, card_id)
                VALUES (%s, %s)
            """, (staff_id, card_id))

            # --- 初始充值（触发器自动加余额）---
            execute(conn, """
                INSERT INTO txn (card_id, txn_time, txn_type, amount)
                VALUES (%s, %s, 'RECHARGE', %s)
            """, (
                card_id,
                datetime.now(),
                INITIAL_BALANCE
            ))

            print(f'✔ created staff {staff_id}, card {card_id}')

        commit(conn)
        print('🎉 generate_users completed')

    except Exception as e:
        rollback(conn)
        print('❌ error occurred, rollback')
        raise e

    finally:
        conn.close()

if __name__ == '__main__':
    student()
    staff()

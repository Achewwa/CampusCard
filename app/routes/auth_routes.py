from flask import Blueprint, render_template, request, session, redirect, url_for, flash
from db import fetch_one, execute, commit, rollback
from utils.security import verify_password, hash_password
import re
from services.auth_register_service import (
    list_units,
    student_exists,
    staff_exists,
    staff_id_number_exists
)


bp = Blueprint('auth', __name__)

@bp.get('/login')
def login_get():
    return render_template('login.html')

@bp.post('/login')
def login_post():
    role = (request.form.get('role') or '').strip().upper()
    username = (request.form.get('username') or '').strip()
    password = request.form.get('password') or ''

    if role not in ('STUDENT', 'STAFF', 'ADMIN'):
        flash('请选择正确的登录身份。')
        return redirect(url_for('auth.login_get'))

    if not username or not password:
        flash('请输入账号与密码。')
        return redirect(url_for('auth.login_get'))

    if role == 'STUDENT':
        row = fetch_one(
            'SELECT student_id AS user_id, name AS display_name, unit_id, password_hash '
            'FROM student WHERE student_id=%s',
            (username,)
        )
    elif role == 'STAFF':
        row = fetch_one(
            'SELECT staff_id AS user_id, name AS display_name, unit_id, password_hash '
            'FROM staff WHERE staff_id=%s',
            (username,)
        )
    else:
        row = fetch_one(
            'SELECT admin_id AS admin_id, username AS user_id, username AS display_name, password_hash '
            'FROM admin WHERE username=%s',
            (username,)
        )
        if row is not None:
            row['unit_id'] = None

    if row is None:
        flash('账号不存在或身份选择错误。')
        return redirect(url_for('auth.login_get'))

    if not verify_password(row['password_hash'], password):
        flash('密码错误。')
        return redirect(url_for('auth.login_get'))

    session.clear()
    session['role'] = role
    session['user_id'] = row['user_id']
    session['unit_id'] = row.get('unit_id')
    session['display_name'] = row.get('display_name')

    return redirect(url_for('main.dashboard'))

@bp.post('/logout')
def logout_post():
    session.clear()
    return redirect(url_for('auth.login_get'))

@bp.get('/register')
def register_page():
    units = list_units()
    return render_template('register.html', units=units, form={})


@bp.post('/register')
def register_submit():
    role = (request.form.get('role') or '').strip().upper()

    # 通用字段
    user_id = (request.form.get('user_id') or '').strip()
    name = (request.form.get('name') or '').strip()
    gender = (request.form.get('gender') or '').strip().upper()
    unit_id = (request.form.get('unit_id') or '').strip()
    phone = (request.form.get('phone') or '').strip()
    email = (request.form.get('email') or '').strip()
    password = request.form.get('password') or ''
    password2 = request.form.get('password2') or ''

    # 学生专属
    grade = (request.form.get('grade') or '').strip()

    # 教职工专属
    id_number = (request.form.get('id_number') or '').strip()

    # 用于回填表单
    form = {
        'role': role,
        'user_id': user_id,
        'name': name,
        'gender': gender,
        'unit_id': unit_id,
        'phone': phone,
        'email': email,
        'grade': grade,
        'id_number': id_number,
    }

    units = list_units()

    if role not in ['STUDENT', 'STAFF']:
        flash('只允许注册学生或教职工。', 'error')
        return render_template('register.html', units=units, form=form)

    # 基础校验
    if not user_id or not name or not gender or not unit_id or not password:
        flash('学号/工号、姓名、性别、单位、密码为必填。', 'error')
        return render_template('register.html', units=units, form=form)

    if gender not in ['M', 'F']:
        flash('性别必须为 M 或 F。', 'error')
        return render_template('register.html', units=units, form=form)

    if password != password2:
        flash('两次密码输入不一致。', 'error')
        return render_template('register.html', units=units, form=form)

    if not unit_id.isdigit():
        flash("单位选择异常：unit_id 必须为数字。", 'error')
        return render_template('register.html', units=units, form=form)

    # 学号/工号格式校验：按需放宽
    if not re.fullmatch(r'[A-Za-z0-9_]{3,20}', user_id):
        flash('学号/工号格式不合法（建议字母数字下划线，3~20 位）。', 'error')
        return render_template('register.html', units=units, form=form)

    try:
        if role == 'STUDENT':
            if not grade:
                flash('学生注册需要填写年级。', 'error')
                return render_template('register.html', units=units, form=form)

            if student_exists(user_id):
                flash('该学号已存在，无法重复注册。', 'error')
                return render_template('register.html', units=units, form=form)

            execute(
                """
                INSERT INTO student(student_id, name, gender, phone, email, password_hash, unit_id, grade)
                VALUES(%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    user_id,
                    name,
                    gender,
                    phone or None,
                    email or None,
                    hash_password(password),
                    int(unit_id),
                    grade,
                )
            )
            commit()
            flash('学生注册成功，请登录。', 'success')
            return redirect('/login')

        # STAFF
        if not id_number:
            flash('教职工注册需要填写身份证号。', 'error')
            return render_template('register.html', units=units, form=form)

        if staff_exists(user_id):
            flash('该工号已存在，无法重复注册。', 'error')
            return render_template('register.html', units=units, form=form)

        if staff_id_number_exists(id_number):
            flash('该身份证号已被使用。', 'error')
            return render_template('register.html', units=units, form=form)

        execute(
            """
            INSERT INTO staff(staff_id, name, gender, id_number, phone, email, password_hash, unit_id)
            VALUES(%s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                user_id,
                name,
                gender,
                id_number,
                phone or None,
                email or None,
                hash_password(password),
                int(unit_id),
            )
        )
        commit()
        flash('教职工注册成功，请登录。', 'success')
        return redirect('/login')

    except Exception as e:
        rollback()
        flash(f'注册失败：{e}', 'error')
        return render_template('register.html', units=units, form=form)
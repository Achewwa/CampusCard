import re
from flask import (
    Blueprint, session, 
    render_template, request, 
    abort, redirect, 
    url_for, flash, 
    jsonify, current_app
)
from utils.decorators import login_required, require_roles
from services.admin_student_service import (
    list_units, count_students, list_students_page,
    get_student_by_id, create_student,
    get_student_detail, update_student,
    count_student_cards, delete_student,
    list_student_card_ids,
    list_students_without_cards
)
from services.admin_staff_service import (
    list_units as list_units_staff,
    count_staff,
    list_staff_page,
    get_staff_detail,
    exists_staff_id,
    exists_id_number,
    create_staff,
    update_staff,
    count_staff_cards,
    delete_staff,
    list_staff_card_ids,
    list_staff_without_cards
)
from services.admin_card_service import (
    get_card_by_id,
    create_card,
    update_card_status,
    is_card_bound,
    bind_card_to_student,
    bind_card_to_staff,
    student_exists,
    staff_exists,
    find_active_card_for_user,
    list_cards_count,
    list_cards_page,
    unbind_card
)
from services.admin_unit_service import (
    list_units,
    get_unit,
    create_unit,
    update_unit,
    can_delete_unit,
    delete_unit,
)

from services.admin_merchant_service import (
    list_merchant_types,
    create_merchant_type,
    update_merchant_type,
    can_delete_merchant_type,
    delete_merchant_type,

    list_merchants,
    create_merchant,
    update_merchant,
    can_delete_merchant,
    delete_merchant,
)

from services.admin_access_service import (
    list_buildings,
    create_building,
    update_building,
    can_delete_building,
    delete_building,

    list_access_points,
    create_access_point,
    update_access_point,
    can_delete_access_point,
    delete_access_point,

    list_access_rules_by_point,
    can_delete_access_rule,
    create_blacklist_rule,
    update_blacklist_rule,
    create_time_window_rule,
    update_time_window_rule,
    update_default_deny_meta,
    delete_access_rule,
)

from db import commit, rollback, get_conn
from utils.security import hash_password
import pymysql
from markupsafe import escape
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import subprocess

bp = Blueprint('admin', __name__, url_prefix='/admin')

@bp.get('/')
@login_required
@require_roles('ADMIN')
def admin_dashboard():
    # 这里先只展示 session 信息，后面逐步扩展成统计卡片数/人员数等
    return render_template(
        'admin_dashboard.html',
        role=session.get('role'),
        user_id=session.get('user_id'),
        display_name=session.get('display_name'),
        unit_id=session.get('unit_id'),
    )

@bp.get('/students')
@login_required
@require_roles('ADMIN')
def admin_students():
    # 筛选：unit_id（学院）
    unit_id_raw = (request.args.get('unit_id') or '').strip()
    unit_id = None
    if unit_id_raw:
        try:
            unit_id = int(unit_id_raw)
        except ValueError:
            unit_id = None

    # 筛选：关键词（学号精确 / 姓名模糊）
    keyword = (request.args.get('kw') or '').strip()
    if not keyword:
        keyword = None

    # 分页
    page_raw = (request.args.get('page') or '').strip()
    try:
        page = int(page_raw) if page_raw else 1
    except ValueError:
        page = 1
    if page < 1:
        page = 1

    per_page = 30
    offset = (page - 1) * per_page

    units = list_units()

    total = count_students(unit_id=unit_id, keyword=keyword)
    total_pages = (total + per_page - 1) // per_page if total > 0 else 0

    if total_pages > 0 and page > total_pages:
        page = total_pages
        offset = (page - 1) * per_page

    rows = list_students_page(
        unit_id=unit_id,
        keyword=keyword,
        offset=offset,
        limit=per_page,
    )

    return render_template(
        'admin_students.html',
        units=units,
        rows=rows,
        q_unit_id=unit_id,
        q_kw=keyword or '',
        page=page,
        per_page=per_page,
        total=total,
        total_pages=total_pages,
    )

_EMAIL_RE = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')


def _validate_student_form(student_id: str, name: str, gender: str, phone: str, email: str, grade: str, unit_id_raw: str) -> int:
    if not student_id or len(student_id) > 20:
        raise ValueError('学号不能为空，且长度不超过 20。')
    if not name or len(name) > 50:
        raise ValueError('姓名不能为空，且长度不超过 50。')
    if gender not in ('M', 'F'):
        raise ValueError('性别取值不正确。')
    if phone and len(phone) > 30:
        raise ValueError('电话长度过长。')
    if email:
        if len(email) > 100 or not _EMAIL_RE.match(email):
            raise ValueError('邮箱格式不正确。')
    if not grade or len(grade) > 20:
        raise ValueError('年级不能为空，且长度不超过 20。')

    try:
        unit_id = int(unit_id_raw)
    except ValueError:
        raise ValueError('学院选择不正确。')

    return unit_id


@bp.get('/students/create')
@login_required
@require_roles('ADMIN')
def admin_students_create_page():
    units = list_units()
    return render_template(
        'admin_student_create.html',
        units=units
    )


@bp.post('/students/create')
@login_required
@require_roles('ADMIN')
def admin_students_create_submit():
    student_id = (request.form.get('student_id') or '').strip()
    name = (request.form.get('name') or '').strip()
    gender = (request.form.get('gender') or '').strip()
    phone = (request.form.get('phone') or '').strip()
    email = (request.form.get('email') or '').strip()
    grade = (request.form.get('grade') or '').strip()
    unit_id_raw = (request.form.get('unit_id') or '').strip()

    try:
        unit_id = _validate_student_form(student_id, name, gender, phone, email, grade, unit_id_raw)

        # 学号唯一性
        if get_student_by_id(student_id):
            flash('该学号已存在。', 'error')
            return redirect(url_for('admin.admin_students_create_page'))

        # 初始密码：123456
        pwd_hash = hash_password('123456')

        affected = create_student(
            student_id=student_id,
            name=name,
            gender=gender,
            phone=phone,
            email=email,
            unit_id=unit_id,
            grade=grade,
            password_hash=pwd_hash,
        )

        if affected > 0:
            commit()
            flash('学生已创建（初始密码：123456）。', 'success')
            return redirect(url_for('admin.admin_students'))
        rollback()
        flash('创建失败，请稍后重试。', 'error')
        return redirect(url_for('admin.admin_students_create_page'))

    except ValueError as e:
        rollback()
        flash(str(e), 'error')
        return redirect(url_for('admin.admin_students_create_page'))
    except Exception:
        rollback()
        flash('创建失败，请稍后重试。', 'error')
        return redirect(url_for('admin.admin_students_create_page'))
    
@bp.get('/students/<student_id>/edit')
@login_required
@require_roles('ADMIN')
def admin_students_edit_page(student_id: str):
    units = list_units()
    row = get_student_detail(student_id)
    if not row:
        abort(404)

    return render_template(
        'admin_student_edit.html',
        units=units,
        row=row
    )


@bp.post('/students/<student_id>/edit')
@login_required
@require_roles('ADMIN')
def admin_students_edit_submit(student_id: str):
    name = (request.form.get('name') or '').strip()
    gender = (request.form.get('gender') or '').strip()
    phone = (request.form.get('phone') or '').strip()
    email = (request.form.get('email') or '').strip()
    grade = (request.form.get('grade') or '').strip()
    unit_id_raw = (request.form.get('unit_id') or '').strip()

    try:
        unit_id = _validate_student_form(
            student_id,
            name,
            gender,
            phone,
            email,
            grade,
            unit_id_raw
        )

        affected = update_student(
            student_id=student_id,
            name=name,
            gender=gender,
            phone=phone,
            email=email,
            unit_id=unit_id,
            grade=grade
        )

        if affected > 0:
            commit()
            flash('学生信息已更新。', 'success')
        else:
            rollback()
            flash('未发生更新（信息未变化）。', 'info')

        # ✅ 关键修改：留在编辑页
        return redirect(
            url_for('admin.admin_students_edit_page', student_id=student_id)
        )

    except ValueError as e:
        rollback()
        flash(str(e), 'error')
        return redirect(
            url_for('admin.admin_students_edit_page', student_id=student_id)
        )
    except Exception:
        rollback()
        flash('更新失败，请稍后重试。', 'error')
        return redirect(
            url_for('admin.admin_students_edit_page', student_id=student_id)
        )


@bp.post('/students/<student_id>/delete')
@login_required
@require_roles('ADMIN')
def admin_students_delete(student_id: str):
    try:
        row = get_student_detail(student_id)
        if not row:
            abort(404)

        bound_cnt = count_student_cards(student_id)
        if bound_cnt > 0:
            card_ids = list_student_card_ids(student_id)
            first_card = card_ids[0] if card_ids else ''

            link = url_for('admin.admin_cards', kw=first_card) if first_card else url_for('admin.admin_cards')

            msg = (
                f'删除失败：该学生已绑定 {bound_cnt} 张卡片。'
                f'请先前往 <a href=\'{link}\'>卡片管理</a> 解除绑定（可按卡号定位：{escape(first_card)}）。'
            )

            flash(msg, 'error')
            return redirect(url_for('admin.admin_students'))

        affected = delete_student(student_id)
        if affected > 0:
            commit()
            flash('学生已删除。', 'success')
        else:
            rollback()
            flash('删除失败：未删除任何记录。', 'error')

    except Exception:
        rollback()
        flash('删除失败，请稍后重试。', 'error')

    # 关键修复：回到学生列表
    return redirect(url_for('admin.admin_students'))


_EMAIL_RE = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')

def _validate_staff_form(staff_id: str, name: str, gender: str, id_number: str, phone: str, email: str, unit_id_raw: str) -> int:
    if not staff_id or len(staff_id) > 20:
        raise ValueError('工号不能为空，且长度不超过 20。')
    if not name or len(name) > 50:
        raise ValueError('姓名不能为空，且长度不超过 50。')
    if gender not in ('M', 'F'):
        raise ValueError('性别取值不正确。')
    if not id_number or len(id_number) > 30:
        raise ValueError('身份证号不能为空，且长度不超过 30。')
    if phone and len(phone) > 30:
        raise ValueError('电话长度过长。')
    if email:
        if len(email) > 100 or not _EMAIL_RE.match(email):
            raise ValueError('邮箱格式不正确。')
    try:
        unit_id = int(unit_id_raw)
    except ValueError:
        raise ValueError('学院/单位选择不正确。')
    return unit_id

@bp.get('/staff')
@login_required
@require_roles('ADMIN')
def admin_staff():
    unit_id_raw = (request.args.get('unit_id') or '').strip()
    unit_id = None
    if unit_id_raw:
        try:
            unit_id = int(unit_id_raw)
        except ValueError:
            unit_id = None

    keyword = (request.args.get('kw') or '').strip()
    if not keyword:
        keyword = None

    page_raw = (request.args.get('page') or '').strip()
    try:
        page = int(page_raw) if page_raw else 1
    except ValueError:
        page = 1
    if page < 1:
        page = 1

    per_page = 30
    offset = (page - 1) * per_page

    units = list_units_staff()
    total = count_staff(unit_id=unit_id, keyword=keyword)
    total_pages = (total + per_page - 1) // per_page if total > 0 else 0

    if total_pages > 0 and page > total_pages:
        page = total_pages
        offset = (page - 1) * per_page

    rows = list_staff_page(unit_id=unit_id, keyword=keyword, offset=offset, limit=per_page)

    return render_template(
        'admin_staff.html',
        units=units,
        rows=rows,
        q_unit_id=unit_id,
        q_kw=keyword or '',
        page=page,
        per_page=per_page,
        total=total,
        total_pages=total_pages,
    )

@bp.get('/staff/create')
@login_required
@require_roles('ADMIN')
def admin_staff_create_page():
    units = list_units_staff()
    return render_template('admin_staff_create.html', units=units)


@bp.post('/staff/create')
@login_required
@require_roles('ADMIN')
def admin_staff_create_submit():
    staff_id = (request.form.get('staff_id') or '').strip()
    name = (request.form.get('name') or '').strip()
    gender = (request.form.get('gender') or '').strip()
    id_number = (request.form.get('id_number') or '').strip()
    phone = (request.form.get('phone') or '').strip()
    email = (request.form.get('email') or '').strip()
    unit_id_raw = (request.form.get('unit_id') or '').strip()

    try:
        unit_id = _validate_staff_form(staff_id, name, gender, id_number, phone, email, unit_id_raw)

        if exists_staff_id(staff_id):
            flash('该工号已存在。', 'error')
            return redirect(url_for('admin.admin_staff_create_page'))

        if exists_id_number(id_number):
            flash('该身份证号已存在。', 'error')
            return redirect(url_for('admin.admin_staff_create_page'))

        pwd_hash = hash_password('123456')

        affected = create_staff(
            staff_id=staff_id,
            name=name,
            gender=gender,
            id_number=id_number,
            phone=phone,
            email=email,
            unit_id=unit_id,
            password_hash=pwd_hash
        )

        if affected > 0:
            commit()
            flash('教职工已创建（初始密码：123456）。', 'success')
            return redirect(url_for('admin.admin_staff'))

        rollback()
        flash('创建失败，请稍后重试。', 'error')
        return redirect(url_for('admin.admin_staff_create_page'))

    except ValueError as e:
        rollback()
        flash(str(e), 'error')
        return redirect(url_for('admin.admin_staff_create_page'))
    except Exception:
        rollback()
        flash('创建失败，请稍后重试。', 'error')
        return redirect(url_for('admin.admin_staff_create_page'))

@bp.get('/staff/<staff_id>/edit')
@login_required
@require_roles('ADMIN')
def admin_staff_edit_page(staff_id: str):
    units = list_units_staff()
    row = get_staff_detail(staff_id)
    if not row:
        abort(404)
    return render_template('admin_staff_edit.html', units=units, row=row)


@bp.post('/staff/<staff_id>/edit')
@login_required
@require_roles('ADMIN')
def admin_staff_edit_submit(staff_id: str):
    name = (request.form.get('name') or '').strip()
    gender = (request.form.get('gender') or '').strip()
    id_number = (request.form.get('id_number') or '').strip()
    phone = (request.form.get('phone') or '').strip()
    email = (request.form.get('email') or '').strip()
    unit_id_raw = (request.form.get('unit_id') or '').strip()

    try:
        unit_id = _validate_staff_form(staff_id, name, gender, id_number, phone, email, unit_id_raw)

        # 身份证号唯一性（排除自身）
        if exists_id_number(id_number, exclude_staff_id=staff_id):
            flash('该身份证号已存在。', 'error')
            return redirect(url_for('admin.admin_staff_edit_page', staff_id=staff_id))

        affected = update_staff(
            staff_id=staff_id,
            name=name,
            gender=gender,
            id_number=id_number,
            phone=phone,
            email=email,
            unit_id=unit_id
        )

        if affected > 0:
            commit()
            flash('教职工信息已更新。', 'success')
        else:
            rollback()
            flash('未发生更新（信息未变化）。', 'info')

        # 留在编辑页（与你对学生编辑的偏好一致）
        return redirect(url_for('admin.admin_staff_edit_page', staff_id=staff_id))

    except ValueError as e:
        rollback()
        flash(str(e), 'error')
        return redirect(url_for('admin.admin_staff_edit_page', staff_id=staff_id))
    except Exception:
        rollback()
        flash('更新失败，请稍后重试。', 'error')
        return redirect(url_for('admin.admin_staff_edit_page', staff_id=staff_id))

@bp.post('/staff/<staff_id>/delete')
@login_required
@require_roles('ADMIN')
def admin_staff_delete(staff_id: str):
    try:
        row = get_staff_detail(staff_id)
        if not row:
            abort(404)

        bound_cnt = count_staff_cards(staff_id)
        if bound_cnt > 0:
            # 取一张卡号做定位入口
            card_ids = list_staff_card_ids(staff_id)
            first_card = card_ids[0] if card_ids else ''

            # 跳到卡片管理并定位到该卡
            # url_for 用 query 参数更标准
            link = url_for('admin.admin_cards', kw=first_card) if first_card else url_for('admin.admin_cards')

            staff_id_safe = escape(staff_id)
            msg = (
                f'删除失败：该教职工已绑定 {bound_cnt} 张卡片。'
                f'请先前往 <a href=\'{link}\'>卡片管理</a> 解除绑定（可按卡号定位：{escape(first_card)}）。'
            )

            rollback()
            flash(msg, 'error')
            return redirect(url_for('admin.admin_staff'))

        affected = delete_staff(staff_id)
        if affected > 0:
            commit()
            flash('教职工已删除。', 'success')
        else:
            rollback()
            flash('删除失败：未删除任何记录。', 'error')

    except Exception:
        rollback()
        flash('删除失败，请稍后重试。', 'error')

    return redirect(url_for('admin.admin_staff'))

@bp.get('/cards')
@login_required
@require_roles('ADMIN')
def admin_cards():
    q_status = (request.args.get('status') or '').strip().upper()
    if q_status not in ('ACTIVE', 'FROZEN', 'LOST'):
        q_status = ''

    q_bound_raw = (request.args.get('bound') or '').strip()
    q_bound = None
    if q_bound_raw in ('0', '1'):
        q_bound = int(q_bound_raw)

    q_kw = (request.args.get('kw') or '').strip()
    if not q_kw:
        q_kw = ''

    page_raw = (request.args.get('page') or '').strip()
    try:
        page = int(page_raw) if page_raw else 1
    except ValueError:
        page = 1
    if page < 1:
        page = 1

    per_page = 30
    offset = (page - 1) * per_page

    total = list_cards_count(
        status=q_status or None,
        bound=q_bound,
        keyword=q_kw or None
    )
    total_pages = (total + per_page - 1) // per_page if total > 0 else 0
    if total_pages > 0 and page > total_pages:
        page = total_pages
        offset = (page - 1) * per_page

    rows = list_cards_page(
        status=q_status or None,
        bound=q_bound,
        keyword=q_kw or None,
        offset=offset,
        limit=per_page
    )

    return render_template(
        'admin_cards.html',
        rows=rows,
        q_status=q_status,
        q_bound=q_bound_raw,
        q_kw=q_kw,
        page=page,
        per_page=per_page,
        total=total,
        total_pages=total_pages,
    )


@bp.get('/cards/issue')
@login_required
@require_roles('ADMIN')
def admin_cards_issue_page():
    return render_template('admin_cards_issue.html')

@bp.post('/cards/issue')
@login_required
@require_roles('ADMIN')
def admin_cards_issue_submit():
    role = (request.form.get('role') or '').strip().upper()  # STUDENT / STAFF
    user_id = (request.form.get('user_id') or '').strip()
    card_id = (request.form.get('card_id') or '').strip()
    activate_now = (request.form.get('activate_now') or '').strip() == '1'
    freeze_old = (request.form.get('freeze_old') or '').strip() == '1'

    if role not in ('STUDENT', 'STAFF'):
        flash('用户类型不正确。', 'error')
        return redirect(url_for('admin.admin_cards_issue_page'))

    if not user_id:
        flash('学号/工号不能为空。', 'error')
        return redirect(url_for('admin.admin_cards_issue_page'))

    if not card_id or len(card_id) > 30:
        flash('卡号不能为空，且长度不超过 30。', 'error')
        return redirect(url_for('admin.admin_cards_issue_page'))

    try:
        # 1) 用户存在性检查
        if role == 'STUDENT':
            if not student_exists(user_id):
                flash('学生不存在。', 'error')
                return redirect(url_for('admin.admin_cards_issue_page'))
        else:
            if not staff_exists(user_id):
                flash('教职工不存在。', 'error')
                return redirect(url_for('admin.admin_cards_issue_page'))

        # 2) 卡必须不存在（否则会重复开户）
        if get_card_by_id(card_id):
            flash('该卡号已存在。', 'error')
            return redirect(url_for('admin.admin_cards_issue_page'))

        # 3) 新卡开户：默认 FROZEN（避免不绑定就 ACTIVE）
        create_card(card_id, status='FROZEN')

        # 4) 绑定：保证同一张卡不会重复绑定到别人
        if is_card_bound(card_id):
            rollback()
            flash('该卡已被绑定（数据异常），请更换卡号。', 'error')
            return redirect(url_for('admin.admin_cards_issue_page'))

        if role == 'STUDENT':
            bind_card_to_student(card_id, user_id)
        else:
            bind_card_to_staff(card_id, user_id)

        # 5) 立即激活：一键换卡（冻结旧 ACTIVE → 激活新卡）
        if activate_now:
            old_active = find_active_card_for_user(role, user_id)
            if old_active and freeze_old:
                # 冻结旧卡
                update_card_status(old_active, 'FROZEN')

            # 激活新卡
            update_card_status(card_id, 'ACTIVE')

        commit()

        if activate_now:
            flash('发卡成功：新卡已绑定并激活（如存在旧 ACTIVE 卡已自动冻结）。', 'success')
        else:
            flash('发卡成功：新卡已绑定（当前为 FROZEN，可稍后激活）。', 'success')

        return redirect(url_for('admin.admin_cards'))

    except (pymysql.err.OperationalError, pymysql.err.InternalError) as e:
        rollback()
        msg = str(e)
        if 'Cannot activate this card' in msg:
            if 'student' in msg:
                flash('激活失败：该学生已存在另一张 ACTIVE 卡。已完成发卡与绑定，但未能激活。', 'error')
            elif 'staff' in msg:
                flash('激活失败：该教职工已存在另一张 ACTIVE 卡。已完成发卡与绑定，但未能激活。', 'error')
            else:
                flash('激活失败：该用户已存在另一张 ACTIVE 卡。已完成发卡与绑定，但未能激活。', 'error')
        else:
            flash(f'发卡失败：{msg}', 'error')
        return redirect(url_for('admin.admin_cards_issue_page'))

@bp.post('/cards/<card_id>/status')
@login_required
@require_roles('ADMIN')
def admin_cards_status_submit(card_id: str):
    status = (request.form.get('status') or '').strip().upper()
    next_url = (request.form.get('next') or '').strip()

    if status not in ('ACTIVE', 'FROZEN', 'LOST'):
        flash('状态不正确。', 'error')
        return redirect(next_url or url_for('admin.admin_cards'))

    try:
        if not get_card_by_id(card_id):
            abort(404)

        affected = update_card_status(card_id, status)
        if affected > 0:
            commit()
            flash('卡状态已更新。', 'success')
        else:
            rollback()
            flash('未发生更新（状态未变化）。', 'info')

    except (pymysql.err.OperationalError, pymysql.err.InternalError) as e:
        rollback()
        msg = str(e)
        # 触发器 SIGNAL SQLSTATE '45000' 通常会以 (1644, '...') 的形式出现
        if 'Cannot activate this card' in msg:
            # 给中文提示（更友好）
            if 'student' in msg:
                flash('启用失败：该学生已存在另一张 ACTIVE 卡。请先冻结/挂失旧卡。', 'error')
            elif 'staff' in msg:
                flash('启用失败：该教职工已存在另一张 ACTIVE 卡。请先冻结/挂失旧卡。', 'error')
            else:
                flash('启用失败：该用户已存在另一张 ACTIVE 卡。', 'error')
        else:
            flash(f'更新失败：{msg}', 'error')

    except Exception as e:
        rollback()
        flash(f'更新失败：{str(e)}', 'error')

    return redirect(next_url or url_for('admin.admin_cards'))

@bp.post('/cards/<card_id>/unbind')
@login_required
@require_roles('ADMIN')
def admin_cards_unbind_submit(card_id: str):
    next_url = (request.form.get('next') or '').strip()
    freeze = (request.form.get('freeze') or '').strip() == '1'

    try:
        row = get_card_by_id(card_id)
        if not row:
            abort(404)

        affected = unbind_card(card_id)

        # 解绑成功后：按你的策略1，用户端会查不到卡
        # 可选：回收卡时把状态置为 FROZEN
        if affected > 0 and freeze:
            update_card_status(card_id, 'FROZEN')

        if affected > 0:
            commit()
            flash('解绑成功。', 'success')
        else:
            rollback()
            flash('未发生解绑（该卡可能未绑定）。', 'info')

    except Exception as e:
        rollback()
        flash(f'解绑失败：{str(e)}', 'error')

    return redirect(next_url or url_for('admin.admin_cards'))


@bp.get('/api/users-without-cards')
@login_required
@require_roles('ADMIN')
def admin_api_users_without_cards():
    role = (request.args.get('role') or '').strip().upper()
    limit_raw = (request.args.get('limit') or '').strip()
    try:
        limit = int(limit_raw) if limit_raw else 50
    except ValueError:
        limit = 50
    if limit < 1:
        limit = 1
    if limit > 200:
        limit = 200

    if role == 'STUDENT':
        rows = list_students_without_cards(limit=limit)
        return jsonify([
            {'role': 'STUDENT', 'user_id': r['student_id'], 'name': r['name'], 'unit_name': r['unit_name']}
            for r in rows
        ])

    if role == 'STAFF':
        rows = list_staff_without_cards(limit=limit)
        return jsonify([
            {'role': 'STAFF', 'user_id': r['staff_id'], 'name': r['name'], 'unit_name': r['unit_name']}
            for r in rows
        ])

    # 未指定 role 时，返回两个列表（方便前端一次拉完）
    srows = list_students_without_cards(limit=limit)
    trows = list_staff_without_cards(limit=limit)

    return jsonify({
        'students': [{'role': 'STUDENT', 'user_id': r['student_id'], 'name': r['name'], 'unit_name': r['unit_name']} for r in srows],
        'staff': [{'role': 'STAFF', 'user_id': r['staff_id'], 'name': r['name'], 'unit_name': r['unit_name']} for r in trows],
    })

# -----------------------------
# 学院/单位管理  /admin/units
# -----------------------------
@bp.get('/units')
@login_required
@require_roles('ADMIN')
def admin_units_page():
    units = list_units()
    return render_template('admin_units.html', units=units)


@bp.post('/units/create')
@login_required
@require_roles('ADMIN')
def admin_units_create():
    unit_name = (request.form.get('unit_name') or '').strip()
    if not unit_name:
        flash('单位名称不能为空', 'danger')
        return redirect(url_for('admin.admin_units_page'))

    try:
        create_unit(unit_name)
        commit()
        flash('新增单位成功', 'success')
    except Exception as e:
        rollback()
        flash(f'新增单位失败：{e}', 'danger')

    return redirect(url_for('admin.admin_units_page'))


@bp.post('/units/<int:unit_id>/update')
@login_required
@require_roles('ADMIN')
def admin_units_update(unit_id: int):
    unit_name = (request.form.get('unit_name') or '').strip()
    if not unit_name:
        flash('单位名称不能为空', 'danger')
        return redirect(url_for('admin.admin_units_page'))

    try:
        if not get_unit(unit_id):
            flash('单位不存在', 'danger')
            return redirect(url_for('admin.admin_units_page'))

        update_unit(unit_id, unit_name)
        commit()
        flash('更新单位成功', 'success')
    except Exception as e:
        rollback()
        flash(f'更新单位失败：{e}', 'danger')

    return redirect(url_for('admin.admin_units_page'))


@bp.post('/units/<int:unit_id>/delete')
@login_required
@require_roles('ADMIN')
def admin_units_delete(unit_id: int):
    try:
        ok, msg = can_delete_unit(unit_id)
        if not ok:
            flash(msg, 'danger')
            return redirect(url_for('admin.admin_units_page'))

        delete_unit(unit_id)
        commit()
        flash('删除单位成功', 'success')
    except Exception as e:
        rollback()
        flash(f'删除单位失败：{e}', 'danger')

    return redirect(url_for('admin.admin_units_page'))


# -----------------------------
# 门禁点管理  /admin/access-points
# 同页包含：建筑管理 + 门禁点管理
# -----------------------------
# @bp.get('/access-points')
# @login_required
# @require_roles('ADMIN')
# def admin_access_points_page():
#     buildings = list_buildings()
#     units = list_units()
#     points = list_access_points()

#     return render_template(
#         'admin_access_points.html',
#         buildings=buildings,
#         units=units,
#         points=points,
#     )


# ---- building CRUD ----
@bp.post('/access-points/buildings/create')
@login_required
@require_roles('ADMIN')
def admin_building_create():
    building_name = (request.form.get('building_name') or '').strip()
    if not building_name:
        flash('建筑名称不能为空', 'danger')
        return redirect(url_for('admin.admin_access_points_page'))

    try:
        create_building(building_name)
        commit()
        flash('新增建筑成功', 'success')
    except Exception as e:
        rollback()
        flash(f'新增建筑失败：{e}', 'danger')

    return redirect(url_for('admin.admin_access_points_page'))


@bp.post('/access-points/buildings/<int:building_id>/update')
@login_required
@require_roles('ADMIN')
def admin_building_update(building_id: int):
    building_name = (request.form.get('building_name') or '').strip()
    if not building_name:
        flash('建筑名称不能为空', 'danger')
        return redirect(url_for('admin.admin_access_points_page'))

    try:
        update_building(building_id, building_name)
        commit()
        flash('更新建筑成功', 'success')
    except Exception as e:
        rollback()
        flash(f'更新建筑失败：{e}', 'danger')

    return redirect(url_for('admin.admin_access_points_page'))


@bp.post('/access-points/buildings/<int:building_id>/delete')
@login_required
@require_roles('ADMIN')
def admin_building_delete(building_id: int):
    try:
        ok, msg = can_delete_building(building_id)
        if not ok:
            flash(msg, 'danger')
            return redirect(url_for('admin.admin_access_points_page'))

        delete_building(building_id)
        commit()
        flash('删除建筑成功', 'success')
    except Exception as e:
        rollback()
        flash(f'删除建筑失败：{e}', 'danger')

    return redirect(url_for('admin.admin_access_points_page'))


# ---- access_point CRUD ----
@bp.post('/access-points/create')
@login_required
@require_roles('ADMIN')
def admin_access_point_create():
    building_id = request.form.get('building_id')
    unit_id = request.form.get('unit_id')
    point_name = (request.form.get('point_name') or '').strip()

    if not building_id or not unit_id or not point_name:
        flash('建筑/单位/门禁点名称均不能为空', 'danger')
        return redirect(url_for('admin.admin_access_points_page'))

    try:
        create_access_point(int(building_id), point_name, int(unit_id))
        commit()
        flash('新增门禁点成功', 'success')
    except Exception as e:
        rollback()
        flash(f'新增门禁点失败：{e}', 'danger')

    return redirect(url_for('admin.admin_access_points_page'))


@bp.post('/access-points/<int:access_point_id>/update')
@login_required
@require_roles('ADMIN')
def admin_access_point_update(access_point_id: int):
    building_id = request.form.get('building_id')
    unit_id = request.form.get('unit_id')
    point_name = (request.form.get('point_name') or '').strip()

    if not building_id or not unit_id or not point_name:
        flash('建筑/单位/门禁点名称均不能为空', 'danger')
        return redirect(url_for('admin.admin_access_points_page'))

    try:
        update_access_point(access_point_id, int(building_id), point_name, int(unit_id))
        commit()
        flash('更新门禁点成功', 'success')
    except Exception as e:
        rollback()
        flash(f'更新门禁点失败：{e}', 'danger')

    return redirect(url_for('admin.admin_access_points_page'))


@bp.post('/access-points/<int:access_point_id>/delete')
@login_required
@require_roles('ADMIN')
def admin_access_point_delete(access_point_id: int):
    try:
        ok, msg = can_delete_access_point(access_point_id)
        if not ok:
            flash(msg, 'danger')
            return redirect(url_for('admin.admin_access_points_page'))

        delete_access_point(access_point_id)
        commit()
        flash('删除门禁点成功', 'success')
    except Exception as e:
        rollback()
        flash(f'删除门禁点失败：{e}', 'danger')

    return redirect(url_for('admin.admin_access_points_page'))


# -----------------------------
# 商户管理  /admin/merchants
# 同页包含：商户类型 + 商户
# -----------------------------
@bp.get('/merchants')
@login_required
@require_roles('ADMIN')
def admin_merchants_page():
    types = list_merchant_types()
    merchants = list_merchants()
    return render_template('admin_merchants.html', types=types, merchants=merchants)


# ---- merchant_type CRUD ----
@bp.post('/merchants/types/create')
@login_required
@require_roles('ADMIN')
def admin_merchant_type_create():
    type_code = (request.form.get('type_code') or '').strip()
    type_name = (request.form.get('type_name') or '').strip()

    if not type_code or not type_name:
        flash('商户类型编码与名称不能为空', 'danger')
        return redirect(url_for('admin.admin_merchants_page'))

    try:
        create_merchant_type(type_code, type_name)
        commit()
        flash('新增商户类型成功', 'success')
    except Exception as e:
        rollback()
        flash(f'新增商户类型失败：{e}', 'danger')

    return redirect(url_for('admin.admin_merchants_page'))


@bp.post('/merchants/types/<type_code>/update')
@login_required
@require_roles('ADMIN')
def admin_merchant_type_update(type_code: str):
    type_name = (request.form.get('type_name') or '').strip()
    if not type_name:
        flash('商户类型名称不能为空', 'danger')
        return redirect(url_for('admin.admin_merchants_page'))

    try:
        update_merchant_type(type_code, type_name)
        commit()
        flash('更新商户类型成功', 'success')
    except Exception as e:
        rollback()
        flash(f'更新商户类型失败：{e}', 'danger')

    return redirect(url_for('admin.admin_merchants_page'))


@bp.post('/merchants/types/<type_code>/delete')
@login_required
@require_roles('ADMIN')
def admin_merchant_type_delete(type_code: str):
    try:
        ok, msg = can_delete_merchant_type(type_code)
        if not ok:
            flash(msg, 'danger')
            return redirect(url_for('admin.admin_merchants_page'))

        delete_merchant_type(type_code)
        commit()
        flash('删除商户类型成功', 'success')
    except Exception as e:
        rollback()
        flash(f'删除商户类型失败：{e}', 'danger')

    return redirect(url_for('admin.admin_merchants_page'))


# ---- merchant CRUD ----
@bp.post('/merchants/create')
@login_required
@require_roles('ADMIN')
def admin_merchant_create():
    merchant_name = (request.form.get('merchant_name') or '').strip()
    merchant_type = (request.form.get('merchant_type') or '').strip()
    default_fee = (request.form.get('default_fee') or '').strip()

    if not merchant_name or not merchant_type or default_fee == '':
        flash('商户名称/类型/默认扣费不能为空', 'danger')
        return redirect(url_for('admin.admin_merchants_page'))

    try:
        create_merchant(merchant_name, merchant_type, default_fee)
        commit()
        flash('新增商户成功', 'success')
    except Exception as e:
        rollback()
        flash(f'新增商户失败：{e}', 'danger')

    return redirect(url_for('admin.admin_merchants_page'))


@bp.post('/merchants/<int:merchant_id>/update')
@login_required
@require_roles('ADMIN')
def admin_merchant_update(merchant_id: int):
    merchant_name = (request.form.get('merchant_name') or '').strip()
    merchant_type = (request.form.get('merchant_type') or '').strip()
    default_fee = (request.form.get('default_fee') or '').strip()

    if not merchant_name or not merchant_type or default_fee == '':
        flash('商户名称/类型/默认扣费不能为空', 'danger')
        return redirect(url_for('admin.admin_merchants_page'))

    try:
        update_merchant(merchant_id, merchant_name, merchant_type, default_fee)
        commit()
        flash('更新商户成功', 'success')
    except Exception as e:
        rollback()
        flash(f'更新商户失败：{e}', 'danger')

    return redirect(url_for('admin.admin_merchants_page'))


@bp.post('/merchants/<int:merchant_id>/delete')
@login_required
@require_roles('ADMIN')
def admin_merchant_delete(merchant_id: int):
    try:
        ok, msg = can_delete_merchant(merchant_id)
        if not ok:
            flash(msg, 'danger')
            return redirect(url_for('admin.admin_merchants_page'))

        delete_merchant(merchant_id)
        commit()
        flash('删除商户成功', 'success')
    except Exception as e:
        rollback()
        flash(f'删除商户失败：{e}', 'danger')

    return redirect(url_for('admin.admin_merchants_page'))

def _load_preset_sql_map() -> dict:
    base_dir = Path(current_app.root_path).parent  # app/ 的上一级：项目根目录
    qdir = base_dir / 'sql_queries'
    sql_map = {}
    for i in range(1, 8):
        p = qdir / f'{i}.sql'
        if p.exists():
            sql_map[str(i)] = p.read_text(encoding='utf-8')
        else:
            sql_map[str(i)] = f'-- 缺少文件：{p}'
    return sql_map


def _preset_specs() -> list:
    return [
        {'id': '1', 'title': '王X明消费总额 + 最近到达门禁点', 'desc': '查找姓“王”，名字第二个字为“明”的学生，在 2025-12-21（含）之前消费总额，并给出其最近一次到达的门禁点信息。'},
        {'id': '2', 'title': '平均单笔消费低于总体均值的人', 'desc': '查找平均单笔消费金额低于全体人员总体平均单笔消费金额的人员信息，并按其平均单笔消费金额降序排序。'},
        {'id': '3', 'title': '2025-12-15 后消费总额前十人员（按次数排序）', 'desc': '找出 2025-12-15（含）之后消费金额前十的人员，展示姓名和电话，并按消费次数降序；次数相同按姓名字母序升序。'},
        {'id': '4', 'title': '2024-12-21 前最繁忙门禁点（单位编号 + 出入次数）', 'desc': '查询 2024-12-21（含）之前最“繁忙”的门禁点所在管理单位编号以及出入次数；并列则按单位编号升序。'},
        {'id': '5', 'title': '智能学院：2025-12-14~19 每天平均消费最大商户 + 相关交易', 'desc': '找出 2025-12-14~19（含）期间，“智能学院”学生每天平均消费金额最大的商户名称以及其所有相关交易。'},
        {'id': '6', 'title': '单日消费次数 ≥ 智能学院均值两倍的用户', 'desc': '查询单日之内消费次数超过（含）“智能学院”平均值两倍的用户姓名、学号/工号与所属单位。'},
        {'id': '7', 'title': '夜间门禁：计算机学院学生在理科二号楼（22:00—06:00）', 'desc': '查询 22:00—06:00 期间，“计算机学院”学生在理科二号楼有门禁出入记录者，统计夜间出入次数并按次数降序；同次数按姓名拼音升序。'},
    ]


def _normalize_sql(sql: str) -> str:
    return (sql or '').replace('\ufeff', '').strip()


def _is_select_only(sql: str) -> Tuple[bool, str]:
    s = _normalize_sql(sql)
    if not s:
        return False, 'SQL 不能为空'

    # 去掉前导 -- 注释行（简单处理）
    lines = []
    for line in s.splitlines():
        if line.strip().startswith('--'):
            continue
        lines.append(line)
    s2 = _normalize_sql('\n'.join(lines))
    if not s2:
        return False, 'SQL 不能为空'

    # 禁止多语句：允许末尾一个分号，但不允许中间分号
    if ';' in s2[:-1]:
        return False, '不允许多条 SQL（检测到中间分号）'

    head = s2.lstrip().lower()
    if not (head.startswith('select') or head.startswith('with')):
        return False, '只允许 SELECT（或 WITH ... SELECT）语句'

    bad = re.compile(r'\b(insert|update|delete|replace|truncate|drop|alter|create|grant|revoke|call|set)\b', re.I)
    if bad.search(s2):
        return False, '检测到非只读关键字，仅允许 SELECT 查询'

    return True, ''


def _run_select_via_db(sql: str, max_rows: int = 200) -> Dict[str, Any]:
    """
    使用 db.py 的连接执行 SELECT，返回：
      columns: List[str]
      rows: List[Dict[str, Any]]  (最多 max_rows)
      truncated: bool
    """
    conn = get_conn()
    with conn.cursor() as cur:
        cur.execute(sql)
        rows = cur.fetchmany(size=max_rows + 1)

    truncated = len(rows) > max_rows
    if truncated:
        rows = rows[:max_rows]

    if not rows:
        return {'columns': [], 'rows': [], 'truncated': False}

    columns = list(rows[0].keys())
    return {'columns': columns, 'rows': rows, 'truncated': truncated}


@bp.get('/query')
@login_required
@require_roles('ADMIN')
def admin_query_page():
    presets = _preset_specs()
    sql_map = _load_preset_sql_map()
    return render_template(
        'admin_query.html',
        presets=presets,
        preset_sql_map=sql_map,
        sql_text='',
        result=None,
        selected_preset_id='',
    )


@bp.post('/query')
@login_required
@require_roles('ADMIN')
def admin_query_run():
    presets = _preset_specs()
    sql_map = _load_preset_sql_map()

    preset_id = (request.form.get('preset_id') or '').strip()
    sql_text = request.form.get('sql_text') or ''

    selected_preset_id = ''
    if preset_id:
        selected_preset_id = preset_id
        sql_text = sql_map.get(preset_id, '')

    sql_text = _normalize_sql(sql_text)
    ok, msg = _is_select_only(sql_text)
    if not ok:
        flash(msg, 'danger')
        return render_template(
            'admin_query.html',
            presets=presets,
            preset_sql_map=sql_map,
            sql_text=sql_text,
            result=None,
            selected_preset_id=selected_preset_id,
        )

    try:
        # 只读 SELECT：不需要 commit
        result = _run_select_via_db(sql_text, max_rows=200)
        if result['truncated']:
            flash('结果行数过多，仅展示前 200 行。建议在 SQL 中增加 WHERE / LIMIT。', 'info')
        else:
            flash('查询执行成功', 'success')
    except Exception as e:
        # 出错时 rollback，避免游标/事务状态异常影响后续请求
        rollback()
        flash(f'查询执行失败：{e}', 'danger')
        result = None

    return render_template(
        'admin_query.html',
        presets=presets,
        preset_sql_map=sql_map,
        sql_text=sql_text,
        result=result,
        selected_preset_id=selected_preset_id,
    )

def _mapreduce_dir() -> Path:
    # current_app.root_path -> <root>/app
    return Path(current_app.root_path).parent / 'MapReduce'


def _read_text_file(p: Path) -> str:
    if not p.exists():
        return f'[missing] {p}'
    return p.read_text(encoding='utf-8', errors='replace')


def _parse_tsv_lines(text: str) -> dict:
    """
    解析 MapReduce 输出：
    - out_1：每行 operation\tcount（无表头） -> 固定表头 operation_type/count
    - out_2b：第一行是表头 -> 动态表头，自动兼容新增列（如 update-card）
    """
    raw_lines = [ln.rstrip('\n') for ln in (text or '').splitlines() if ln.strip()]
    if not raw_lines:
        return {'kind': 'empty', 'headers': [], 'rows': []}

    first = raw_lines[0].split('\t')

    # out_2b: 第一行明确是表头，且第一列通常为 user
    if len(first) >= 3 and first[0].lower() in ['user', 'user_id', 'userid']:
        headers = first
        rows = []
        for ln in raw_lines[1:]:
            parts = ln.split('\t')
            if len(parts) < len(headers):
                parts = parts + [''] * (len(headers) - len(parts))
            elif len(parts) > len(headers):
                # 万一数据行比表头多，给多出来的列补 header
                extra = len(parts) - len(headers)
                headers = headers + [f'extra_{i}' for i in range(1, extra + 1)]
            rows.append(parts)
        return {'kind': 'tsv_with_header', 'headers': headers, 'rows': rows}

    # out_1: 无表头的 key/value
    # 允许混入空行或不规范行，做容错
    headers = ['operation_type', 'count']
    rows = []
    for ln in raw_lines:
        parts = ln.split('\t')
        if len(parts) >= 2:
            rows.append([parts[0], parts[1]])
        elif len(parts) == 1:
            rows.append([parts[0], ''])
        else:
            rows.append(['', ''])
    return {'kind': 'kv', 'headers': headers, 'rows': rows}



def _run_shell_script(script_name: str) -> tuple:
    """
    只允许运行 MapReduce 目录下固定脚本。返回 (ok, stdout, stderr, returncode)
    """
    mr = _mapreduce_dir()
    script_path = mr / script_name
    if not script_path.exists():
        return False, '', f'脚本不存在：{script_path}', 1

    # 用 bash 执行，避免可执行位问题
    try:
        proc = subprocess.run(
            ['bash', str(script_path)],
            cwd=str(mr),
            capture_output=True,
            text=True,
            timeout=120,
        )
        ok = (proc.returncode == 0)
        return ok, proc.stdout or '', proc.stderr or '', proc.returncode
    except subprocess.TimeoutExpired:
        return False, '', f'脚本运行超时（>{120}s）：{script_name}', 1
    except Exception as e:
        return False, '', f'运行脚本失败：{e}', 1


@bp.get('/mapreduce')
@login_required
@require_roles('ADMIN')
def admin_mapreduce_page():
    return render_template(
        'admin_mapreduce.html',
        job='',
        script_stdout='',
        script_stderr='',
        out_path='',
        out_raw='',
        out_parsed=None,
    )


@bp.post('/mapreduce')
@login_required
@require_roles('ADMIN')
def admin_mapreduce_run():
    job = (request.form.get('job') or '').strip()
    if job not in ['1', '2']:
        flash('无效的任务参数', 'danger')
        return redirect(url_for('admin.admin_mapreduce_page'))

    if job == '1':
        script = 'run1.sh'
        out_rel = Path('out_1') / 'part-00000'
        title = 'MapReduce 任务 1'
    else:
        script = 'run2.sh'
        out_rel = Path('out_2b') / 'part-00000'
        title = 'MapReduce 任务 2'

    ok, sout, serr, rc = _run_shell_script(script)
    if ok:
        flash(f'{title} 执行成功', 'success')
    else:
        # stderr 很长时，页面展示会难看，裁剪一下
        serr_show = (serr or '').strip()
        if len(serr_show) > 1200:
            serr_show = serr_show[:1200] + '\n...[truncated]'
        flash(f'{title} 执行失败（returncode={rc}）', 'danger')
        return render_template(
            'admin_mapreduce.html',
            job=job,
            script_stdout=(sout or '').strip(),
            script_stderr=serr_show,
            out_path=str(_mapreduce_dir() / out_rel),
            out_raw='',
            out_parsed=None,
        )

    out_file = _mapreduce_dir() / out_rel
    out_raw = _read_text_file(out_file)
    out_parsed = _parse_tsv_lines(out_raw)

    return render_template(
        'admin_mapreduce.html',
        job=job,
        script_stdout=(sout or '').strip(),
        script_stderr=(serr or '').strip(),
        out_path=str(out_file),
        out_raw=out_raw,
        out_parsed=out_parsed,
    )

def mask_to_days(mask: int) -> set[str]:
    s = set()
    for i in range(7):
        if mask & (1 << i):
            s.add(str(i))
    return s

@bp.get('/access-points')
@login_required
@require_roles('ADMIN')
def admin_access_points():
    tab = request.args.get('tab', 'points')

    print('DEBUG access-points tab=', request.args.get('tab'))

    points = list_access_points()
    buildings = list_buildings()
    units = list_units()

    rules_by_point = {}
    if tab == 'rules':
        # 一次性取每个门禁点规则
        for p in points:
            ap_id = p.get('access_point_id')
            rules_by_point[ap_id] = list_access_rules_by_point(ap_id)
    
        for ap_id, rules in rules_by_point.items():
            for r in rules:
                try:
                    m = int(r.get('days_mask') or 0)
                except Exception:
                    m = 0
                r['days_selected'] = mask_to_days(m)

    return render_template(
        'admin_access_points.html',
        tab=tab,
        points=points,
        buildings=buildings,
        units=units,
        rules_by_point=rules_by_point,
    )

def _days_mask_from_form(form) -> int:
    # 前端用 name='days' 多选，值为 0..6（Mon..Sun）
    days = form.getlist('days')
    mask = 0
    for d in days:
        if str(d).isdigit():
            i = int(d)
            if 0 <= i <= 6:
                mask |= (1 << i)
    return mask


@bp.post('/access-rules')
@login_required
@require_roles('ADMIN')
def admin_access_rules_submit():
    op = (request.form.get('op') or '').strip()
    access_point_id = (request.form.get('access_point_id') or '').strip()

    if not access_point_id.isdigit():
        flash('门禁点参数异常。', 'error')
        return redirect('/admin/access-points?tab=rules')

    ap_id = int(access_point_id)

    try:
        if op == 'create_blacklist':
            card_id = (request.form.get('card_id') or '').strip()
            rule_name = (request.form.get('rule_name') or '').strip() or f'黑名单：{card_id}'
            enabled = 1 if (request.form.get('enabled') == '1') else 0

            if not card_id:
                flash('黑名单必须填写 card_id。', 'error')
                return redirect('/admin/access-points?tab=rules')

            create_blacklist_rule(ap_id, card_id, rule_name, enabled)
            commit()
            flash('已新增黑名单规则。', 'success')
            return redirect('/admin/access-points?tab=rules')

        if op == 'update_blacklist':
            rule_id = int(request.form.get('rule_id'))
            card_id = (request.form.get('card_id') or '').strip()
            rule_name = (request.form.get('rule_name') or '').strip() or f'黑名单：{card_id}'
            enabled = 1 if (request.form.get('enabled') == '1') else 0

            update_blacklist_rule(rule_id, rule_name, enabled, card_id)
            commit()
            flash('已更新黑名单规则。', 'success')
            return redirect('/admin/access-points?tab=rules')

        if op == 'create_time_window':
            rule_name = (request.form.get('rule_name') or '').strip() or '允许通行时段'
            enabled = 1 if (request.form.get('enabled') == '1') else 0
            person_type = (request.form.get('person_type') or 'ALL').strip()
            gender = (request.form.get('gender') or 'ALL').strip()
            direction = (request.form.get('direction') or 'BOTH').strip()

            unit_id_raw = (request.form.get('unit_id') or '').strip()
            unit_id = int(unit_id_raw) if unit_id_raw.isdigit() else None

            start_time = (request.form.get('start_time') or '').strip()
            end_time = (request.form.get('end_time') or '').strip()
            days_mask = _days_mask_from_form(request.form)

            if not start_time or not end_time:
                flash('TIME_WINDOW 必须填写开始/结束时间。', 'error')
                return redirect('/admin/access-points?tab=rules')
            if days_mask == 0:
                flash('请至少选择一个星期。', 'error')
                return redirect('/admin/access-points?tab=rules')

            create_time_window_rule(
                ap_id, rule_name, enabled, person_type, unit_id, gender, direction,
                start_time, end_time, days_mask
            )
            commit()
            flash('已新增群体通行规则。', 'success')
            return redirect('/admin/access-points?tab=rules')

        if op == 'update_time_window':
            rule_id = int(request.form.get('rule_id'))
            rule_name = (request.form.get('rule_name') or '').strip() or '允许通行时段'
            enabled = 1 if (request.form.get('enabled') == '1') else 0
            person_type = (request.form.get('person_type') or 'ALL').strip()
            gender = (request.form.get('gender') or 'ALL').strip()
            direction = (request.form.get('direction') or 'BOTH').strip()

            unit_id_raw = (request.form.get('unit_id') or '').strip()
            unit_id = int(unit_id_raw) if unit_id_raw.isdigit() else None

            start_time = (request.form.get('start_time') or '').strip()
            end_time = (request.form.get('end_time') or '').strip()
            days_mask = _days_mask_from_form(request.form)

            if not start_time or not end_time:
                flash('TIME_WINDOW 必须填写开始/结束时间。', 'error')
                return redirect('/admin/access-points?tab=rules')
            if days_mask == 0:
                flash('请至少选择一个星期。', 'error')
                return redirect('/admin/access-points?tab=rules')

            update_time_window_rule(
                rule_id, rule_name, enabled, person_type, unit_id, gender, direction,
                start_time, end_time, days_mask
            )
            commit()
            flash('已更新群体通行规则。', 'success')
            return redirect('/admin/access-points?tab=rules')

        if op == 'update_default_deny':
            rule_id = int(request.form.get('rule_id'))
            rule_name = (request.form.get('rule_name') or '').strip() or '默认拒绝锚点'
            enabled = 1 if (request.form.get('enabled') == '1') else 0
            update_default_deny_meta(rule_id, rule_name, enabled)
            commit()
            flash('已更新默认拒绝规则。', 'success')
            return redirect('/admin/access-points?tab=rules')

        if op == 'delete_rule':
            rule_id = int(request.form.get('rule_id'))
            if not can_delete_access_rule(rule_id):
                flash('该规则已被通行记录引用，无法删除（建议禁用）。', 'error')
                return redirect('/admin/access-points?tab=rules')

            delete_access_rule(rule_id)
            commit()
            flash('已删除规则。', 'success')
            return redirect('/admin/access-points?tab=rules')

        flash('未知操作。', 'error')
        return redirect('/admin/access-points?tab=rules')

    except Exception as e:
        rollback()
        flash(f'规则操作失败：{e}', 'error')
        return redirect('/admin/access-points?tab=rules')


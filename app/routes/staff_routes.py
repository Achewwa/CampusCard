# routes/staff_routes.py
from datetime import datetime
import csv
import io
import math

from flask import Blueprint, session, render_template, request, abort, Response
from flask import request, abort, render_template, redirect, url_for, flash
from db import commit, rollback

from utils.decorators import login_required, require_roles
from services.audit_log_service import log_operation
from services.dept_stats_service import (
    get_staff_unit_id,
    count_students_in_unit,
    query_access_stats_for_unit_students,
    query_txn_stats_for_unit_students,
    count_access_detail_for_unit_students,
    query_access_detail_for_unit_students_page,
    count_txn_detail_for_unit_students,
    query_txn_detail_for_unit_students_page,
)

bp = Blueprint('dept', __name__, url_prefix='/dept')

_PER_PAGE = 30


def _parse_month(month_str: str) -> datetime:
    return datetime.strptime(month_str, '%Y-%m')


def _month_range(month_str: str) -> tuple[datetime, datetime]:
    start = _parse_month(month_str)
    if start.month == 12:
        end = datetime(start.year + 1, 1, 1)
    else:
        end = datetime(start.year, start.month + 1, 1)
    return start, end


@bp.get('/stats')
@login_required
@require_roles('STAFF')
def dept_stats_page():
    staff_id = session.get('user_id')
    unit_id = get_staff_unit_id(staff_id)
    if not unit_id:
        abort(404)

    month = request.args.get('month') or datetime.now().strftime('%Y-%m')
    tab = request.args.get('tab') or 'access'      # access | txn
    view = request.args.get('view') or 'detail'    # detail | stat
    page = int(request.args.get('page') or '1')
    if page < 1:
        page = 1
    
    do_query = request.args.get('do_query') == '1'

    q = request.args.get('q') == '1'

    # 只要处于查询状态就执行查询：点击查询 或 翻页（q=1）
    run_query = do_query or q

    student_cnt = count_students_in_unit(unit_id)

    err = None
    access_detail_rows = []
    access_stat_rows = []
    txn_detail_rows = []
    txn_stat_rows = []
    total = 0
    total_pages = 0

    if run_query:
        try:
            start_dt, end_dt = _month_range(month)

            if tab == 'access':
                if view == 'detail':
                    total = count_access_detail_for_unit_students(unit_id, start_dt, end_dt)
                    total_pages = math.ceil(total / _PER_PAGE) if total > 0 else 0
                    offset = (page - 1) * _PER_PAGE
                    access_detail_rows = query_access_detail_for_unit_students_page(
                        unit_id, start_dt, end_dt, offset, _PER_PAGE
                    )
                else:
                    access_stat_rows = query_access_stats_for_unit_students(unit_id, start_dt, end_dt)

            elif tab == 'txn':
                if view == 'detail':
                    total = count_txn_detail_for_unit_students(unit_id, start_dt, end_dt)
                    total_pages = math.ceil(total / _PER_PAGE) if total > 0 else 0
                    offset = (page - 1) * _PER_PAGE
                    txn_detail_rows = query_txn_detail_for_unit_students_page(
                        unit_id, start_dt, end_dt, offset, _PER_PAGE
                    )
                else:
                    txn_stat_rows = query_txn_stats_for_unit_students(unit_id, start_dt, end_dt)

            else:
                tab = 'access'
                view = 'detail'
            if do_query and page == 1:
                log_operation(staff_id, 'dept-stats-query')
        except Exception as e:
            err = f'{type(e).__name__}: {e}'

    return render_template(
        'dept_stats.html',
        month=month,
        tab=tab,
        view=view,
        do_query=do_query,
        q=q,
        student_cnt=student_cnt,
        err=err,
        access_detail_rows=access_detail_rows,
        access_stat_rows=access_stat_rows,
        txn_detail_rows=txn_detail_rows,
        txn_stat_rows=txn_stat_rows,
        page=page,
        total=total,
        total_pages=total_pages,
        per_page=_PER_PAGE,
    )


@bp.get('/export')
@login_required
@require_roles('STAFF')
def dept_export():
    staff_id = session.get('user_id')
    unit_id = get_staff_unit_id(staff_id)
    if not unit_id:
        abort(404)

    month = request.args.get('month')
    tab = request.args.get('tab') or 'access'
    if not month:
        abort(400)

    start_dt, end_dt = _month_range(month)

    output = io.StringIO()
    writer = csv.writer(output)

    if tab == 'access':
        # 全量明细（不分页）
        # 用非常大的 limit 获取全量（你的数据规模课程作业足够；之后需要可改为流式/分批）
        total = count_access_detail_for_unit_students(unit_id, start_dt, end_dt)
        detail_rows = query_access_detail_for_unit_students_page(unit_id, start_dt, end_dt, 0, total if total > 0 else 0)
        stat_rows = query_access_stats_for_unit_students(unit_id, start_dt, end_dt)

        writer.writerow(['DETAIL', 'month', 'event_time', 'student_id', 'student_name', 'building_name', 'point_name', 'direction'])
        for r in detail_rows:
            writer.writerow([
                'DETAIL',
                month,
                r.get('event_time'),
                r.get('student_id'),
                r.get('student_name'),
                r.get('building_name'),
                r.get('point_name'),
                r.get('direction'),
            ])

        writer.writerow([])
        writer.writerow(['STAT', 'month', 'building_name', 'point_name', 'direction', 'count'])
        for r in stat_rows:
            writer.writerow(['STAT', month, r.get('building_name'), r.get('point_name'), r.get('direction'), r.get('cnt')])

        filename = f'dept_access_{month}.csv'

    elif tab == 'txn':
        total = count_txn_detail_for_unit_students(unit_id, start_dt, end_dt)
        detail_rows = query_txn_detail_for_unit_students_page(unit_id, start_dt, end_dt, 0, total if total > 0 else 0)
        stat_rows = query_txn_stats_for_unit_students(unit_id, start_dt, end_dt)

        writer.writerow(['DETAIL', 'month', 'txn_time', 'student_id', 'student_name', 'txn_type', 'merchant_name', 'amount'])
        for r in detail_rows:
            writer.writerow([
                'DETAIL',
                month,
                r.get('txn_time'),
                r.get('student_id'),
                r.get('student_name'),
                r.get('txn_type'),
                r.get('merchant_name'),
                r.get('amount'),
            ])

        writer.writerow([])
        writer.writerow(['STAT', 'month', 'txn_type', 'merchant_name', 'count', 'total_amount'])
        for r in stat_rows:
            writer.writerow(['STAT', month, r.get('txn_type'), r.get('merchant_name'), r.get('cnt'), r.get('total_amount')])

        filename = f'dept_txn_{month}.csv'
    else:
        abort(400)

    data = output.getvalue()
    output.close()

    # 关键：utf-8-sig（带 BOM）兼容 Excel，解决你截图里的乱码
    payload = data.encode('utf-8-sig')

    log_operation(staff_id, 'dept-stats-export')

    return Response(
        payload,
        mimetype='text/csv; charset=utf-8',
        headers={'Content-Disposition': f'attachment; filename={filename}'},
    )

from services.dept_card_service import (
    get_staff_unit_id,
    find_student_in_unit,
    list_cards_for_student_in_unit,
    find_card_bound_student_in_unit,
    update_card_status_for_student_in_unit,
)

_ALLOWED_STATUSES = ['ACTIVE', 'LOST', 'FROZEN']


@bp.get('/card-status')
@login_required
@require_roles('STAFF')
def card_status_page():
    staff_id = session.get('user_id')
    unit_id = get_staff_unit_id(staff_id)
    if unit_id is None:
        abort(404)

    student_id = (request.args.get('student_id') or '').strip()
    card_id = (request.args.get('card_id') or '').strip()

    student = None
    cards = []
    card_detail = None
    msg = None

    # 你要求：通过 student_id 找卡（多张卡），或通过 card_id 找卡（显示绑定学生）
    if student_id:
        student = find_student_in_unit(unit_id, student_id)
        if not student:
            msg = '未找到该学生，或该学生不属于你的学院。'
        else:
            cards = list_cards_for_student_in_unit(unit_id, student_id)

    elif card_id:
        card_detail = find_card_bound_student_in_unit(unit_id, card_id)
        if not card_detail:
            msg = '未找到该卡，或该卡未绑定本学院学生。'

    return render_template(
        'dept_card_status.html',
        student_id=student_id,
        card_id=card_id,
        student=student,
        cards=cards,
        card_detail=card_detail,
        msg=msg,
        statuses=_ALLOWED_STATUSES,
    )


@bp.post('/card-status/update')
@login_required
@require_roles('STAFF')
def card_status_update():
    staff_id = session.get('user_id')
    unit_id = get_staff_unit_id(staff_id)
    if unit_id is None:
        abort(404)

    card_id = (request.form.get('card_id') or '').strip()
    new_status = (request.form.get('new_status') or '').strip()

    # 用于更新后回显：优先回到 student_id 搜索结果，否则回到 card_id 搜索结果
    back_student_id = (request.form.get('back_student_id') or '').strip()
    back_card_id = (request.form.get('back_card_id') or '').strip()

    if not card_id:
        abort(400)
    if new_status not in _ALLOWED_STATUSES:
        abort(400)

    try:
        affected = update_card_status_for_student_in_unit(unit_id, card_id, new_status)
        if affected > 0:
            commit()
            log_operation(staff_id, 'update-card')
            flash('卡状态已更新。', 'success')
        else:
            rollback()
            flash('更新失败：该卡未绑定本学院学生，或卡不存在。', 'error')
    except Exception:
        rollback()
        flash('更新失败，请稍后重试。', 'error')

    if back_student_id:
        return redirect(url_for('dept.card_status_page', student_id=back_student_id))
    if back_card_id:
        return redirect(url_for('dept.card_status_page', card_id=back_card_id))
    return redirect(url_for('dept.card_status_page'))
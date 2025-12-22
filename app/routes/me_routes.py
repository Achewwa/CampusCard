import re
from flask import redirect, url_for, flash
from flask import Blueprint, session, render_template, abort, jsonify, request
from db import fetch_one, commit, rollback
from utils.decorators import login_required, require_roles
from services.identity_service import get_card_id_for_user
from services.card_service import get_card_funds
from services.audit_log_service import log_operation
from services.txn_service import get_txns_for_card_page, count_txns_for_card
from services.access_service import (
    count_access_logs_for_card,
    get_access_logs_for_card_page,
    list_buildings,
    list_access_points as list_access_points_for_query,
)
from utils.security import hash_password, verify_password
from services.profile_service import (
    get_my_profile,
    update_my_contact,
    get_password_hash,
    update_password_hash,
)
from services.me_sim_service import (
    find_active_card_id,
    get_card_brief,
    get_today_pay_sum,
    list_merchants_with_fee,
    insert_pay_by_merchant_default_fee,
    insert_recharge,
    list_access_points as list_access_points_for_sim,
    get_person_profile,
    evaluate_access_and_insert_event,
)

bp = Blueprint('me', __name__, url_prefix='/me')

@bp.get('/balance')
@login_required
@require_roles('STUDENT', 'STAFF')
def balance_page():
    role = session.get('role')
    user_id = session.get('user_id')

    card_id = get_card_id_for_user(role, user_id)
    if not card_id:
        abort(404)

    data = get_card_funds(card_id)
    if not data:
        abort(404)

    log_operation(user_id, 'query-funds')

    return render_template('balance.html', data=data)

@bp.get('/api/balance')
@login_required
@require_roles('STUDENT', 'STAFF')
def balance_api():
    role = session.get('role')
    user_id = session.get('user_id')

    card_id = get_card_id_for_user(role, user_id)
    if not card_id:
        return jsonify({'error': 'no_card_bound'}), 404

    data = get_card_funds(card_id)
    if not data:
        return jsonify({'error': 'card_not_found'}), 404

    # log_operation(user_id, 'query-funds')

    return jsonify({
        'card_id': data['card_id'],
        'status': data['status'],
        'wallet_balance': str(data['wallet_balance']),
        'subsidy_balance': str(data['subsidy_balance']),
    })

@bp.get('/txns')
@login_required
@require_roles('STUDENT', 'STAFF')
def txns_page():
    role = session.get('role')
    user_id = session.get('user_id')

    card_id = get_card_id_for_user(role, user_id)
    if not card_id:
        abort(404)

    q_type = (request.args.get('type') or '').upper().strip()
    q_start = (request.args.get('start') or '').strip()
    q_end = (request.args.get('end') or '').strip()

    page_raw = (request.args.get('page') or '').strip()
    try:
        page = int(page_raw) if page_raw else 1
    except ValueError:
        page = 1
    if page < 1:
        page = 1

    per_page = 30
    offset = (page - 1) * per_page

    # 分页查询：先 count 再取当前页
    txn_type = q_type if q_type in ('PAY', 'RECHARGE') else None

    total = count_txns_for_card(
        card_id=card_id,
        txn_type=txn_type,
        start_dt=q_start or None,
        end_dt=q_end or None,
    )
    total_pages = (total + per_page - 1) // per_page if total > 0 else 0
    if total_pages > 0 and page > total_pages:
        page = total_pages
        offset = (page - 1) * per_page

    txns = get_txns_for_card_page(
        card_id=card_id,
        txn_type=txn_type,
        start_dt=q_start or None,
        end_dt=q_end or None,
        offset=offset,
        limit=per_page,
    )

    # 仅“首次进入页面（无任何 querystring）”记录 view-txn
    if not request.args:
        log_operation(user_id, 'view-txn')

    return render_template(
        'txns.html',
        card_id=card_id,
        txns=txns,
        q_type=q_type,
        q_start=q_start,
        q_end=q_end,
        page=page,
        per_page=per_page,
        total=total,
        total_pages=total_pages,
    )

@bp.get('/access-log')
@login_required
@require_roles('STUDENT', 'STAFF')
def access_log_page():
    role = session.get('role')
    user_id = session.get('user_id')

    card_id = get_card_id_for_user(role, user_id)
    if not card_id:
        abort(404)

    q_start = (request.args.get('start') or '').strip()
    q_end = (request.args.get('end') or '').strip()

    q_building_raw = (request.args.get('building_id') or '').strip()
    q_point_raw = (request.args.get('access_point_id') or '').strip()

    page_raw = (request.args.get('page') or '').strip()
    try:
        page = int(page_raw) if page_raw else 1
    except ValueError:
        page = 1
    if page < 1:
        page = 1

    building_id = None
    access_point_id = None

    try:
        if q_building_raw:
            building_id = int(q_building_raw)
    except ValueError:
        building_id = None

    try:
        if q_point_raw:
            access_point_id = int(q_point_raw)
    except ValueError:
        access_point_id = None

    buildings = list_buildings()
    points = list_access_points_for_query(building_id=building_id)

    per_page = 30
    offset = (page - 1) * per_page

    # ✅ 默认就执行查询：进入页面直接展示全部记录
    total = count_access_logs_for_card(
        card_id=card_id,
        start_dt=q_start or None,
        end_dt=q_end or None,
        building_id=building_id,
        access_point_id=access_point_id,
    )
    total_pages = (total + per_page - 1) // per_page if total > 0 else 0

    if total_pages > 0 and page > total_pages:
        page = total_pages
        offset = (page - 1) * per_page

    logs = get_access_logs_for_card_page(
        card_id=card_id,
        start_dt=q_start or None,
        end_dt=q_end or None,
        building_id=building_id,
        access_point_id=access_point_id,
        offset=offset,
        limit=per_page,
    )

    # ✅ 进入页面就算一次查询：仅第一页写一次日志；翻页不重复写
    if page == 1:
        log_operation(user_id, 'view-access-log')

    return render_template(
        'access_log.html',
        card_id=card_id,
        logs=logs,
        buildings=buildings,
        points=points,
        q_start=q_start,
        q_end=q_end,
        q_building_id=building_id,
        q_access_point_id=access_point_id,
        page=page,
        per_page=per_page,
        total=total,
        total_pages=total_pages,
        q=True,
    )

@bp.get('/api/access-points')
@login_required
@require_roles('STUDENT', 'STAFF')
def api_access_points():
    building_id_raw = (request.args.get('building_id') or '').strip()
    building_id = None
    try:
        if building_id_raw:
            building_id = int(building_id_raw)
    except ValueError:
        building_id = None

    # 复用你 access_service 里的 list_access_points
    points = list_access_points_for_query(building_id=building_id)

    return jsonify([
        {
            'access_point_id': p['access_point_id'],
            'point_name': p['point_name'],
            'building_id': p['building_id'],
            'building_name': p['building_name'],
        }
        for p in points
    ])

@bp.get('/api/access-point')
@login_required
@require_roles('STUDENT', 'STAFF')
def api_access_point_info():
    ap_raw = (request.args.get('access_point_id') or '').strip()
    try:
        access_point_id = int(ap_raw)
    except ValueError:
        return jsonify({'error': 'invalid_access_point_id'}), 400

    row = fetch_one(
        'SELECT ap.access_point_id, ap.point_name, ap.building_id, b.building_name '
        'FROM access_point ap '
        'JOIN building b ON b.building_id = ap.building_id '
        'WHERE ap.access_point_id=%s',
        (access_point_id,)
    )
    if not row:
        return jsonify({'error': 'not_found'}), 404

    return jsonify({
        'access_point_id': row['access_point_id'],
        'point_name': row['point_name'],
        'building_id': row['building_id'],
        'building_name': row['building_name'],
    })


_EMAIL_RE = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')

def _validate_contact(phone: str, email: str) -> None:
    if phone and len(phone) > 30:
        raise ValueError('电话长度过长。')
    if email and (len(email) > 100 or not _EMAIL_RE.match(email)):
        raise ValueError('邮箱格式不正确。')


@bp.get('/profile')
@login_required
@require_roles('STUDENT', 'STAFF')
def profile_page():
    role = session.get('role')
    user_id = session.get('user_id')

    profile = get_my_profile(role, user_id)

    if not profile:
        abort(404)

    return render_template('profile.html', profile=profile)


@bp.post('/profile')
@login_required
@require_roles('STUDENT', 'STAFF')
def profile_update_contact():
    role = session.get('role')
    user_id = session.get('user_id')

    phone = (request.form.get('phone') or '').strip()
    email = (request.form.get('email') or '').strip()

    try:
        _validate_contact(phone, email)

        affected = update_my_contact(role, user_id, phone, email)
        if affected > 0:
            commit()
            log_operation(user_id, 'update-profile')
            flash('个人信息已更新。', 'success')
        else:
            rollback()
            flash('未发生更新（可能信息未变化）。', 'info')

    except ValueError as e:
        rollback()
        flash(str(e), 'error')
    except Exception:
        rollback()
        flash('更新失败，请稍后重试。', 'error')

    return redirect(url_for('me.profile_page'))


@bp.post('/profile/password')
@login_required
@require_roles('STUDENT', 'STAFF')
def profile_update_password():
    role = session.get('role')
    user_id = session.get('user_id')

    old_pwd = request.form.get('old_password') or ''
    new_pwd = request.form.get('new_password') or ''
    new_pwd2 = request.form.get('new_password2') or ''

    if not new_pwd or len(new_pwd) < 6:
        flash('新密码长度至少 6 位。', 'error')
        return redirect(url_for('me.profile_page'))
    if new_pwd != new_pwd2:
        flash('两次输入的新密码不一致。', 'error')
        return redirect(url_for('me.profile_page'))

    try:
        old_hash = get_password_hash(role, user_id)
        if not old_hash:
            abort(404)

        # 注意 verify_password 的签名：verify_password(password_hash, plain)
        if not verify_password(old_hash, old_pwd):
            flash('原密码不正确。', 'error')
            return redirect(url_for('me.profile_page'))

        new_hash = hash_password(new_pwd)
        affected = update_password_hash(role, user_id, new_hash)

        if affected > 0:
            commit()
            log_operation(user_id, 'update-profile')
            flash('密码已更新。', 'success')
        else:
            rollback()
            flash('密码更新失败。', 'error')

    except Exception:
        rollback()
        flash('密码更新失败，请稍后重试。', 'error')

    return redirect(url_for('me.profile_page'))

@bp.get('/pay')
@login_required
@require_roles('STUDENT', 'STAFF')
def me_sim_pay_page():
    role = session.get('role')
    user_id = session.get('user_id')

    card_id = find_active_card_id(role, user_id)
    card = get_card_brief(card_id) if card_id else None
    today_sum = get_today_pay_sum(card_id) if card_id else 0
    merchants = list_merchants_with_fee()

    return render_template(
        'me_pay.html',
        card_id=card_id,
        card=card,
        today_sum=today_sum,
        merchants=merchants,
    )
@bp.post('/pay')
@login_required
@require_roles('STUDENT', 'STAFF')
def me_sim_pay_submit():
    role = session.get('role')
    user_id = session.get('user_id')

    merchant_id = (request.form.get('merchant_id') or '').strip()

    card_id = find_active_card_id(role, user_id)
    if not card_id:
        flash('未找到可用的 ACTIVE 卡，请先绑定卡片或检查卡状态。', 'error')
        return redirect('/me/pay')

    if not merchant_id.isdigit():
        flash('商户选择异常。', 'error')
        return redirect('/me/pay')

    try:
        insert_pay_by_merchant_default_fee(card_id, int(merchant_id))
        commit()

        # 成功消费才写日志（与 MapReduce 口径一致）
        log_operation(user_id, 'pay')

        flash('消费成功。', 'success')
        return redirect('/me/pay')
    except Exception as e:
        rollback()
        # 触发器余额不足会抛 45000，message_text 通常含 'Insufficient balance'
        msg = str(e)
        if 'Insufficient balance' in msg:
            flash('余额不足，已拒绝消费。', 'error')
        elif 'Card is not active' in msg:
            flash('卡片非 ACTIVE，已拒绝消费。', 'error')
        else:
            flash(f'消费失败：{e}', 'error')
        return redirect('/me/pay')


@bp.get('/recharge')
@login_required
@require_roles('STUDENT', 'STAFF')
def me_sim_recharge_page():
    role = session.get('role')
    user_id = session.get('user_id')

    card_id = find_active_card_id(role, user_id)
    card = get_card_brief(card_id) if card_id else None

    return render_template(
        'me_recharge.html',
        card_id=card_id,
        card=card,
    )


@bp.post('/recharge')
@login_required
@require_roles('STUDENT', 'STAFF')
def me_sim_recharge_submit():
    role = session.get('role')
    user_id = session.get('user_id')

    amount_str = (request.form.get('amount') or '').strip()

    card_id = find_active_card_id(role, user_id)
    if not card_id:
        flash('未找到可用的 ACTIVE 卡，请先绑定卡片或检查卡状态。', 'error')
        return redirect('/me/recharge')

    try:
        amount = float(amount_str)
        if amount <= 0:
            flash('充值金额必须为正数。', 'error')
            return redirect('/me/recharge')
    except Exception:
        flash('充值金额格式不正确。', 'error')
        return redirect('/me/recharge')

    try:
        insert_recharge(card_id, amount)
        commit()

        log_operation(user_id, 'recharge')

        flash('充值成功。', 'success')
        return redirect('/me/recharge')
    except Exception as e:
        rollback()
        msg = str(e)
        if 'Card is not active' in msg:
            flash('卡片非 ACTIVE，已拒绝充值。', 'error')
        else:
            flash(f'充值失败：{e}', 'error')
        return redirect('/me/recharge')


@bp.get('/access')
@login_required
@require_roles('STUDENT', 'STAFF')
def me_sim_access_page():
    role = session.get('role')
    user_id = session.get('user_id')

    card_id = find_active_card_id(role, user_id)
    points = list_access_points_for_sim()

    return render_template(
        'me_access.html',
        card_id=card_id,
        points=points,
    )


@bp.post('/access')
@login_required
@require_roles('STUDENT', 'STAFF')
def me_sim_access_submit():
    role = session.get('role')
    user_id = session.get('user_id')

    access_point_id = (request.form.get('access_point_id') or '').strip()
    direction = (request.form.get('direction') or 'IN').strip().upper()

    card_id = find_active_card_id(role, user_id)
    if not card_id:
        flash('未找到可用的 ACTIVE 卡，请先绑定卡片或检查卡状态。', 'error')
        return redirect('/me/access')

    if (not access_point_id.isdigit()) or direction not in ['IN', 'OUT']:
        flash('门禁点或方向参数异常。', 'error')
        return redirect('/me/access')

    profile = get_person_profile(role, user_id)
    if not profile:
        flash('用户信息不存在，无法判定通行规则。', 'error')
        return redirect('/me/access')

    try:
        res = evaluate_access_and_insert_event(
            card_id=card_id,
            access_point_id=int(access_point_id),
            direction=direction,
            role=role,
            unit_id=int(profile.get('unit_id')),
            gender=str(profile.get('gender')),
            dt=None
        )
        commit()

        # 只记录成功通行到日志（保持与 MapReduce 统计口径一致）
        if res.get('decision') == 'ALLOW':
            log_operation(user_id, 'access-in' if direction == 'IN' else 'access-out')

        # 用 flash 做“弹窗信息”
        if res.get('decision') == 'ALLOW':
            flash('允许通行。', 'success')
        else:
            code = res.get('deny_reason_code')
            if code == 'CARD_STATUS_INVALID':
                flash('拒绝通行：卡片状态异常（非 ACTIVE）。', 'error')
            elif code == 'BLACKLISTED':
                flash('拒绝通行：该卡在此门禁点黑名单中。', 'error')
            elif code == 'NO_APPLICABLE_RULE':
                flash('拒绝通行：门禁点未配置适用的允许规则。', 'error')
            elif code == 'OUT_OF_SCHEDULE':
                flash('拒绝通行：当前时间不在允许通行时段内。', 'error')
            else:
                flash('拒绝通行：未知原因。', 'error')

        return redirect('/me/access')

    except Exception as e:
        rollback()
        flash(f'通行判定/写入失败：{e}', 'error')
        return redirect('/me/access')
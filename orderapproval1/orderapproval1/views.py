import json
import os
from datetime import datetime
from django.http import JsonResponse, HttpResponseBadRequest, HttpResponseForbidden
from django.views.decorators.csrf import csrf_exempt, ensure_csrf_cookie
from django.views.decorators.http import require_http_methods
from django.conf import settings

from .models import Order

STATUS_MAP = {
    0: '待提交',
    3: '待财务审核',
    4: '待总经理审批',
    5: '待研发处理',
    6: '待售后跟进',
    7: '已完成',
    8: '已驳回'
}

MODULES = [
    {"id":"sales","name":"销售申请模块","role":"sales","content":"工单录入"},
    {"id":"production","name":"生产进度模块","role":"production","content":"工单查看"},
    {"id":"warehouse","name":"仓库发货模块","role":"warehouse","content":"申请单/快递单查看"},
    {"id":"finance","name":"财务审核模块","role":"finance","content":"合同文件查看、合同款到账状态、快递费核对"},
    {"id":"manager","name":"总经理审批模块","role":"manager","content":"合同文件查看、合同款到账状态"},
    {"id":"rnd","name":"研发账号模块","role":"rnd","content":"研发相关"},
    {"id":"aftersales","name":"售后跟进模块","role":"aftersales","content":"联系客户、更新售后状态"}
]


def _ensure_sample():
    # populate DB with two sample orders if none exist
    if Order.objects.count() == 0:
        # create sample orders using current flow (submitted to finance)
        current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        Order.objects.create(id='O-1001', customer='客户A', items=[{'name':'产品X','qty':10}], status=3, amount=1200, history=[{'by':'系统','action':'创建','status':3,'time':current_time}])
        Order.objects.create(id='O-1002', customer='客户B', items=[{'name':'产品Y','qty':5}], status=3, amount=600, history=[{'by':'系统','action':'创建','status':3,'time':current_time}])


from django.contrib.auth import authenticate, login as dj_login, logout as dj_logout
from django.contrib.auth.models import User


@csrf_exempt
@require_http_methods(["POST"])
def login_view(request):
    # parse JSON body, or fall back to form-encoded POST data
    payload = {}
    if request.content_type and 'application/json' in request.content_type:
        try:
            payload = json.loads(request.body.decode() or '{}')
        except Exception:
            return HttpResponseBadRequest('invalid json')
    else:
        # support form submissions (x-www-form-urlencoded) from curl or browsers
        payload = {k: v for k, v in request.POST.items()}

    username = payload.get('username')
    password = payload.get('password')
    requested_role = payload.get('role')
    if not username or not password:
        return HttpResponseBadRequest('username and password required')
    user = authenticate(request, username=username, password=password)
    if user is None:
        return JsonResponse({'ok': False, 'error': 'invalid credentials'}, status=401)
    # if frontend requested a specific role to login as, enforce it
    actual_role = user.first_name or ''
    if requested_role and requested_role != actual_role:
        return JsonResponse({'ok': False, 'error': '该用户当前角色权限'}, status=403)
    dj_login(request, user)
    request.session['user'] = {'name': user.username, 'role': actual_role}
    return JsonResponse({'ok': True, 'user': request.session['user']})


@csrf_exempt
@require_http_methods(["POST"])
def logout_view(request):
    dj_logout(request)
    request.session.flush()
    return JsonResponse({'ok': True})


@require_http_methods(["GET"])
def modules_view(request):
    # Prefer role information stored in session (set at login/register) because it reflects
    # the frontend-selected/registered role. Fallback to authenticated user's first_name.
    user_sess = request.session.get('user')
    if user_sess:
        role = user_sess.get('role')
        name = user_sess.get('name')
    elif request.user.is_authenticated:
        role = request.user.first_name
        name = request.user.username
    else:
        return HttpResponseForbidden('login required')
    visible = [m for m in MODULES if m['role'] == role]
    return JsonResponse({'modules': visible, 'user': {'name': name, 'role': role}})


@csrf_exempt
def orders_list(request):
    # support GET for listing and POST for creating new orders (sales)
    if request.method == 'GET':
        if not request.user.is_authenticated and not request.session.get('user'):
            return HttpResponseForbidden('login required')
        _ensure_sample()
        # determine role
            # prefer session role if present
        user_sess = request.session.get('user')
        if user_sess:
            role = user_sess.get('role')
        elif request.user.is_authenticated:
            role = request.user.first_name
        else:
            return HttpResponseForbidden('login required')
            # return ALL orders; frontend will filter and auto-select role-specific statuses
        qs = Order.objects.all().order_by('created_at')
        # role-specific visibility:
        # sales: see drafts (status 0) and others
        # production & warehouse: see all except '已完成' (7)
        # other roles: cannot see drafts (status 0)
        if role == 'sales':
            pass
        elif role in ('production', 'warehouse'):
            qs = qs.exclude(status=7)
        else:
            qs = qs.exclude(status=0)
        filtered = [o.to_dict() for o in qs]
        # adjust status_map sent to frontend accordingly
        sm = {k: v for k, v in STATUS_MAP.items()}
        if role not in ('sales', 'production', 'warehouse') and 0 in sm:
            sm.pop(0, None)
        return JsonResponse({'orders': filtered, 'status_map': sm})

    elif request.method == 'POST':
        # create a new order (sales)
        payload = {}
        if request.content_type and 'application/json' in request.content_type:
            try:
                payload = json.loads(request.body.decode() or '{}')
            except Exception:
                return HttpResponseBadRequest('invalid json')
        else:
            payload = {k: v for k, v in request.POST.items()}
        username = None
        if request.user.is_authenticated:
            username = request.user.username
            role = request.user.first_name
        else:
            user = request.session.get('user')
            if not user:
                return HttpResponseForbidden('login required')
            username = user.get('name')
            role = user.get('role')
        if role != 'sales':
            return HttpResponseForbidden('only sales can create orders')
        customer = payload.get('customer') or payload.get('name')
        if not customer or not customer.strip():
            return JsonResponse({'ok': False, 'error': '客户不能为空'}, status=400)
        amount = payload.get('amount')
        if amount is None or amount == '':
            return JsonResponse({'ok': False, 'error': '金额不能为空'}, status=400)
        try:
            amount = int(amount)
        except (ValueError, TypeError):
            return JsonResponse({'ok': False, 'error': '金额格式错误'}, status=400)
        if amount <= 0:
            return JsonResponse({'ok': False, 'error': '金额不能为空'}, status=400)
        address = payload.get('address')
        if not address or not address.strip():
            return JsonResponse({'ok': False, 'error': '地址不能为空'}, status=400)
        phone = payload.get('phone')
        if not phone or not phone.strip():
            return JsonResponse({'ok': False, 'error': '电话不能为空'}, status=400)
        ship_date_val = payload.get('ship_date')
        if not ship_date_val:
            return JsonResponse({'ok': False, 'error': '发货日期不能为空'}, status=400)
        items = payload.get('items') or []
        if not items or len(items) < 1:
            return JsonResponse({'ok': False, 'error': '项目至少要有一项'}, status=400)
        attach = payload.get('attachments') or []
        if not attach or len(attach) < 1:
            return JsonResponse({'ok': False, 'error': '合同附件不能为空'}, status=400)
        # allow caller to specify status: 0 (save/draft) or 3 (submit -> 跳转到待财务审核)
        try:
            status = int(payload.get('status', 3))
        except Exception:
            status = 3
        if status not in (0, 3):
            status = 3
        # generate id using DB count but ensure uniqueness (loop if needed)
        base = 1000 + Order.objects.count() + 1
        # loop until an unused id is found
        while True:
            oid = f'O-{base}'
            if not Order.objects.filter(pk=oid).exists():
                break
            base += 1
        try:
            # parse ship_date
            try:
                from datetime import date
                ship_date = date.fromisoformat(ship_date_val)
            except Exception:
                return JsonResponse({'ok': False, 'error': '发货日期格式错误'}, status=400)
            action_name = 'create_submit' if status == 3 else 'create_save'
            current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            history = [{'by': username, 'action': action_name, 'status': status, 'time': current_time}]
            if status == 3:
                history.append({'by': '生产', 'action': 'production_approved', 'status': 3, 'time': current_time})
                history.append({'by': '仓库', 'action': 'warehouse_approved', 'status': 3, 'time': current_time})
            order = Order.objects.create(id=oid, customer=customer, address=address, phone=phone, ship_date=ship_date, items=items, attachments=attach, status=status, amount=int(amount), history=history)
        except Exception as e:
            # return helpful error instead of 500 stack
            return JsonResponse({'ok': False, 'error': str(e)}, status=500)
        return JsonResponse({'ok': True, 'order': order.to_dict()})

    return HttpResponseBadRequest('method not allowed')


@csrf_exempt
@require_http_methods(["POST"])
def update_order_view(request):
    # allow sales to modify an order and set it back to status=1
    payload = {}
    if request.content_type and 'application/json' in request.content_type:
        try:
            payload = json.loads(request.body.decode() or '{}')
        except Exception:
            return HttpResponseBadRequest('invalid json')
    else:
        payload = {k: v for k, v in request.POST.items()}
    order_id = payload.get('id')
    if not order_id:
        return HttpResponseBadRequest('id required')
    # determine user and role
    user_sess = request.session.get('user')
    if user_sess:
        role = user_sess.get('role')
        name = user_sess.get('name')
    elif request.user.is_authenticated:
        role = request.user.first_name
        name = request.user.username
    else:
        return HttpResponseForbidden('login required')
    if role != 'sales':
        return HttpResponseForbidden('only sales can modify')
    try:
        o = Order.objects.get(pk=order_id)
    except Order.DoesNotExist:
        return JsonResponse({'error': 'not found'}, status=404)
    # update fields
    customer = payload.get('customer')
    amount = payload.get('amount')
    items = payload.get('items')
    status = payload.get('status')
    if customer is not None:
        if not customer or not customer.strip():
            return JsonResponse({'ok': False, 'error': '客户不能为空'}, status=400)
        o.customer = customer
    if not o.customer or not o.customer.strip():
        return JsonResponse({'ok': False, 'error': '客户不能为空'}, status=400)
    if amount is not None:
        try:
            o.amount = int(amount)
        except Exception:
            return JsonResponse({'ok': False, 'error': '金额格式错误'}, status=400)
        if o.amount <= 0:
            return JsonResponse({'ok': False, 'error': '金额不能为空'}, status=400)
    if not o.amount or o.amount <= 0:
        return JsonResponse({'ok': False, 'error': '金额不能为空'}, status=400)
    address = payload.get('address')
    if address is not None:
        if not address or not address.strip():
            return JsonResponse({'ok': False, 'error': '地址不能为空'}, status=400)
        o.address = address
    if not o.address or not o.address.strip():
        return JsonResponse({'ok': False, 'error': '地址不能为空'}, status=400)
    phone = payload.get('phone')
    if phone is not None:
        if not phone or not phone.strip():
            return JsonResponse({'ok': False, 'error': '电话不能为空'}, status=400)
        o.phone = phone
    if not o.phone or not o.phone.strip():
        return JsonResponse({'ok': False, 'error': '电话不能为空'}, status=400)
    ship_date_val = payload.get('ship_date')
    if ship_date_val is not None:
        if not ship_date_val:
            return JsonResponse({'ok': False, 'error': '发货日期不能为空'}, status=400)
        try:
            from datetime import date
            o.ship_date = date.fromisoformat(ship_date_val)
        except Exception:
            return JsonResponse({'ok': False, 'error': '发货日期格式错误'}, status=400)
    if not o.ship_date:
        return JsonResponse({'ok': False, 'error': '发货日期不能为空'}, status=400)
    if items is not None:
        if not items or len(items) < 1:
            return JsonResponse({'ok': False, 'error': '项目至少要有一项'}, status=400)
        o.items = items
    if not o.items or len(o.items) < 1:
        return JsonResponse({'ok': False, 'error': '项目至少要有一项'}, status=400)
    attachments = payload.get('attachments')
    if attachments is not None:
        if not attachments or len(attachments) < 1:
            return JsonResponse({'ok': False, 'error': '合同附件不能为空'}, status=400)
        o.attachments = attachments
    if not o.attachments or len(o.attachments) < 1:
        return JsonResponse({'ok': False, 'error': '合同附件不能为空'}, status=400)
    # allow sales to save as draft (0) or submit (3); default to 3 when unspecified
    try:
        st = int(status) if status is not None else 3
    except Exception:
        st = 3
    if st not in (0, 3):
        st = 3
    o.status = st
    hist = o.history or []
    current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    hist.append({'by': name, 'action': ('modify_save' if st==0 else 'modify_submit'), 'status': st, 'time': current_time})
    if st == 3:
        hist.append({'by': '生产', 'action': 'production_approved', 'status': 3, 'time': current_time})
        hist.append({'by': '仓库', 'action': 'warehouse_approved', 'status': 3, 'time': current_time})
    o.history = hist
    o.save()
    return JsonResponse({'ok': True, 'order': o.to_dict()})


@require_http_methods(["GET"])
def order_detail(request, order_id):
    if not request.user.is_authenticated and not request.session.get('user'):
        return HttpResponseForbidden('login required')
    _ensure_sample()
    try:
        o = Order.objects.get(pk=order_id)
        return JsonResponse({'order': o.to_dict(), 'status_map': STATUS_MAP})
    except Order.DoesNotExist:
        return JsonResponse({'error': 'not found'}, status=404)


@csrf_exempt
@require_http_methods(["POST"])
def order_action(request):
    # determine acting user and role
    name = None
    role = None
    # prefer session user info when available
    user_sess = request.session.get('user')
    if user_sess:
        name = user_sess.get('name')
        role = user_sess.get('role')
    elif request.user.is_authenticated:
        name = request.user.username
        role = request.user.first_name
    else:
        return HttpResponseForbidden('login required')
    payload = {}
    if request.content_type and 'application/json' in request.content_type:
        try:
            payload = json.loads(request.body.decode() or '{}')
        except Exception:
            return HttpResponseBadRequest('invalid json')
    else:
        payload = {k: v for k, v in request.POST.items()}

    order_id = payload.get('id')
    action = payload.get('actionName') or payload.get('action')
    if not order_id or not action:
        return HttpResponseBadRequest('id and actionName required')

    mapping = {
        'submit': 3,
        'finance_ok': 4,
        'manager_approve': 5,
        'rnd_done': 6,
        'finish': 7,
        'reject': 8
    }
    # allowed actions by role
    allowed = {
        'sales': ['submit'],
        'production': [],
        'warehouse': [],
        'finance': ['finance_ok', 'reject'],
        'manager': ['manager_approve', 'reject'],
        'rnd': ['rnd_done'],
        'aftersales': ['finish']
    }
    try:
        o = Order.objects.get(pk=order_id)
    except Order.DoesNotExist:
        return JsonResponse({'error': 'not found'}, status=404)
    permitted = allowed.get(role, [])
    if action not in permitted:
        return HttpResponseForbidden('action not permitted for your role')
    next_status = mapping.get(action)
    if next_status is None:
        return HttpResponseBadRequest('unknown action')
    # update
    o.status = next_status
    hist = o.history or []
    current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    hist.append({'by': name, 'action': action, 'status': next_status, 'time': current_time})
    o.history = hist
    o.save()
    return JsonResponse({'ok': True, 'order': o.to_dict()})


@csrf_exempt
@require_http_methods(["POST"])
def import_orders_view(request):
    # development helper: import orders from orders_data.json into DB
    # restrict to staff users
    if not (request.user.is_authenticated and request.user.is_staff):
        return HttpResponseForbidden('staff required')
    path = os.path.join(os.path.dirname(__file__), 'orders_data.json')
    if not os.path.exists(path):
        return JsonResponse({'ok': False, 'error': 'orders_data.json not found'}, status=400)
    with open(path, 'r', encoding='utf-8') as f:
        try:
            data = json.load(f)
        except Exception as e:
            return JsonResponse({'ok': False, 'error': 'invalid json in file: %s' % str(e)}, status=400)
    created = 0
    for o in data:
        if Order.objects.filter(pk=o.get('id')).exists():
            continue
        Order.objects.create(id=o.get('id'), customer=o.get('customer',''), amount=o.get('amount',0), status=o.get('status',0), items=o.get('items',[]), history=o.get('history',[]))
        created += 1
    return JsonResponse({'ok': True, 'created': created})


@csrf_exempt
def upload_file(request):
    """Accept a file upload and save it to media/uploads. Returns {'ok':True,'url': url}
    This endpoint is for development/demo only and is csrf_exempt for simpler integration.
    """
    print(f"DEBUG: Request method: {request.method}")
    print(f"DEBUG: Request FILES: {list(request.FILES.keys())}")
    print(f"DEBUG: Request POST: {list(request.POST.keys())}")
    
    if request.method != 'POST':
        return HttpResponseBadRequest('Only POST method is allowed')
    
    if 'file' not in request.FILES:
        return HttpResponseBadRequest('file required')
    f = request.FILES['file']
    upload_dir = os.path.join(settings.MEDIA_ROOT, 'uploads')
    os.makedirs(upload_dir, exist_ok=True)
    # use a safe name
    import uuid
    ext = os.path.splitext(f.name)[1]
    fname = f"{uuid.uuid4().hex}{ext}"
    path = os.path.join(upload_dir, fname)
    with open(path, 'wb') as out:
        for chunk in f.chunks():
            out.write(chunk)
    url = (settings.MEDIA_URL.rstrip('/') + '/uploads/' + fname) if hasattr(settings, 'MEDIA_URL') else '/media/uploads/' + fname
    print(f"DEBUG: Upload successful, URL: {url}")
    return JsonResponse({'ok': True, 'url': url})


# registration
@csrf_exempt
@require_http_methods(["POST"])
def register_view(request):
    payload = {}
    if request.content_type and 'application/json' in request.content_type:
        try:
            payload = json.loads(request.body.decode() or '{}')
        except Exception:
            return HttpResponseBadRequest('invalid json')
    else:
        payload = {k: v for k, v in request.POST.items()}

    username = payload.get('username')
    password = payload.get('password')
    role = payload.get('role')
    if not username or not password or not role:
        return HttpResponseBadRequest('username, password and role required')
    if User.objects.filter(username=username).exists():
        return JsonResponse({'ok': False, 'error': 'user exists'}, status=400)
    try:
        user = User.objects.create_user(username=username, password=password)
        user.first_name = role
        user.save()
    except Exception as e:
        # return error message to frontend to aid debugging
        return JsonResponse({'ok': False, 'error': str(e)}, status=500)
    # auto login
    dj_login(request, user)
    request.session['user'] = {'name': user.username, 'role': role}
    return JsonResponse({'ok': True, 'user': request.session['user']})


@csrf_exempt
@require_http_methods(["POST"])
def set_role_view(request):
    """Development helper: allow a logged-in user to set their role (updates User.first_name and session).
    This is temporary and intended for development only."""
    if not request.user.is_authenticated and not request.session.get('user'):
        return HttpResponseForbidden('login required')
    payload = {}
    if request.content_type and 'application/json' in request.content_type:
        try:
            payload = json.loads(request.body.decode() or '{}')
        except Exception:
            return HttpResponseBadRequest('invalid json')
    else:
        payload = {k: v for k, v in request.POST.items()}
    role = payload.get('role')
    allowed_roles = {m['role'] for m in MODULES}
    if role not in allowed_roles:
        return HttpResponseBadRequest('invalid role')
    # update authenticated user if present
    if request.user.is_authenticated:
        u = request.user
        u.first_name = role
        u.save()
        request.session['user'] = {'name': u.username, 'role': role}
        return JsonResponse({'ok': True, 'user': {'name': u.username, 'role': role}})
    # otherwise update session entry
    user_sess = request.session.get('user')
    if user_sess:
        user_sess['role'] = role
        request.session['user'] = user_sess
        return JsonResponse({'ok': True, 'user': user_sess})
    return HttpResponseForbidden('login required')


@ensure_csrf_cookie
def csrf_token_view(request):
    """Return CSRF token - call this before uploading files to ensure cookie is set"""
    return JsonResponse({'ok': True})
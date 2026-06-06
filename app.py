import os
import uuid
from datetime import datetime, timedelta, date
from functools import wraps

import pymysql
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
from werkzeug.utils import secure_filename

from config import Config

# 创建 Flask 应用实例，加载配置类
app = Flask(__name__)
app.config.from_object(Config)

# 初始化上传目录结构 —— static/uploads/ 下有 images/、videos/、documents/ 三个子目录
for sub in ['images', 'videos', 'documents']:
    os.makedirs(os.path.join(Config.UPLOAD_FOLDER, sub), exist_ok=True)


def get_db():
    """获取数据库连接 —— 每次请求新建连接，使用完毕后由调用方关闭。
    使用 DictCursor 使查询结果返回字典格式（可用列名访问，而非数字索引）"""
    return pymysql.connect(
        host=Config.MYSQL_HOST,
        port=Config.MYSQL_PORT,
        user=Config.MYSQL_USER,
        password=Config.MYSQL_PASSWORD,
        database=Config.MYSQL_DB,
        charset=Config.MYSQL_CHARSET,
        cursorclass=pymysql.cursors.DictCursor,  # 查询结果为 dict 而非 tuple
    )


def allowed_file(filename):
    """根据文件扩展名判断文件类型并返回子目录名。
    返回 (是否允许, 子目录名) —— 子目录为 images/videos/documents 之一"""
    if '.' not in filename:
        return False, None
    ext = filename.rsplit('.', 1)[1].lower()  # 取扩展名并转小写
    if ext in Config.ALLOWED_IMAGE_EXTENSIONS:
        return True, 'images'
    if ext in Config.ALLOWED_VIDEO_EXTENSIONS:
        return True, 'videos'
    if ext in Config.ALLOWED_DOCUMENT_EXTENSIONS:
        return True, 'documents'
    return False, None


def save_uploaded_file(file):
    """保存上传文件到对应子目录，文件名为 UUID 防重名。
    返回 (原始文件名, 文件类型, 相对路径, 文件大小) 元组"""
    if not file or file.filename == '':
        return None
    ok, subdir = allowed_file(file.filename)  # 根据扩展名确定存储子目录
    if not ok:
        return None
    ext = file.filename.rsplit('.', 1)[1].lower()
    unique_name = f"{uuid.uuid4().hex}.{ext}"  # UUID 命名防止文件名冲突
    save_path = os.path.join(Config.UPLOAD_FOLDER, subdir, unique_name)
    file.save(save_path)  # Flask 的文件保存方法
    file_size = os.path.getsize(save_path)
    # 构建相对路径用于数据库存储和静态文件访问
    rel_path = f"uploads/{subdir}/{unique_name}"
    # file_type：images→image, videos→video, documents→document —— 去掉复数 s
    return file.filename, subdir[:-1] if subdir != 'documents' else 'document', rel_path, file_size


# ==================== 权限控制装饰器（基于 Flask Session 实现 RBAC） ====================

def login_required(f):
    """登录验证装饰器 —— 检查 session 中是否有 user_id，无则重定向到登录页"""
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    """管理员权限装饰器 —— 先检查登录，再检查 role=='admin'，不满足则提示"权限不足"并跳转首页"""
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        if session.get('role') != 'admin':
            flash('权限不足，仅管理员可访问', 'danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated


def student_required(f):
    """学生权限装饰器 —— 先检查登录，再检查 role=='student'，不满足则提示"权限不足"并跳转首页"""
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        if session.get('role') != 'student':
            flash('权限不足，仅学生可访问', 'danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated


@app.route('/login', methods=['GET', 'POST'])
def login():
    """双通道登录：管理员用 name+密码 登录 librarian 表，学生用 student_id+密码 登录 student 表。
    前端通过 login_type 下拉框选择登录通道"""
    if request.method == 'POST':
        login_type = request.form.get('login_type', 'librarian')  # 默认管理员登录
        username = request.form.get('username', '')
        password = request.form.get('password', '')

        db = get_db()
        cur = db.cursor()
        if login_type == 'student':
            # 学生登录通道：用学号查 student 表
            cur.execute("SELECT * FROM student WHERE student_id=%s AND password=%s", (username, password))
            user = cur.fetchone()
            if user:
                # 登录成功 → 在 Flask Session 中写入用户身份信息
                session['user_id'] = user['student_id']       # 学号作为唯一标识
                session['username'] = user['name']             # 用于页面显示
                session['role'] = 'student'                    # 学生角色固定为 'student'
                flash(f'欢迎回来，{user["name"]}', 'success')
                return redirect(url_for('student_portal'))     # 学生登录后进入个人中心
            else:
                flash('学号或密码错误', 'danger')
        else:
            # 管理员登录通道：用姓名查 librarian 表
            cur.execute("SELECT * FROM librarian WHERE name=%s AND password=%s", (username, password))
            user = cur.fetchone()
            if user:
                session['user_id'] = user['librarian_id']      # 管理员ID
                session['username'] = user['name']
                session['role'] = user['role']                  # 使用数据库中的角色：admin 或 staff
                flash(f'欢迎回来，{user["name"]}', 'success')
                return redirect(url_for('index'))               # 管理员登录后进入首页仪表盘
            else:
                flash('用户名或密码错误', 'danger')
        cur.close()
        db.close()
    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    """学生自主注册 —— 填写学号、姓名等必填信息后插入 student 表。
    密码至少6位，学号重复时捕获 IntegrityError 提示'已注册'"""
    if request.method == 'POST':
        # 获取表单数据并 strip 空白
        student_id = request.form.get('student_id', '').strip()
        name = request.form.get('name', '').strip()
        gender = request.form.get('gender', '')
        major = request.form.get('major', '').strip()
        password = request.form.get('password', '')
        confirm = request.form.get('confirm_password', '')  # 确认密码
        phone = request.form.get('phone', '').strip()
        email = request.form.get('email', '').strip()
        enrollment_year = request.form.get('enrollment_year', '').strip()

        # 前端校验失败时重新渲染表单
        if not student_id or not name or not gender or not major or not password:
            flash('请填写所有必填项', 'danger')
            return render_template('register.html')
        if password != confirm:
            flash('两次密码输入不一致', 'danger')
            return render_template('register.html')
        if len(password) < 6:
            flash('密码长度不能少于6位', 'danger')
            return render_template('register.html')

        db = get_db()
        cur = db.cursor()
        try:
            cur.execute(
                "INSERT INTO student (student_id, name, gender, major, phone, email, password, enrollment_year) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
                (student_id, name, gender, major,
                 phone or None, email or None, password,   # 空字符串转为 NULL
                 int(enrollment_year) if enrollment_year else None)
            )
            db.commit()
            flash('注册成功，请登录', 'success')
            return redirect(url_for('login'))
        except pymysql.IntegrityError:
            # 学号是主键，重复插入触发此异常
            flash('该学号已被注册', 'danger')
        finally:
            cur.close()
            db.close()
    return render_template('register.html')


@app.route('/logout')
def logout():
    session.clear()
    flash('已退出登录', 'info')
    return redirect(url_for('login'))


# ==================== 学生自助门户（仅学生角色可访问） ====================

@app.route('/student/portal')
@student_required
def student_portal():
    """学生个人中心 —— 展示个人信息、借阅记录、预定记录、逾期记录四部分。
    每部分通过 JOIN 查询获取关联的图书名称"""
    student_id = session['user_id']  # 从 Session 取当前登录学生的学号
    db = get_db()
    cur = db.cursor()

    # 个人信息
    cur.execute("SELECT * FROM student WHERE student_id=%s", (student_id,))
    student = cur.fetchone()

    # 借阅记录 —— JOIN book 表获取书名
    cur.execute("""
        SELECT br.*, b.title AS book_title
        FROM borrow_record br
        JOIN book b ON br.book_id = b.book_id
        WHERE br.student_id=%s
        ORDER BY br.borrow_date DESC
    """, (student_id,))
    borrows = cur.fetchall()

    # 预定记录 —— 学生可在个人中心取消预定
    cur.execute("""
        SELECT r.*, b.title AS book_title
        FROM reservation r
        JOIN book b ON r.book_id = b.book_id
        WHERE r.student_id=%s
        ORDER BY r.reservation_date DESC
    """, (student_id,))
    reservations = cur.fetchall()

    # 逾期记录 —— 通过 borrow_record 关联到学生
    cur.execute("""
        SELECT o.*, b.title AS book_title
        FROM overdue_record o
        JOIN borrow_record br ON o.borrow_id = br.borrow_id
        JOIN book b ON br.book_id = b.book_id
        WHERE br.student_id=%s
        ORDER BY o.created_at DESC
    """, (student_id,))
    overdues = cur.fetchall()

    cur.close()
    db.close()
    return render_template('student_portal.html', student=student, borrows=borrows,
                           reservations=reservations, overdues=overdues)


@app.route('/student/reservation/add', methods=['POST'])
@student_required
def student_add_reservation():
    student_id = session['user_id']
    book_id = int(request.form['book_id'])
    db = get_db()
    cur = db.cursor()
    cur.execute(
        "INSERT INTO reservation (student_id, book_id, reservation_date, expire_date, status) "
        "VALUES (%s, %s, CURDATE(), DATE_ADD(CURDATE(), INTERVAL 7 DAY), '有效')",
        (student_id, book_id)
    )
    db.commit()
    cur.close()
    db.close()
    flash('预定成功', 'success')
    return redirect(url_for('student_portal'))


@app.route('/student/reservation/<int:rid>/cancel', methods=['POST'])
@student_required
def student_cancel_reservation(rid):
    student_id = session['user_id']
    db = get_db()
    cur = db.cursor()
    cur.execute("UPDATE reservation SET status='已取消' WHERE reservation_id=%s AND student_id=%s", (rid, student_id))
    db.commit()
    cur.close()
    db.close()
    flash('预定已取消', 'success')
    return redirect(url_for('student_portal'))


@app.route('/student/books/<int:book_id>')
@student_required
def student_book_detail(book_id):
    db = get_db()
    cur = db.cursor()
    cur.execute("SELECT * FROM book WHERE book_id=%s", (book_id,))
    book = cur.fetchone()
    if not book:
        flash('图书不存在', 'danger')
        return redirect(url_for('student_book_list'))
    cur.execute("SELECT * FROM media_file WHERE related_entity='book' AND related_id=%s", (str(book_id),))
    media_files = cur.fetchall()
    cur.close()
    db.close()
    return render_template('student_book_detail.html', book=book, media_files=media_files)


@app.route('/student/books')
@student_required
def student_book_list():
    search = request.args.get('search', '')
    category = request.args.get('category', '')
    db = get_db()
    cur = db.cursor()
    query = "SELECT * FROM book WHERE available_copies > 0"
    params = []
    if search:
        query += " AND (title LIKE %s OR author LIKE %s)"
        params.extend([f'%{search}%'] * 2)
    if category:
        query += " AND category = %s"
        params.append(category)
    query += " ORDER BY title"
    cur.execute(query, params)
    books = cur.fetchall()
    for book in books:
        cur.execute("SELECT * FROM media_file WHERE related_entity='book' AND related_id=%s", (str(book['book_id']),))
        media = cur.fetchall()
        book['covers'] = [m for m in media if m['description'] == '封面图片']
        book['has_ebook'] = any(m['description'] == '电子书' for m in media)
        book['has_video'] = any(m['description'] == '视频简介' for m in media)
    cur.execute("SELECT DISTINCT category FROM book ORDER BY category")
    categories = [r['category'] for r in cur.fetchall()]
    cur.close()
    db.close()
    return render_template('student_books.html', books=books, categories=categories,
                           search=search, category=category)


# ==================== 首页仪表盘（管理员角色可访问） ====================

@app.route('/')
@login_required
def index():
    """首页仪表盘 —— 展示系统概览统计数据（图书数、学生数、活跃借阅数等）。
    学生角色自动重定向到学生门户"""
    if session.get('role') == 'student':
        return redirect(url_for('student_portal'))

    db = get_db()
    cur = db.cursor()

    # 5个 COUNT 查询获取仪表盘统计数据
    cur.execute("SELECT COUNT(*) AS cnt FROM book")
    book_count = cur.fetchone()['cnt']                    # 图书总数

    cur.execute("SELECT COUNT(*) AS cnt FROM student")
    student_count = cur.fetchone()['cnt']                 # 学生总数

    cur.execute("SELECT COUNT(*) AS cnt FROM borrow_record WHERE status='借出'")
    active_borrows = cur.fetchone()['cnt']                # 当前借出数量

    cur.execute("SELECT COUNT(*) AS cnt FROM borrow_record WHERE status='逾期'")
    overdue_count = cur.fetchone()['cnt']                 # 当前逾期数量

    cur.execute("SELECT COUNT(*) AS cnt FROM reservation WHERE status='有效'")
    active_reservations = cur.fetchone()['cnt']           # 有效预定数量

    cur.close()
    db.close()
    return render_template('index.html',
                           book_count=book_count,
                           student_count=student_count,
                           active_borrows=active_borrows,
                           overdue_count=overdue_count,
                           active_reservations=active_reservations)


# ==================== 图书管理（仅 admin 角色可访问） ====================

@app.route('/books')
@admin_required
def book_list():
    """图书列表页 —— 支持按书名/作者/ISBN 模糊搜索和按分类筛选。
    使用动态 SQL 拼接 WHERE 条件，1=1 作为占位起点方便拼接"""
    search = request.args.get('search', '')
    category = request.args.get('category', '')
    db = get_db()
    cur = db.cursor()

    # 动态构建查询 —— 使用参数化查询防止 SQL 注入
    query = "SELECT * FROM book WHERE 1=1"          # 1=1 充当占位，方便追加 AND 条件
    params = []
    if search:
        query += " AND (title LIKE %s OR author LIKE %s OR isbn LIKE %s)"
        params.extend([f'%{search}%'] * 3)          # 三个字段做模糊匹配
    if category:
        query += " AND category = %s"               # 精确分类筛选
        params.append(category)
    query += " ORDER BY book_id DESC"
    cur.execute(query, params)
    books = cur.fetchall()

    # 获取所有不重复的分类，用于前端筛选下拉框
    cur.execute("SELECT DISTINCT category FROM book ORDER BY category")
    categories = [r['category'] for r in cur.fetchall()]
    cur.close()
    db.close()
    return render_template('books/list.html', books=books, categories=categories,
                           search=search, category=category)


@app.route('/books/add', methods=['GET', 'POST'])
@admin_required
def book_add():
    """新增图书 —— available_copies 默认等于 total_copies（新书上架时全部可借）"""
    if request.method == 'POST':
        db = get_db()
        cur = db.cursor()
        # 注意：available_copies = total_copies —— 新书上架时库存全满
        cur.execute(
            "INSERT INTO book (isbn, title, author, publisher, publish_date, category, "
            "price, total_copies, available_copies, description) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
            (request.form.get('isbn'), request.form['title'], request.form['author'],
             request.form.get('publisher'), request.form.get('publish_date') or None,
             request.form.get('category'), request.form.get('price') or None,
             int(request.form.get('total_copies', 1)),           # 总册数
             int(request.form.get('total_copies', 1)),           # 可借册数 = 总册数
             request.form.get('description'))
        )
        db.commit()
        cur.close()
        db.close()
        flash('图书添加成功', 'success')
        return redirect(url_for('book_list'))
    return render_template('books/form.html', book=None)  # book=None 表示新增模式


@app.route('/books/<int:book_id>')
@admin_required
def book_detail(book_id):
    """图书详情页 —— 展示图书信息 + 借阅记录（视图）+ 多媒体文件。
    是核心页面之一，图书的封面、视频、电子书都在此展示"""
    db = get_db()
    cur = db.cursor()
    cur.execute("SELECT * FROM book WHERE book_id=%s", (book_id,))
    book = cur.fetchone()
    if not book:
        flash('图书不存在', 'danger')
        return redirect(url_for('book_list'))

    # 使用视图 v_borrow_detail 获取该书的借阅历史（含学生名、书名、逾期天数等）
    cur.execute("SELECT * FROM v_borrow_detail WHERE book_id=%s ORDER BY borrow_date DESC", (book_id,))
    borrows = cur.fetchall()

    # 获取该书关联的多媒体文件 —— 封面图片、视频简介、电子书等
    cur.execute("SELECT * FROM media_file WHERE related_entity='book' AND related_id=%s "
                "ORDER BY upload_time DESC", (str(book_id),))
    media_files = cur.fetchall()

    cur.close()
    db.close()
    return render_template('books/detail.html', book=book, borrows=borrows,
                           media_files=media_files)


@app.route('/books/<int:book_id>/edit', methods=['GET', 'POST'])
@admin_required
def book_edit(book_id):
    db = get_db()
    cur = db.cursor()
    if request.method == 'POST':
        cur.execute(
            "UPDATE book SET isbn=%s, title=%s, author=%s, publisher=%s, publish_date=%s, "
            "category=%s, price=%s, total_copies=%s, available_copies=%s, description=%s WHERE book_id=%s",
            (request.form.get('isbn'), request.form['title'], request.form['author'],
             request.form.get('publisher'), request.form.get('publish_date') or None,
             request.form.get('category'), request.form.get('price') or None,
             int(request.form.get('total_copies', 1)), int(request.form.get('available_copies', 1)),
             request.form.get('description'), book_id)
        )
        db.commit()
        cur.close()
        db.close()
        flash('图书更新成功', 'success')
        return redirect(url_for('book_detail', book_id=book_id))
    cur.execute("SELECT * FROM book WHERE book_id=%s", (book_id,))
    book = cur.fetchone()
    cur.close()
    db.close()
    return render_template('books/form.html', book=book)


@app.route('/books/<int:book_id>/delete', methods=['POST'])
@admin_required
def book_delete(book_id):
    db = get_db()
    cur = db.cursor()
    cur.execute("DELETE FROM book WHERE book_id=%s", (book_id,))
    db.commit()
    cur.close()
    db.close()
    flash('图书已删除', 'success')
    return redirect(url_for('book_list'))


# ==================== Student Management ====================

@app.route('/students')
@admin_required
def student_list():
    search = request.args.get('search', '')
    db = get_db()
    cur = db.cursor()
    query = "SELECT * FROM student WHERE 1=1"
    params = []
    if search:
        query += " AND (student_id LIKE %s OR name LIKE %s OR major LIKE %s)"
        params.extend([f'%{search}%'] * 3)
    query += " ORDER BY student_id"
    cur.execute(query, params)
    students = cur.fetchall()
    cur.close()
    db.close()
    return render_template('students/list.html', students=students, search=search)


@app.route('/students/add', methods=['GET', 'POST'])
@admin_required
def student_add():
    if request.method == 'POST':
        db = get_db()
        cur = db.cursor()
        try:
            cur.execute(
                "INSERT INTO student (student_id, name, gender, major, phone, email, password, enrollment_year) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
                (request.form['student_id'], request.form['name'], request.form['gender'],
                 request.form['major'], request.form.get('phone'), request.form.get('email'),
                 request.form.get('password', '123456'), request.form.get('enrollment_year') or None)
            )
            db.commit()
            flash('学生添加成功', 'success')
            return redirect(url_for('student_list'))
        except pymysql.IntegrityError:
            flash('学号已存在', 'danger')
        finally:
            cur.close()
            db.close()
    return render_template('students/form.html', student=None)


@app.route('/students/<student_id>')
@admin_required
def student_detail(student_id):
    db = get_db()
    cur = db.cursor()
    cur.execute("SELECT * FROM student WHERE student_id=%s", (student_id,))
    student = cur.fetchone()
    if not student:
        flash('学生不存在', 'danger')
        return redirect(url_for('student_list'))
    cur.execute("SELECT * FROM v_borrow_detail WHERE student_id=%s ORDER BY borrow_date DESC", (student_id,))
    borrows = cur.fetchall()
    cur.execute("SELECT * FROM v_student_stats WHERE student_id=%s", (student_id,))
    stats = cur.fetchone()
    cur.execute("SELECT * FROM media_file WHERE related_entity='student' AND related_id=%s", (student_id,))
    media_files = cur.fetchall()
    cur.close()
    db.close()
    return render_template('students/detail.html', student=student, borrows=borrows, stats=stats, media_files=media_files)


@app.route('/students/<student_id>/edit', methods=['GET', 'POST'])
@admin_required
def student_edit(student_id):
    db = get_db()
    cur = db.cursor()
    if request.method == 'POST':
        cur.execute(
            "UPDATE student SET name=%s, gender=%s, major=%s, phone=%s, email=%s, password=%s, enrollment_year=%s WHERE student_id=%s",
            (request.form['name'], request.form['gender'], request.form['major'],
             request.form.get('phone'), request.form.get('email'),
             request.form.get('password', '123456'),
             request.form.get('enrollment_year') or None, student_id)
        )
        db.commit()
        flash('学生信息更新成功', 'success')
        cur.close()
        db.close()
        return redirect(url_for('student_detail', student_id=student_id))
    cur.execute("SELECT * FROM student WHERE student_id=%s", (student_id,))
    student = cur.fetchone()
    cur.close()
    db.close()
    return render_template('students/form.html', student=student)


@app.route('/students/<student_id>/delete', methods=['POST'])
@admin_required
def student_delete(student_id):
    db = get_db()
    cur = db.cursor()
    cur.execute("DELETE FROM student WHERE student_id=%s", (student_id,))
    db.commit()
    cur.close()
    db.close()
    flash('学生已删除', 'success')
    return redirect(url_for('student_list'))


# ==================== 借阅管理（admin + staff 角色可访问） ====================

@app.route('/borrows')
@login_required
def borrow_list():
    """借阅记录列表 —— 使用视图 v_borrow_detail 查询，支持按状态筛选和关键词搜索"""
    status = request.args.get('status', '')
    search = request.args.get('search', '')
    db = get_db()
    cur = db.cursor()

    # 使用视图 v_borrow_detail —— 已预 JOIN 了 student、book、librarian 表
    query = "SELECT * FROM v_borrow_detail WHERE 1=1"
    params = []
    if status:
        query += " AND status = %s"
        params.append(status)
    if search:
        query += " AND (student_name LIKE %s OR book_title LIKE %s OR student_id LIKE %s)"
        params.extend([f'%{search}%'] * 3)
    query += " ORDER BY borrow_date DESC"
    cur.execute(query, params)
    borrows = cur.fetchall()
    cur.close()
    db.close()
    return render_template('borrow/list.html', borrows=borrows, status=status, search=search)


@app.route('/borrows/borrow', methods=['GET', 'POST'])
@login_required
def borrow_book():
    """借书操作 —— 调用存储过程 sp_borrow_book 完成事务性借书。
    存储过程内部做库存检查、借阅上限检查、库存扣减，全部在一个事务中完成"""
    if request.method == 'POST':
        db = get_db()
        cur = db.cursor()
        # 调用存储过程 sp_borrow_book —— 5个参数：
        #   p_student_id, p_book_id, p_librarian_id, p_borrow_days, p_result(OUT)
        cur.callproc('sp_borrow_book', [
            request.form['student_id'],                      # 学号
            int(request.form['book_id']),                    # 图书ID
            int(request.form.get('librarian_id', 1)),       # 经办管理员ID
            int(request.form.get('borrow_days', 30)),       # 借阅天数，默认30天
            ''                                               # OUT 参数占位
        ])
        # pymysql 中 OUT 参数通过 @_<proc>_<index> 获取
        cur.execute("SELECT @_sp_borrow_book_4 AS result")   # 第4个参数（0-based=4）是 OUT
        result = cur.fetchone()['result']
        db.commit()                                           # 提交存储过程中已 COMMIT 的事务也需要调用者 commit
        cur.close()
        db.close()
        if result.startswith('SUCCESS'):
            flash(result, 'success')
            return redirect(url_for('borrow_list'))
        else:
            flash(result, 'danger')  # ERROR 消息显示给用户
    db = get_db()
    cur = db.cursor()
    cur.execute("SELECT student_id, name FROM student ORDER BY student_id")
    students = cur.fetchall()
    cur.execute("SELECT book_id, title, available_copies FROM book WHERE available_copies > 0 ORDER BY title")
    books = cur.fetchall()
    cur.execute("SELECT librarian_id, name FROM librarian ORDER BY librarian_id")
    librarians = cur.fetchall()
    cur.close()
    db.close()
    return render_template('borrow/form.html', students=students, books=books, librarians=librarians)


@app.route('/borrows/<int:borrow_id>/return', methods=['POST'])
@login_required
def return_book(borrow_id):
    """还书操作 —— 调用存储过程 sp_return_book 完成事务性还书。
    存储过程内部做库存恢复、逾期计算、违期记录生成，全部在一个事务中完成"""
    db = get_db()
    cur = db.cursor()
    # 调用存储过程 sp_return_book —— 2个参数：p_borrow_id, p_result(OUT)
    cur.callproc('sp_return_book', [borrow_id, ''])
    cur.execute("SELECT @_sp_return_book_1 AS result")  # 获取 OUT 参数
    result = cur.fetchone()['result']
    db.commit()
    cur.close()
    db.close()
    if result.startswith('SUCCESS'):
        flash(result, 'success')  # 成功时显示例如 "SUCCESS: 还书成功，逾期5天，罚款2.5元"
    else:
        flash(result, 'danger')
    return redirect(url_for('borrow_list'))


# ==================== 预定管理（admin + staff 角色可访问） ====================

@app.route('/reservations')
@login_required
def reservation_list():
    """预定记录列表 —— 3表 JOIN 展示预定详情，支持按状态筛选"""
    status = request.args.get('status', '')
    db = get_db()
    cur = db.cursor()
    # 三表 JOIN：reservation + student + book —— 获取学生姓名和图书名
    query = """
        SELECT r.*, s.name AS student_name, b.title AS book_title
        FROM reservation r
        JOIN student s ON r.student_id = s.student_id
        JOIN book b ON r.book_id = b.book_id
        WHERE 1=1
    """
    params = []
    if status:
        query += " AND r.status = %s"
        params.append(status)
    query += " ORDER BY r.reservation_date DESC"
    cur.execute(query, params)
    reservations = cur.fetchall()
    cur.close()
    db.close()
    return render_template('reservation/list.html', reservations=reservations, status=status)


@app.route('/reservations/add', methods=['GET', 'POST'])
@login_required
def reservation_add():
    """添加预定 —— 管理员为指定学生预定指定图书，有效期自动设为7天"""
    if request.method == 'POST':
        db = get_db()
        cur = db.cursor()
        # 预定有效期 = CURDATE() + 7天
        cur.execute(
            "INSERT INTO reservation (student_id, book_id, reservation_date, expire_date, status) "
            "VALUES (%s, %s, CURDATE(), DATE_ADD(CURDATE(), INTERVAL 7 DAY), '有效')",
            (request.form['student_id'], int(request.form['book_id']))
        )
        db.commit()
        cur.close()
        db.close()
        flash('预定成功', 'success')
        return redirect(url_for('reservation_list'))
    db = get_db()
    cur = db.cursor()
    cur.execute("SELECT student_id, name FROM student ORDER BY student_id")
    students = cur.fetchall()
    cur.execute("SELECT book_id, title FROM book ORDER BY title")
    books = cur.fetchall()
    cur.close()
    db.close()
    return render_template('reservation/form.html', students=students, books=books)


@app.route('/reservations/<int:rid>/cancel', methods=['POST'])
@login_required
def reservation_cancel(rid):
    """取消预定 —— 若为"待取"状态（书已被预留），需恢复库存"""
    db = get_db()
    cur = db.cursor()
    cur.execute("SELECT status, book_id FROM reservation WHERE reservation_id=%s", (rid,))
    r = cur.fetchone()
    if r and r['status'] == '待取':
        # 待取状态的预定占用了库存，取消时恢复
        cur.execute("UPDATE book SET available_copies = available_copies + 1 WHERE book_id=%s", (r['book_id'],))
    cur.execute("UPDATE reservation SET status='已取消' WHERE reservation_id=%s", (rid,))
    db.commit()
    cur.close()
    db.close()
    flash('预定已取消', 'success')
    return redirect(url_for('reservation_list'))


@app.route('/reservations/<int:rid>/fulfill', methods=['POST'])
@login_required
def reservation_fulfill(rid):
    """确认领取预定 —— 学生来服务台取书，管理员操作借出。
    '待取'状态：库存已由还书触发器预留，此处只创建借阅记录不重复扣库存。
    '有效'状态（管理员主动新建的预定）：需检查库存并扣减。"""
    db = get_db()
    cur = db.cursor()
    try:
        cur.execute("SELECT student_id, book_id, status FROM reservation WHERE reservation_id=%s FOR UPDATE", (rid,))
        reservation = cur.fetchone()
        if not reservation:
            flash('预定记录不存在', 'danger')
            return redirect(url_for('reservation_list'))

        student_id = reservation['student_id']
        book_id = reservation['book_id']
        is_pending = (reservation['status'] == '待取')  # 还书触发器已为此预定预留了库存

        if not is_pending:
            # 管理员主动新建的预定 → 需要检查并扣减库存
            cur.execute("SELECT available_copies FROM book WHERE book_id=%s FOR UPDATE", (book_id,))
            book = cur.fetchone()
            if not book or book['available_copies'] <= 0:
                db.rollback()
                flash('图书已无库存，无法领取', 'danger')
                return redirect(url_for('reservation_list'))
            cur.execute("UPDATE book SET available_copies = available_copies - 1 WHERE book_id=%s", (book_id,))

        # 创建借阅记录（'待取'不重复扣库存，上面只在 !is_pending 时扣）
        cur.execute(
            "INSERT INTO borrow_record (student_id, book_id, librarian_id, borrow_date, due_date, status) "
            "VALUES (%s, %s, %s, CURDATE(), DATE_ADD(CURDATE(), INTERVAL 30 DAY), '借出')",
            (student_id, book_id, session.get('user_id'))
        )
        cur.execute("UPDATE reservation SET status='已取' WHERE reservation_id=%s", (rid,))
        db.commit()
        flash('预定已确认领取，借阅记录已创建', 'success')
    except Exception:
        db.rollback()
        flash('操作失败，请重试', 'danger')
    finally:
        cur.close()
        db.close()
    return redirect(url_for('reservation_list'))


# ==================== 逾期管理（admin + staff 角色可访问） ====================

@app.route('/overdue')
@login_required
def overdue_list():
    """逾期记录列表 —— 4表 JOIN 展示完整的违期信息。
    违期记录由还书存储过程自动生成，本页面只做展示和缴费确认"""
    db = get_db()
    cur = db.cursor()
    cur.execute("""
        SELECT o.*, br.student_id, s.name AS student_name, b.title AS book_title,
               br.borrow_date, br.due_date
        FROM overdue_record o
        JOIN borrow_record br ON o.borrow_id = br.borrow_id   -- 违期→借阅
        JOIN student s ON br.student_id = s.student_id        -- 借阅→学生
        JOIN book b ON br.book_id = b.book_id                 -- 借阅→图书
        ORDER BY o.created_at DESC
    """)
    records = cur.fetchall()
    cur.close()
    db.close()
    return render_template('overdue/list.html', records=records)


@app.route('/overdue/<int:oid>/pay', methods=['POST'])
@login_required
def overdue_pay(oid):
    db = get_db()
    cur = db.cursor()
    cur.execute("UPDATE overdue_record SET paid_status='已缴' WHERE overdue_id=%s", (oid,))
    db.commit()
    cur.close()
    db.close()
    flash('罚款已缴纳', 'success')
    return redirect(url_for('overdue_list'))


# ==================== 多媒体管理（admin + staff 角色可访问） ====================

@app.route('/media')
@login_required
def media_list():
    """多媒体管理页面 —— 按图书分组展示所有多媒体资源。
    分为三个区域：
    1. books_with_media：有资源的图书（蓝色卡片头，分图书展示其封面/视频/电子书）
    2. books_without_media：暂无资源的图书（灰色区块，提供上传入口）
    3. other_files：未关联图书的孤立文件（独立表格展示）
    支持按文件类型（image/video/document）筛选"""
    file_type = request.args.get('type', '')
    db = get_db()
    cur = db.cursor()

    # 获取所有图书（按书名排序）
    cur.execute("SELECT * FROM book ORDER BY title")
    all_books = cur.fetchall()

    # 获取每个图书的多媒体文件 —— {book_id: [media_files]} 映射
    book_media = {}
    for book in all_books:
        query = "SELECT * FROM media_file WHERE related_entity = 'book' AND related_id = %s"
        params = [book['book_id']]
        if file_type:
            query += " AND file_type = %s"  # 按图片/视频/文档类型筛选
            params.append(file_type)
        query += " ORDER BY upload_time DESC"
        cur.execute(query, params)
        book_media[book['book_id']] = cur.fetchall()

    # 分组：有资源的图书 vs 无资源的图书
    books_with_media = [b for b in all_books if book_media.get(b['book_id'])]
    books_without_media = [b for b in all_books if not book_media.get(b['book_id'])]

    # 获取未关联图书的孤立文件（related_entity 为空或不为 'book'）
    query = "SELECT * FROM media_file WHERE related_entity IS NULL OR related_entity != 'book'"
    params = []
    if file_type:
        query += " AND file_type = %s"
        params.append(file_type)
    query += " ORDER BY upload_time DESC"
    cur.execute(query, params)
    other_files = cur.fetchall()

    cur.close()
    db.close()
    return render_template('media/list.html', books_with_media=books_with_media,
                         books_without_media=books_without_media, book_media=book_media,
                         other_files=other_files, file_type=file_type)


@app.route('/media/upload', methods=['GET', 'POST'])
@app.route('/media/upload/<entity>/<eid>', methods=['GET', 'POST'])
@login_required
def media_upload(entity=None, eid=None):
    """文件上传 —— 支持两种路由：
    /media/upload             → 独立上传页（无预设关联实体）
    /media/upload/book/3      → 上传到 book_id=3 的图书
    /media/upload/student/xxx → 上传到指定学生

    purpose 参数用于快速设定用途：cover→封面图片, video_intro→视频简介, ebook→电子书"""
    if request.method == 'POST':
        files = request.files.getlist('files')           # 支持多文件批量上传
        descriptions = request.form.getlist('descriptions')
        purpose = request.form.get('purpose', '')
        # purpose 快捷标签映射
        purpose_labels = {'cover': '封面图片', 'video_intro': '视频简介', 'ebook': '电子书'}
        db = get_db()
        cur = db.cursor()
        count = 0
        for i, file in enumerate(files):
            result = save_uploaded_file(file)             # 保存文件到磁盘，返回元信息
            if result:
                fname, ftype, fpath, fsize = result
                desc = descriptions[i] if i < len(descriptions) else ''
                if purpose and entity == 'book':
                    desc = purpose_labels.get(purpose, desc)  # 用 purpose 覆盖描述
                # 写入 media_file 表
                cur.execute(
                    "INSERT INTO media_file (file_name, file_type, file_path, file_size, "
                    "related_entity, related_id, description) "
                    "VALUES (%s, %s, %s, %s, %s, %s, %s)",
                    (fname, ftype, fpath, fsize, entity, eid, desc)
                )
                count += 1
        db.commit()
        cur.close()
        db.close()
        flash(f'成功上传 {count} 个文件', 'success')
        # 上传后智能跳转：有实体关联则跳回实体详情页
        if entity and eid:
            if entity == 'book':
                return redirect(url_for('book_detail', book_id=int(eid)))
            elif entity == 'student':
                return redirect(url_for('student_detail', student_id=eid))
        return redirect(url_for('media_list'))
    return render_template('media/upload.html', entity=entity, eid=eid)


@app.route('/media/<int:fid>/delete', methods=['POST'])
@login_required
def media_delete(fid):
    """删除文件 —— 同时删除数据库记录和物理文件"""
    db = get_db()
    cur = db.cursor()
    cur.execute("SELECT file_path FROM media_file WHERE file_id=%s", (fid,))
    f = cur.fetchone()
    if f:
        # 删除物理文件（磁盘上的实际文件）
        full_path = os.path.join(app.static_folder, f['file_path'])
        if os.path.exists(full_path):
            os.remove(full_path)
        # 删除数据库记录
        cur.execute("DELETE FROM media_file WHERE file_id=%s", (fid,))
        db.commit()
        flash('文件已删除', 'success')
    cur.close()
    db.close()
    return redirect(url_for('media_list'))


# ==================== Librarian Management ====================

@app.route('/librarians')
@admin_required
def librarian_list():
    db = get_db()
    cur = db.cursor()
    cur.execute("SELECT * FROM librarian ORDER BY librarian_id")
    librarians = cur.fetchall()
    cur.close()
    db.close()
    return render_template('librarian/list.html', librarians=librarians)


@app.route('/librarians/add', methods=['GET', 'POST'])
@admin_required
def librarian_add():
    if request.method == 'POST':
        db = get_db()
        cur = db.cursor()
        cur.execute(
            "INSERT INTO librarian (name, phone, email, password, role) VALUES (%s, %s, %s, %s, %s)",
            (request.form['name'], request.form.get('phone'), request.form.get('email'),
             request.form.get('password', '123456'), request.form.get('role', 'staff'))
        )
        db.commit()
        cur.close()
        db.close()
        flash('管理员添加成功', 'success')
        return redirect(url_for('librarian_list'))
    return render_template('librarian/form.html', librarian=None)


@app.route('/librarians/<int:lid>/edit', methods=['GET', 'POST'])
@admin_required
def librarian_edit(lid):
    db = get_db()
    cur = db.cursor()
    if request.method == 'POST':
        cur.execute(
            "UPDATE librarian SET name=%s, phone=%s, email=%s, password=%s, role=%s WHERE librarian_id=%s",
            (request.form['name'], request.form.get('phone'), request.form.get('email'),
             request.form.get('password', '123456'), request.form.get('role', 'staff'), lid)
        )
        db.commit()
        flash('管理员信息更新成功', 'success')
        cur.close()
        db.close()
        return redirect(url_for('librarian_list'))
    cur.execute("SELECT * FROM librarian WHERE librarian_id=%s", (lid,))
    librarian = cur.fetchone()
    cur.close()
    db.close()
    return render_template('librarian/form.html', librarian=librarian)


@app.route('/librarians/<int:lid>/delete', methods=['POST'])
@admin_required
def librarian_delete(lid):
    db = get_db()
    cur = db.cursor()
    cur.execute("DELETE FROM librarian WHERE librarian_id=%s", (lid,))
    db.commit()
    cur.close()
    db.close()
    flash('管理员已删除', 'success')
    return redirect(url_for('librarian_list'))


if __name__ == '__main__':
    app.run(debug=True, port=5000)

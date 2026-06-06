import pytest
from app import app, get_db


@pytest.fixture
def client():
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client


def login_admin(client):
    return client.post('/login', data={
        'login_type': 'librarian', 'username': '张管理', 'password': '123456'
    })


def login_staff(client):
    return client.post('/login', data={
        'login_type': 'librarian', 'username': '李助理', 'password': '123456'
    })


def login_student(client, sid='2024001'):
    return client.post('/login', data={
        'login_type': 'student', 'username': sid, 'password': '123456'
    })


# ==================== 登录测试 ====================

class TestLogin:
    def test_login_page_loads(self, client):
        r = client.get('/login')
        assert r.status_code == 200
        assert '管理员登录' in r.data.decode()
        assert '学生登录' in r.data.decode()

    def test_admin_login_success(self, client):
        r = login_admin(client)
        assert r.status_code == 302
        assert '/' in r.headers['Location']

    def test_staff_login_success(self, client):
        r = login_staff(client)
        assert r.status_code == 302

    def test_student_login_success(self, client):
        r = login_student(client)
        assert r.status_code == 302
        assert '/student/portal' in r.headers['Location']

    def test_admin_login_wrong_password(self, client):
        r = client.post('/login', data={
            'login_type': 'librarian', 'username': '张管理', 'password': 'wrong'
        })
        assert r.status_code == 200
        assert '错误' in r.data.decode()

    def test_student_login_wrong_password(self, client):
        r = client.post('/login', data={
            'login_type': 'student', 'username': '2024001', 'password': 'wrong'
        })
        assert r.status_code == 200
        assert '错误' in r.data.decode()

    def test_login_nonexistent_user(self, client):
        r = client.post('/login', data={
            'login_type': 'librarian', 'username': '不存在', 'password': '123456'
        })
        assert r.status_code == 200
        assert '错误' in r.data.decode()

    def test_logout(self, client):
        login_admin(client)
        r = client.get('/logout', follow_redirects=False)
        assert r.status_code == 302
        assert '/login' in r.headers['Location']

    def test_logout_clears_session(self, client):
        login_admin(client)
        client.get('/logout')
        r = client.get('/books', follow_redirects=False)
        assert r.status_code == 302
        assert '/login' in r.headers['Location']


# ==================== 权限控制测试 ====================

class TestAccessControl:
    def test_unauthenticated_redirect_to_login(self, client):
        pages = ['/', '/books', '/students', '/borrows', '/reservations',
                 '/overdue', '/media', '/student/portal']
        for page in pages:
            r = client.get(page, follow_redirects=False)
            assert r.status_code == 302, f'{page} should redirect to login'
            assert '/login' in r.headers['Location'], f'{page} should redirect to /login'

    def test_student_blocked_from_admin_pages(self, client):
        login_student(client)
        admin_pages = ['/books', '/students', '/books/add', '/students/add',
                       '/librarians']
        for page in admin_pages:
            r = client.get(page, follow_redirects=False)
            assert r.status_code == 302, f'Student should be blocked from {page}'

    def test_student_can_access_portal(self, client):
        login_student(client)
        r = client.get('/student/portal')
        assert r.status_code == 200

    def test_student_can_access_books(self, client):
        login_student(client)
        r = client.get('/student/books')
        assert r.status_code == 200

    def test_admin_blocked_from_student_portal(self, client):
        login_admin(client)
        r = client.get('/student/portal', follow_redirects=False)
        assert r.status_code == 302

    def test_staff_blocked_from_admin_only_pages(self, client):
        login_staff(client)
        admin_pages = ['/books', '/students', '/librarians']
        for page in admin_pages:
            r = client.get(page, follow_redirects=False)
            assert r.status_code == 302, f'Staff should be blocked from {page}'

    def test_staff_can_access_borrows(self, client):
        login_staff(client)
        r = client.get('/borrows')
        assert r.status_code == 200

    def test_admin_can_access_all_pages(self, client):
        login_admin(client)
        pages = ['/books', '/students', '/borrows', '/reservations',
                 '/overdue', '/media', '/librarians']
        for page in pages:
            r = client.get(page)
            assert r.status_code == 200, f'Admin should access {page}'


# ==================== 注册测试 ====================

class TestRegister:
    def test_register_page_loads(self, client):
        r = client.get('/register')
        assert r.status_code == 200
        assert '学生注册' in r.data.decode()

    def test_register_success(self, client):
        conn = get_db()
        cur = conn.cursor()
        cur.execute("DELETE FROM student WHERE student_id = '2024TEST1'")
        conn.commit()

        r = client.post('/register', data={
            'student_id': '2024TEST1',
            'name': '测试注册',
            'gender': '男',
            'major': '测试专业',
            'password': '123456',
            'confirm_password': '123456',
        }, follow_redirects=False)
        assert r.status_code == 302
        assert '/login' in r.headers['Location']

        cur.execute("DELETE FROM student WHERE student_id = '2024TEST1'")
        conn.commit()

    def test_register_duplicate_student_id(self, client):
        conn = get_db()
        cur = conn.cursor()
        cur.execute("DELETE FROM student WHERE student_id = '2024TEST2'")
        conn.commit()

        client.post('/register', data={
            'student_id': '2024TEST2',
            'name': '第一个',
            'gender': '男',
            'major': '专业',
            'password': '123456',
            'confirm_password': '123456',
        })
        r = client.post('/register', data={
            'student_id': '2024TEST2',
            'name': '重复',
            'gender': '女',
            'major': '专业',
            'password': '123456',
            'confirm_password': '123456',
        })
        assert r.status_code == 200
        assert '已被注册' in r.data.decode()

        cur.execute("DELETE FROM student WHERE student_id = '2024TEST2'")
        conn.commit()

    def test_register_password_mismatch(self, client):
        r = client.post('/register', data={
            'student_id': '2024TEST3',
            'name': '密码不匹配',
            'gender': '男',
            'major': '专业',
            'password': '123456',
            'confirm_password': '654321',
        })
        assert r.status_code == 200
        assert '不一致' in r.data.decode()

    def test_register_short_password(self, client):
        r = client.post('/register', data={
            'student_id': '2024TEST4',
            'name': '短密码',
            'gender': '男',
            'major': '专业',
            'password': '123',
            'confirm_password': '123',
        })
        assert r.status_code == 200
        assert '6位' in r.data.decode()

    def test_register_missing_required_fields(self, client):
        r = client.post('/register', data={
            'student_id': '',
            'name': '',
            'gender': '',
            'major': '',
            'password': '123456',
            'confirm_password': '123456',
        })
        assert r.status_code == 200
        assert '必填' in r.data.decode()

    def test_register_then_login(self, client):
        conn = get_db()
        cur = conn.cursor()
        cur.execute("DELETE FROM student WHERE student_id = '2024TEST5'")
        conn.commit()

        client.post('/register', data={
            'student_id': '2024TEST5',
            'name': '注册后登录',
            'gender': '女',
            'major': '软件工程',
            'password': 'abcdef',
            'confirm_password': 'abcdef',
        })
        r = client.post('/login', data={
            'login_type': 'student', 'username': '2024TEST5', 'password': 'abcdef'
        }, follow_redirects=False)
        assert r.status_code == 302
        assert '/student/portal' in r.headers['Location']

        cur.execute("DELETE FROM student WHERE student_id = '2024TEST5'")
        conn.commit()


# ==================== 图书管理测试 ====================

class TestBookManagement:
    def test_book_list(self, client):
        login_admin(client)
        r = client.get('/books')
        assert r.status_code == 200
        assert '图书管理' in r.data.decode()

    def test_book_search(self, client):
        login_admin(client)
        r = client.get('/books?search=数据库')
        assert r.status_code == 200
        assert '数据库' in r.data.decode()

    def test_book_category_filter(self, client):
        login_admin(client)
        r = client.get('/books?category=计算机')
        assert r.status_code == 200

    def test_book_add(self, client):
        # 先清理可能残留的测试数据
        conn = get_db()
        cur = conn.cursor()
        cur.execute("DELETE FROM book WHERE isbn = '978-7-TEST-ADD'")
        conn.commit()

        login_admin(client)
        r = client.post('/books/add', data={
            'isbn': '978-7-TEST-ADD',
            'title': '测试图书新增',
            'author': '测试作者',
            'publisher': '测试出版社',
            'category': '测试',
            'price': '29.99',
            'total_copies': '2',
            'description': '测试描述'
        }, follow_redirects=False)
        assert r.status_code == 302
        assert '/books' in r.headers['Location']

        # 清理测试数据
        cur.execute("DELETE FROM book WHERE isbn = '978-7-TEST-ADD'")
        conn.commit()

    def test_book_edit(self, client):
        login_admin(client)
        r = client.get('/books/1/edit')
        assert r.status_code == 200
        assert '编辑图书' in r.data.decode()

    def test_book_detail(self, client):
        login_admin(client)
        r = client.get('/books/1')
        assert r.status_code == 200

    def test_book_detail_not_found(self, client):
        login_admin(client)
        r = client.get('/books/99999', follow_redirects=False)
        assert r.status_code == 302
        assert '/books' in r.headers['Location']


# ==================== 学生管理测试 ====================

class TestStudentManagement:
    def test_student_list(self, client):
        login_admin(client)
        r = client.get('/students')
        assert r.status_code == 200
        assert '学生管理' in r.data.decode()

    def test_student_search(self, client):
        login_admin(client)
        r = client.get('/students?search=王小明')
        assert r.status_code == 200
        assert '王小明' in r.data.decode()

    def test_student_add(self, client):
        conn = get_db()
        cur = conn.cursor()
        cur.execute("DELETE FROM student WHERE student_id = '2024TADD1'")
        conn.commit()

        login_admin(client)
        r = client.post('/students/add', data={
            'student_id': '2024TADD1',
            'name': '管理员添加',
            'gender': '男',
            'major': '计算机',
            'password': '123456',
        }, follow_redirects=False)
        assert r.status_code == 302
        assert '/students' in r.headers['Location']

        cur.execute("DELETE FROM student WHERE student_id = '2024TADD1'")
        conn.commit()

    def test_student_edit(self, client):
        login_admin(client)
        r = client.get('/students/2024001/edit')
        assert r.status_code == 200
        assert '编辑学生' in r.data.decode()

    def test_student_detail(self, client):
        login_admin(client)
        r = client.get('/students/2024001')
        assert r.status_code == 200

    def test_student_detail_not_found(self, client):
        login_admin(client)
        r = client.get('/students/999999', follow_redirects=False)
        assert r.status_code == 302
        assert '/students' in r.headers['Location']


# ==================== 借阅管理测试 ====================

class TestBorrowManagement:
    def test_borrow_list(self, client):
        login_admin(client)
        r = client.get('/borrows')
        assert r.status_code == 200
        assert '借阅管理' in r.data.decode()

    def test_borrow_status_filter(self, client):
        login_admin(client)
        for status in ['借出', '已还', '逾期']:
            r = client.get(f'/borrows?status={status}')
            assert r.status_code == 200

    def test_borrow_book_form(self, client):
        login_admin(client)
        r = client.get('/borrows/borrow')
        assert r.status_code == 200
        assert '借阅' in r.data.decode()


# ==================== 预定管理测试 ====================

class TestReservationManagement:
    def test_reservation_list(self, client):
        login_admin(client)
        r = client.get('/reservations')
        assert r.status_code == 200
        assert '预定管理' in r.data.decode()

    def test_reservation_add_form(self, client):
        login_admin(client)
        r = client.get('/reservations/add')
        assert r.status_code == 200


# ==================== 学生个人中心测试 ====================

class TestStudentPortal:
    def test_portal_shows_student_info(self, client):
        login_student(client, '2024001')
        r = client.get('/student/portal')
        assert r.status_code == 200
        assert '王小明' in r.data.decode()
        assert '个人信息' in r.data.decode()

    def test_portal_shows_borrows(self, client):
        login_student(client, '2024001')
        r = client.get('/student/portal')
        assert r.status_code == 200
        assert '我的借阅' in r.data.decode()

    def test_portal_shows_reservations(self, client):
        login_student(client, '2024003')
        r = client.get('/student/portal')
        assert r.status_code == 200
        assert '我的预定' in r.data.decode()

    def test_portal_shows_overdues(self, client):
        login_student(client, '2024003')
        r = client.get('/student/portal')
        assert r.status_code == 200
        assert '我的逾期' in r.data.decode()

    def test_student_book_list(self, client):
        login_student(client)
        r = client.get('/student/books')
        assert r.status_code == 200
        assert '图书浏览' in r.data.decode()

    def test_student_book_search(self, client):
        login_student(client)
        r = client.get('/student/books?search=Python')
        assert r.status_code == 200
        assert 'Python' in r.data.decode()

    def test_student_add_reservation(self, client):
        conn = get_db()
        cur = conn.cursor()
        # 清理可能残留的测试预约
        cur.execute("DELETE FROM reservation WHERE student_id = '2024004' AND book_id = 2")
        conn.commit()

        login_student(client, '2024004')
        r = client.post('/student/reservation/add', data={'book_id': 2}, follow_redirects=False)
        assert r.status_code == 302
        assert '/student/portal' in r.headers['Location']

        # 清理测试预约
        cur.execute("DELETE FROM reservation WHERE student_id = '2024004' AND book_id = 2")
        conn.commit()

    def test_student_cancel_reservation(self, client):
        conn = get_db()
        cur = conn.cursor()

        login_student(client, '2024003')
        r = client.post('/student/reservation/1/cancel', follow_redirects=False)
        assert r.status_code == 302

        # 恢复预定状态
        cur.execute("UPDATE reservation SET status = '有效' WHERE reservation_id = 1")
        conn.commit()


# ==================== 逾期管理测试 ====================

class TestOverdueManagement:
    def test_overdue_list(self, client):
        login_admin(client)
        r = client.get('/overdue')
        assert r.status_code == 200
        assert '逾期管理' in r.data.decode()


# ==================== 多媒体管理测试 ====================

class TestMediaManagement:
    def test_media_list(self, client):
        login_admin(client)
        r = client.get('/media')
        assert r.status_code == 200

    def test_media_type_filter(self, client):
        login_admin(client)
        for ftype in ['image', 'video', 'document']:
            r = client.get(f'/media?type={ftype}')
            assert r.status_code == 200


# ==================== 管理员管理测试 ====================

class TestLibrarianManagement:
    def test_librarian_list(self, client):
        login_admin(client)
        r = client.get('/librarians')
        assert r.status_code == 200
        assert '管理员' in r.data.decode()

    def test_librarian_add_form(self, client):
        login_admin(client)
        r = client.get('/librarians/add')
        assert r.status_code == 200
        assert '添加管理员' in r.data.decode()

    def test_librarian_edit_form(self, client):
        login_admin(client)
        r = client.get('/librarians/1/edit')
        assert r.status_code == 200
        assert '编辑管理员' in r.data.decode()


# ==================== 数据一致性测试 ====================

class TestDataConsistency:
    def test_available_copies_not_exceed_total(self, client):
        """可借数量不能超过总册数"""
        import pymysql
        from config import Config
        db = pymysql.connect(host=Config.MYSQL_HOST, port=Config.MYSQL_PORT,
                            user=Config.MYSQL_USER, password=Config.MYSQL_PASSWORD,
                            database=Config.MYSQL_DB, charset=Config.MYSQL_CHARSET,
                            cursorclass=pymysql.cursors.DictCursor)
        cur = db.cursor()
        cur.execute('SELECT book_id, title, total_copies, available_copies FROM book WHERE available_copies > total_copies')
        issues = cur.fetchall()
        cur.close(); db.close()
        assert len(issues) == 0, f'可借数量超过总册数: {issues}'

    def test_available_copies_matches_borrow_records(self, client):
        """可借数量应等于总册数减去借出和逾期的数量"""
        import pymysql
        from config import Config
        db = pymysql.connect(host=Config.MYSQL_HOST, port=Config.MYSQL_PORT,
                            user=Config.MYSQL_USER, password=Config.MYSQL_PASSWORD,
                            database=Config.MYSQL_DB, charset=Config.MYSQL_CHARSET,
                            cursorclass=pymysql.cursors.DictCursor)
        cur = db.cursor()
        cur.execute('''
            SELECT b.book_id, b.title, b.total_copies, b.available_copies,
                   (SELECT COUNT(*) FROM borrow_record br WHERE br.book_id = b.book_id AND br.status IN ('借出', '逾期')) AS borrowed
            FROM book b
            HAVING available_copies != total_copies - borrowed
        ''')
        issues = cur.fetchall()
        cur.close(); db.close()
        assert len(issues) == 0, f'可借数量与借阅记录不一致: {issues}'

    def test_available_copies_non_negative(self, client):
        """可借数量不能为负数"""
        import pymysql
        from config import Config
        db = pymysql.connect(host=Config.MYSQL_HOST, port=Config.MYSQL_PORT,
                            user=Config.MYSQL_USER, password=Config.MYSQL_PASSWORD,
                            database=Config.MYSQL_DB, charset=Config.MYSQL_CHARSET,
                            cursorclass=pymysql.cursors.DictCursor)
        cur = db.cursor()
        cur.execute('SELECT book_id, title, available_copies FROM book WHERE available_copies < 0')
        issues = cur.fetchall()
        cur.close(); db.close()
        assert len(issues) == 0, f'可借数量为负数: {issues}'

    def test_borrow_status_consistency(self, client):
        """借阅状态应与日期一致"""
        import pymysql
        from config import Config
        db = pymysql.connect(host=Config.MYSQL_HOST, port=Config.MYSQL_PORT,
                            user=Config.MYSQL_USER, password=Config.MYSQL_PASSWORD,
                            database=Config.MYSQL_DB, charset=Config.MYSQL_CHARSET,
                            cursorclass=pymysql.cursors.DictCursor)
        cur = db.cursor()
        cur.execute('''
            SELECT borrow_id, student_id, status, due_date, return_date
            FROM borrow_record
            WHERE (return_date IS NOT NULL AND status != '已还')
            OR (return_date IS NULL AND due_date < CURDATE() AND status = '借出')
        ''')
        issues = cur.fetchall()
        cur.close(); db.close()
        assert len(issues) == 0, f'借阅状态不一致: {issues}'

    def test_overdue_borrow_has_overdue_record(self, client):
        """逾期借阅应有对应的逾期记录"""
        import pymysql
        from config import Config
        db = pymysql.connect(host=Config.MYSQL_HOST, port=Config.MYSQL_PORT,
                            user=Config.MYSQL_USER, password=Config.MYSQL_PASSWORD,
                            database=Config.MYSQL_DB, charset=Config.MYSQL_CHARSET,
                            cursorclass=pymysql.cursors.DictCursor)
        cur = db.cursor()
        cur.execute('''
            SELECT br.borrow_id, br.student_id
            FROM borrow_record br
            WHERE br.status = '逾期' AND br.return_date IS NULL
            AND NOT EXISTS (SELECT 1 FROM overdue_record o WHERE o.borrow_id = br.borrow_id)
        ''')
        issues = cur.fetchall()
        cur.close(); db.close()
        assert len(issues) == 0, f'逾期借阅缺少逾期记录: {issues}'

    def test_reservation_status_consistency(self, client):
        """过期预定状态应正确"""
        import pymysql
        from config import Config
        db = pymysql.connect(host=Config.MYSQL_HOST, port=Config.MYSQL_PORT,
                            user=Config.MYSQL_USER, password=Config.MYSQL_PASSWORD,
                            database=Config.MYSQL_DB, charset=Config.MYSQL_CHARSET,
                            cursorclass=pymysql.cursors.DictCursor)
        cur = db.cursor()
        cur.execute('''
            SELECT reservation_id, student_id, expire_date
            FROM reservation
            WHERE expire_date < CURDATE() AND status = '有效'
        ''')
        issues = cur.fetchall()
        cur.close(); db.close()
        assert len(issues) == 0, f'过期预定状态仍为有效: {issues}'


# ==================== 首页测试 ====================

class TestIndex:
    def test_admin_index_shows_dashboard(self, client):
        login_admin(client)
        r = client.get('/')
        assert r.status_code == 200
        assert '图书管理' in r.data.decode()

    def test_student_index_redirects_to_portal(self, client):
        login_student(client)
        r = client.get('/', follow_redirects=False)
        assert r.status_code == 302
        assert '/student/portal' in r.headers['Location']

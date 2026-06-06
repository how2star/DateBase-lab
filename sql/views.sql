USE library_db;

-- ============================================
-- 视图1：借阅详情视图（多表 JOIN + 计算列）
-- 用途：借阅列表、图书详情、学生详情页都使用此视图
-- 包含4个表的 JOIN：borrow_record + student + book + librarian
-- 计算列 overdue_days：若未还则以当前日期计算逾期天数
-- ============================================
CREATE OR REPLACE VIEW v_borrow_detail AS
SELECT
    br.borrow_id,
    br.student_id,
    s.name AS student_name,          -- 从 student 表获取姓名
    s.major,                         -- 从 student 表获取专业
    br.book_id,
    b.title AS book_title,           -- 从 book 表获取书名
    b.author,                        -- 从 book 表获取作者
    b.isbn,                          -- 从 book 表获取 ISBN
    l.name AS librarian_name,        -- 从 librarian 表获取经办人
    br.borrow_date,
    br.due_date,
    br.return_date,
    br.status,
    -- 计算逾期天数：已还按实际归还日期算，未还按当前日期算
    DATEDIFF(COALESCE(br.return_date, CURDATE()), br.due_date) AS overdue_days
FROM borrow_record br
JOIN student s ON br.student_id = s.student_id        -- INNER JOIN（必须有关联学生）
JOIN book b ON br.book_id = b.book_id                 -- INNER JOIN（必须有关联图书）
LEFT JOIN librarian l ON br.librarian_id = l.librarian_id;  -- LEFT JOIN（经办人可为空）

-- ============================================
-- 视图2：图书借阅统计视图（GROUP BY + 条件聚合）
-- 用途：展示每本书的借阅数据统计
-- 使用 LEFT JOIN 确保0借阅的图书也会出现
-- ============================================
CREATE OR REPLACE VIEW v_book_stats AS
SELECT
    b.book_id,
    b.isbn,
    b.title,
    b.author,
    b.category,
    b.total_copies,
    b.available_copies,
    COUNT(br.borrow_id) AS total_borrows,              -- 总借阅次数
    SUM(CASE WHEN br.status = '借出' THEN 1 ELSE 0 END) AS current_borrows,  -- 当前借出数
    SUM(CASE WHEN br.status = '逾期' THEN 1 ELSE 0 END) AS overdue_count      -- 逾期数
FROM book b
LEFT JOIN borrow_record br ON b.book_id = br.book_id    -- 使用 LEFT JOIN 包含无借阅的图书
GROUP BY b.book_id, b.isbn, b.title, b.author, b.category,
         b.total_copies, b.available_copies;

-- ============================================
-- 视图3：学生借阅统计视图
-- 用途：学生详情页展示该学生的借阅统计数据
-- 包含总借阅数、当前借出数、逾期数、总罚款
-- ============================================
CREATE OR REPLACE VIEW v_student_stats AS
SELECT
    s.student_id,
    s.name,
    s.major,
    COUNT(br.borrow_id) AS total_borrows,              -- 总借阅次数
    SUM(CASE WHEN br.status = '借出' THEN 1 ELSE 0 END) AS current_borrows,  -- 当前借出
    SUM(CASE WHEN br.status = '逾期' THEN 1 ELSE 0 END) AS overdue_count,    -- 逾期次数
    IFNULL(SUM(or2.fine_amount), 0) AS total_fines      -- 总罚款金额，无违期时显示0
FROM student s
LEFT JOIN borrow_record br ON s.student_id = br.student_id
LEFT JOIN overdue_record or2 ON br.borrow_id = or2.borrow_id  -- 关联违期记录获取罚款
GROUP BY s.student_id, s.name, s.major;

-- ============================================
-- 视图4：逾期未归还视图
-- 用途：快速查看所有已逾期但尚未归还的借阅记录
-- 条件：return_date IS NULL（未归还） AND due_date < CURDATE()（已逾期）
-- ============================================
CREATE OR REPLACE VIEW v_overdue_unreturned AS
SELECT
    br.borrow_id,
    br.student_id,
    s.name AS student_name,
    s.phone AS student_phone,        -- 联系学生用
    b.title AS book_title,
    br.borrow_date,
    br.due_date,
    DATEDIFF(CURDATE(), br.due_date) AS overdue_days   -- 已逾期多少天
FROM borrow_record br
JOIN student s ON br.student_id = s.student_id
JOIN book b ON br.book_id = b.book_id
WHERE br.return_date IS NULL          -- 未归还
  AND br.due_date < CURDATE();        -- 已超过截止日期

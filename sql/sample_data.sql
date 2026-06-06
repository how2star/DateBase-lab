USE library_db;

-- 管理员
INSERT INTO librarian (name, phone, email, password, role) VALUES
('张管理', '13800000001', 'admin@library.com', '123456', 'admin'),
('李助理', '13800000002', 'staff@library.com', '123456', 'staff');

-- 学生
INSERT INTO student (student_id, name, gender, major, phone, email, password, enrollment_year) VALUES
('2024001', '王小明', '男', '计算机科学', '13900000001', 'wxm@stu.edu', '123456', 2024),
('2024002', '李小红', '女', '软件工程', '13900000002', 'lxh@stu.edu', '123456', 2024),
('2024003', '张三', '男', '信息安全', '13900000003', 'zs@stu.edu', '123456', 2024),
('2024004', '赵丽', '女', '数据科学', '13900000004', 'zl@stu.edu', '123456', 2023),
('2024005', '陈伟', '男', '人工智能', '13900000005', 'cw@stu.edu', '123456', 2023);

-- 图书 (available_copies 根据借阅记录调整)
INSERT INTO book (isbn, title, author, publisher, publish_date, category, price, total_copies, available_copies, description) VALUES
('978-7-111-40701-0', '数据库系统概论', '王珊, 萨师煊', '高等教育出版社', '2023-09-01', '计算机', 59.00, 5, 4, '经典数据库教材'),
('978-7-111-42193-5', 'Python编程从入门到实践', 'Eric Matthes', '人民邮电出版社', '2023-01-01', '编程', 89.00, 3, 2, 'Python入门经典'),
('978-7-111-54457-3', '深入理解计算机系统', 'Randal E. Bryant', '机械工业出版社', '2022-07-01', '计算机', 139.00, 2, 1, 'CSAPP经典'),
('978-7-115-54689-3', 'MySQL必知必会', 'Ben Forta', '人民邮电出版社', '2023-03-01', '数据库', 49.00, 4, 3, 'MySQL入门'),
('978-7-111-21328-7', '算法导论', 'Thomas H. Cormen', '机械工业出版社', '2022-01-01', '算法', 128.00, 3, 3, '算法经典教材'),
('978-7-115-31795-3', 'JavaScript高级程序设计', 'Nicholas C. Zakas', '人民邮电出版社', '2023-06-01', '编程', 99.00, 2, 1, 'JS红宝书'),
('978-7-111-55842-5', '数据结构与算法分析', 'Mark Allen Weiss', '机械工业出版社', '2023-02-01', '算法', 79.00, 3, 3, '数据结构教材'),
('978-7-115-56024-5', '计算机网络', '谢希仁', '电子工业出版社', '2023-08-01', '网络', 55.00, 4, 3, '网络教材');

-- 借阅记录
INSERT INTO borrow_record (student_id, book_id, librarian_id, borrow_date, due_date, return_date, status) VALUES
('2024001', 1, 1, '2026-04-01', '2026-05-01', '2026-04-28', '已还'),
('2024001', 2, 1, '2026-05-01', '2026-06-01', NULL, '借出'),
('2024002', 1, 2, '2026-05-10', '2026-06-10', NULL, '借出'),
('2024003', 3, 1, '2026-03-15', '2026-04-15', NULL, '逾期'),
('2024004', 4, 2, '2026-05-15', '2026-06-15', NULL, '借出'),
('2024005', 5, 1, '2026-04-20', '2026-05-20', '2026-05-18', '已还'),
('2024002', 6, 2, '2026-05-20', '2026-06-20', NULL, '借出'),
('PB23111624', 8, 1, '2026-04-25', '2026-05-28', NULL, '逾期');

-- 预定记录
INSERT INTO reservation (student_id, book_id, reservation_date, expire_date, status) VALUES
('2024003', 1, '2026-05-25', '2026-07-01', '有效'),
('2024005', 3, '2026-05-20', '2026-05-27', '已过期');

-- 违期记录
INSERT INTO overdue_record (borrow_id, overdue_days, fine_amount, paid_status) VALUES
(4, DATEDIFF(CURDATE(), '2026-04-15'), DATEDIFF(CURDATE(), '2026-04-15') * 0.50, '未缴'),
(8, DATEDIFF(CURDATE(), '2026-05-28'), DATEDIFF(CURDATE(), '2026-05-28') * 0.50, '未缴');

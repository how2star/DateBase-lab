USE library_db;

-- ============================================
-- 查询性能索引 —— 覆盖高频查询列
-- 设计原则：为 WHERE、JOIN、ORDER BY 中频繁出现的列建立索引
-- ============================================

-- book 表索引：支持按 ISBN、书名、分类查询
CREATE INDEX idx_book_isbn ON book(isbn);          -- ISBN 精确查找（已有 UNIQUE 约束，此索引可优化 JOIN）
CREATE INDEX idx_book_title ON book(title);        -- 书名模糊搜索加速
CREATE INDEX idx_book_category ON book(category);  -- 分类筛选加速

-- student 表索引：支持按姓名搜索
CREATE INDEX idx_student_name ON student(name);    -- 学生姓名搜索加速

-- borrow_record 表索引：借阅查询最频繁的表，为所有高频查询列建立索引
CREATE INDEX idx_borrow_student ON borrow_record(student_id);    -- 按学生查借阅记录
CREATE INDEX idx_borrow_book ON borrow_record(book_id);           -- 按图书查借阅记录
CREATE INDEX idx_borrow_date ON borrow_record(borrow_date);      -- 按借阅日期排序/筛选
CREATE INDEX idx_borrow_status ON borrow_record(status);          -- 按状态（借出/已还/逾期）筛选

-- reservation 表索引：预定查询加速
CREATE INDEX idx_reservation_student ON reservation(student_id);  -- 按学生查预定
CREATE INDEX idx_reservation_status ON reservation(status);       -- 按预定状态筛选

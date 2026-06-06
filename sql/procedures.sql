USE library_db;

DELIMITER //

-- ============================================
-- 借书存储过程（带事务保护）
-- 参数：学生ID, 图书ID, 经办管理员ID, 借阅天数, 结果输出
-- 流程：检查库存→检查借阅上限→创建记录→扣减库存
-- 特点：FOR UPDATE 行锁防并发 | EXIT HANDLER 异常回滚 | 事务原子性
-- ============================================
CREATE PROCEDURE sp_borrow_book(
    IN p_student_id VARCHAR(20),   -- 借书学生的学号
    IN p_book_id INT,              -- 被借的图书ID
    IN p_librarian_id INT,         -- 经办管理员ID
    IN p_borrow_days INT,          -- 借阅天数（默认30天）
    OUT p_result VARCHAR(200)      -- 输出结果消息（SUCCESS/ERROR 前缀）
)
BEGIN
    -- 局部变量声明
    DECLARE v_available INT;           -- 图书可借数量
    DECLARE v_borrow_count INT;        -- 学生当前借阅数
    DECLARE v_max_borrow INT DEFAULT 5; -- 每人最多同时借阅5本
    DECLARE v_borrow_id INT;           -- 新创建的借阅记录ID

    -- 异常处理：任何 SQL 错误时回滚并返回错误消息
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        SET p_result = 'ERROR: 系统异常，借书失败';
    END;

    START TRANSACTION;  -- 开启事务

    -- 步骤1：锁定目标行并检查库存（FOR UPDATE 防止并发超卖）
    SELECT available_copies INTO v_available
    FROM book WHERE book_id = p_book_id FOR UPDATE;

    IF v_available IS NULL THEN
        SET p_result = 'ERROR: 图书不存在';
        ROLLBACK;
    ELSEIF v_available <= 0 THEN
        SET p_result = 'ERROR: 图书已无可借册数';
        ROLLBACK;
    ELSE
        -- 步骤2：检查学生借阅上限（当前借出数量不能超过5本）
        SELECT COUNT(*) INTO v_borrow_count
        FROM borrow_record
        WHERE student_id = p_student_id AND status = '借出';  -- 只统计"借出"状态的

        IF v_borrow_count >= v_max_borrow THEN
            SET p_result = 'ERROR: 已达到最大借阅数量(5本)';
            ROLLBACK;
        ELSE
            -- 步骤3：创建借阅记录（due_date = borrow_date + borrow_days）
            INSERT INTO borrow_record
            (student_id, book_id, librarian_id, borrow_date, due_date, status)
            VALUES (p_student_id, p_book_id, p_librarian_id,
                    CURDATE(), DATE_ADD(CURDATE(), INTERVAL p_borrow_days DAY), '借出');

            -- 步骤4：扣减图书可借数量
            UPDATE book SET available_copies = available_copies - 1
            WHERE book_id = p_book_id;

            SET v_borrow_id = LAST_INSERT_ID();  -- 获取刚插入的自增ID
            SET p_result = CONCAT('SUCCESS: 借书成功，借阅ID: ', v_borrow_id);
            COMMIT;  -- 提交事务
        END IF;
    END IF;
END //

-- ============================================
-- 还书存储过程（带事务保护）
-- 参数：借阅ID, 结果输出
-- 流程：更新借阅状态→恢复库存→计算逾期→生成违期记录
-- 特点：自动调用 fn_calc_overdue_days 和 fn_calc_fine 计算罚款
-- ============================================
CREATE PROCEDURE sp_return_book(
    IN p_borrow_id INT,
    OUT p_result VARCHAR(200)
)
BEGIN
    DECLARE v_book_id INT;
    DECLARE v_due_date DATE;
    DECLARE v_overdue_days INT;
    DECLARE v_fine DECIMAL(10,2);     -- 罚款金额，精度10位总位数，2位小数

    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        SET p_result = 'ERROR: 系统异常，还书失败';
    END;

    START TRANSACTION;

    -- 锁定借阅记录行，获取图书ID和应还日期（只处理"借出"或"逾期"状态的）
    SELECT book_id, due_date INTO v_book_id, v_due_date
    FROM borrow_record
    WHERE borrow_id = p_borrow_id AND status IN ('借出', '逾期')
    FOR UPDATE;

    IF v_book_id IS NULL THEN
        SET p_result = 'ERROR: 借阅记录不存在或已归还';
        ROLLBACK;
    ELSE
        -- 更新借阅记录为"已还"
        UPDATE borrow_record SET return_date = CURDATE(), status = '已还'
        WHERE borrow_id = p_borrow_id;

        -- 恢复图书可借数量
        UPDATE book SET available_copies = available_copies + 1
        WHERE book_id = v_book_id;

        -- 调用存储函数计算逾期天数和罚款金额
        SET v_overdue_days = fn_calc_overdue_days(v_due_date, CURDATE());
        IF v_overdue_days > 0 THEN
            -- 逾期则计算罚款并插入违期记录
            SET v_fine = fn_calc_fine(v_overdue_days);       -- 罚款 = 天数 × 0.5元
            INSERT INTO overdue_record (borrow_id, overdue_days, fine_amount)
            VALUES (p_borrow_id, v_overdue_days, v_fine);
            SET p_result = CONCAT('SUCCESS: 还书成功，逾期', v_overdue_days,
                                  '天，罚款', v_fine, '元');
        ELSE
            SET p_result = 'SUCCESS: 还书成功';
        END IF;

        COMMIT;
    END IF;
END //

DELIMITER ;

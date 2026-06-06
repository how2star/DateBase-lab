USE library_db;

DELIMITER //

-- ============================================
-- 计算逾期天数
-- 参数：应还日期, 实际归还日期（NULL 则用当前日期）
-- 返回值：逾期天数（最小为0，即未逾期时返回0）
-- DETERMINISTIC 表示输入相同时输出必然相同，MySQL 可做查询优化
-- ============================================
CREATE FUNCTION fn_calc_overdue_days(
    p_due_date DATE,
    p_return_date DATE
) RETURNS INT
DETERMINISTIC
BEGIN
    DECLARE v_days INT;
    -- 若未归还（return_date 为 NULL），以当前日期计算
    IF p_return_date IS NULL THEN
        SET v_days = DATEDIFF(CURDATE(), p_due_date);
    ELSE
        SET v_days = DATEDIFF(p_return_date, p_due_date);
    END IF;
    RETURN GREATEST(v_days, 0);  -- 确保不返回负数（提前归还不算逾期）
END //

-- ============================================
-- 计算罚款金额
-- 规则：每天 0.5 元
-- ============================================
CREATE FUNCTION fn_calc_fine(
    p_overdue_days INT
) RETURNS DECIMAL(10,2)
DETERMINISTIC
BEGIN
    RETURN p_overdue_days * 0.50;  -- 每逾期1天罚款0.5元
END //

-- ============================================
-- 获取学生当前借阅数量
-- 用于借书前的上限检查（每人最多5本）
-- READS SQL DATA：只读取数据，不修改数据
-- ============================================
CREATE FUNCTION fn_get_borrow_count(
    p_student_id VARCHAR(20)
) RETURNS INT
READS SQL DATA
BEGIN
    DECLARE v_count INT;
    SELECT COUNT(*) INTO v_count
    FROM borrow_record
    WHERE student_id = p_student_id AND status = '借出';  -- 只统计"借出"状态的
    RETURN v_count;
END //

-- ============================================
-- 获取图书可借数量
-- ============================================
CREATE FUNCTION fn_get_available_copies(
    p_book_id INT
) RETURNS INT
READS SQL DATA
BEGIN
    DECLARE v_count INT;
    SELECT available_copies INTO v_count
    FROM book WHERE book_id = p_book_id;
    RETURN v_count;
END //

DELIMITER ;

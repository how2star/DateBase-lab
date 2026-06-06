USE library_db;

DELIMITER //

-- ============================================
-- 触发器1：还书后自动处理预定队列
-- 时机：borrow_record 的 status 从 '借出'/'逾期' 变为 '已还' 时
-- 逻辑：若有人排队预定此书，将排队第一人设为"待取"，库存不放回架上
--      若无人排队，库存已由 sp_return_book 恢复，此处不做额外操作
-- ============================================
CREATE TRIGGER trg_after_return_update
AFTER UPDATE ON borrow_record
FOR EACH ROW
BEGIN
    -- 仅在还书时触发（status 从借出/逾期 → 已还）
    IF NEW.status = '已还' AND OLD.status IN ('借出', '逾期') THEN
        -- 检查是否有排队等待的有效预定（按预定时间排序，最早优先）
        IF EXISTS (SELECT 1 FROM reservation
                   WHERE book_id = NEW.book_id AND status = '有效'
                   ORDER BY reservation_date LIMIT 1) THEN
            -- 找到排队第一人的预定，改为"待取"
            UPDATE reservation SET status = '待取'
            WHERE reservation_id = (
                SELECT MIN(reservation_id) FROM (
                    SELECT reservation_id FROM reservation
                    WHERE book_id = NEW.book_id AND status = '有效'
                ) AS sub
            );
            -- 书不放回架上：扣减库存为排队者预留
            UPDATE book SET available_copies = available_copies - 1
            WHERE book_id = NEW.book_id;
        END IF;
    END IF;
END //

-- ============================================
-- 触发器2：自动标记逾期状态
-- 时机：borrow_record 表更新前（任何 UPDATE 操作）
-- 逻辑：若借阅未归还且已过应还日期，自动将 status 改为"逾期"
-- ============================================
CREATE TRIGGER trg_borrow_status_check
BEFORE UPDATE ON borrow_record
FOR EACH ROW
BEGIN
    IF NEW.return_date IS NULL
       AND NEW.due_date < CURDATE()
       AND NEW.status = '借出' THEN
        SET NEW.status = '逾期';
    END IF;
END //

-- ============================================
-- 触发器3：自动标记过期预定状态
-- 时机：reservation 表更新前
-- 逻辑："有效"过期 → "已过期"
--       "待取"过期 → "已过期" 同时恢复库存（学生超时未取，书回到架上）
-- ============================================
CREATE TRIGGER trg_reservation_expire_check
BEFORE UPDATE ON reservation
FOR EACH ROW
BEGIN
    -- 有效预定过期
    IF NEW.status = '有效' AND NEW.expire_date < CURDATE() THEN
        SET NEW.status = '已过期';
    END IF;
    -- 待取预定过期：恢复库存，书回到架上
    IF NEW.status = '待取' AND NEW.expire_date < CURDATE() THEN
        SET NEW.status = '已过期';
        UPDATE book SET available_copies = available_copies + 1
        WHERE book_id = NEW.book_id;
    END IF;
END //

DELIMITER ;

CREATE DATABASE IF NOT EXISTS library_db
    DEFAULT CHARACTER SET utf8mb4
    DEFAULT COLLATE utf8mb4_unicode_ci;

USE library_db;

-- 学生信息表
CREATE TABLE IF NOT EXISTS student (
    student_id VARCHAR(20) PRIMARY KEY COMMENT '学号',
    name VARCHAR(50) NOT NULL COMMENT '姓名',
    gender ENUM('男', '女') NOT NULL COMMENT '性别',
    major VARCHAR(100) NOT NULL COMMENT '专业',
    phone VARCHAR(20) COMMENT '电话',
    email VARCHAR(100) COMMENT '邮箱',
    password VARCHAR(255) NOT NULL DEFAULT '123456' COMMENT '密码',
    enrollment_year YEAR COMMENT '入学年份',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) COMMENT '学生信息表';

-- 图书管理员表
CREATE TABLE IF NOT EXISTS librarian (
    librarian_id INT AUTO_INCREMENT PRIMARY KEY COMMENT '管理员ID',
    name VARCHAR(50) NOT NULL COMMENT '姓名',
    phone VARCHAR(20) COMMENT '电话',
    email VARCHAR(100) COMMENT '邮箱',
    password VARCHAR(255) NOT NULL DEFAULT '123456' COMMENT '密码',
    role ENUM('admin', 'staff') DEFAULT 'staff' COMMENT '角色',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
) COMMENT '图书管理员表';

-- 图书信息表
CREATE TABLE IF NOT EXISTS book (
    book_id INT AUTO_INCREMENT PRIMARY KEY COMMENT '图书ID',
    isbn VARCHAR(20) UNIQUE COMMENT 'ISBN',
    title VARCHAR(200) NOT NULL COMMENT '书名',
    author VARCHAR(100) NOT NULL COMMENT '作者',
    publisher VARCHAR(100) COMMENT '出版社',
    publish_date DATE COMMENT '出版日期',
    category VARCHAR(50) COMMENT '分类',
    price DECIMAL(10,2) COMMENT '价格',
    total_copies INT NOT NULL DEFAULT 1 COMMENT '总册数',
    available_copies INT NOT NULL DEFAULT 1 COMMENT '可借册数',
    description TEXT COMMENT '简介',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) COMMENT '图书信息表';

-- 借阅记录表
CREATE TABLE IF NOT EXISTS borrow_record (
    borrow_id INT AUTO_INCREMENT PRIMARY KEY COMMENT '借阅ID',
    student_id VARCHAR(20) NOT NULL COMMENT '学号',
    book_id INT NOT NULL COMMENT '图书ID',
    librarian_id INT COMMENT '经办管理员',
    borrow_date DATE NOT NULL COMMENT '借阅日期',
    due_date DATE NOT NULL COMMENT '应还日期',
    return_date DATE COMMENT '实际归还日期',
    status ENUM('借出', '已还', '逾期') DEFAULT '借出' COMMENT '状态',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (student_id) REFERENCES student(student_id) ON DELETE CASCADE,
    FOREIGN KEY (book_id) REFERENCES book(book_id) ON DELETE CASCADE,
    FOREIGN KEY (librarian_id) REFERENCES librarian(librarian_id) ON DELETE SET NULL
) COMMENT '借阅记录表';

-- 预定记录表
CREATE TABLE IF NOT EXISTS reservation (
    reservation_id INT AUTO_INCREMENT PRIMARY KEY COMMENT '预定ID',
    student_id VARCHAR(20) NOT NULL COMMENT '学号',
    book_id INT NOT NULL COMMENT '图书ID',
    reservation_date DATE NOT NULL COMMENT '预定日期',
    expire_date DATE NOT NULL COMMENT '过期日期',
    status ENUM('有效', '待取', '已取', '已过期', '已取消') DEFAULT '有效' COMMENT '状态',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (student_id) REFERENCES student(student_id) ON DELETE CASCADE,
    FOREIGN KEY (book_id) REFERENCES book(book_id) ON DELETE CASCADE
) COMMENT '预定记录表';

-- 违期记录表
CREATE TABLE IF NOT EXISTS overdue_record (
    overdue_id INT AUTO_INCREMENT PRIMARY KEY COMMENT '违期ID',
    borrow_id INT NOT NULL COMMENT '借阅ID',
    overdue_days INT NOT NULL COMMENT '逾期天数',
    fine_amount DECIMAL(10,2) NOT NULL DEFAULT 0.00 COMMENT '罚款金额',
    paid_status ENUM('未缴', '已缴') DEFAULT '未缴' COMMENT '缴费状态',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (borrow_id) REFERENCES borrow_record(borrow_id) ON DELETE CASCADE
) COMMENT '违期记录表';

-- 多媒体文件表
CREATE TABLE IF NOT EXISTS media_file (
    file_id INT AUTO_INCREMENT PRIMARY KEY COMMENT '文件ID',
    file_name VARCHAR(255) NOT NULL COMMENT '原始文件名',
    file_type ENUM('image', 'video', 'document') NOT NULL COMMENT '文件类型',
    file_path VARCHAR(500) NOT NULL COMMENT '存储路径',
    file_size BIGINT COMMENT '文件大小(字节)',
    related_entity ENUM('book', 'student', 'librarian') COMMENT '关联实体',
    related_id VARCHAR(50) COMMENT '关联ID',
    description VARCHAR(255) COMMENT '文件描述',
    upload_time DATETIME DEFAULT CURRENT_TIMESTAMP
) COMMENT '多媒体文件表';

# 图书馆信息管理系统

**数据库系统及应用** 课程设计项目，2026 年春季学期。

基于 B/S 架构的高校图书馆管理系统，采用 Flask + MySQL + Bootstrap 5 技术栈。

## 功能模块

| 模块 | 说明 |
|------|------|
| 用户认证 | 管理员/学生双通道登录，基于 Session 的 RBAC 权限控制 |
| 图书管理 | 图书 CRUD，按书名/作者/ISBN 搜索，分类筛选 |
| 学生管理 | 学生信息管理，借阅历史查询 |
| 借阅管理 | 借书/还书，存储过程事务保护，自动计算逾期罚款（0.5 元/天） |
| 预定管理 | 预定排队（FIFO），还书自动通知，确认领取 |
| 逾期管理 | 违期记录展示，罚款缴纳 |
| 多媒体管理 | 图片/视频/文档上传，按图书分组展示，PDF 在线预览 |
| 学生门户 | 个人信息、借阅/预定/逾期记录、图书浏览、自主预定 |

## 数据库高级特性

- **存储过程**：`sp_borrow_book`（借书+FOR UPDATE 行锁）、`sp_return_book`（还书+自动计算罚款）
- **存储函数**：4 个（逾期天数、罚款金额、借阅计数、可借数量）
- **触发器**：3 个（还书自动排队、借阅自动标逾期、预定自动过期）
- **视图**：4 个（借阅详情 JOIN、图书统计、学生统计、逾期未还）
- **索引**：10 个覆盖高频查询字段
- **事务**：借还书均在存储过程中使用 START TRANSACTION + COMMIT/ROLLBACK

## 技术栈

| 层级 | 技术 |
|------|------|
| 后端框架 | Flask 3.x (Python 3) |
| 前端 | Bootstrap 5.3 + Jinja2 模板引擎 |
| 数据库 | MySQL 8.0 + pymysql |
| 文件存储 | 本地文件系统（static/uploads/） |

## 快速开始

### 环境要求

- Python 3.10+
- MySQL 8.0+
- pip

### 安装

```bash
# 1. 克隆仓库
git clone https://github.com/how2star/DateBase-lab.git
cd DateBase-lab

# 2. 安装依赖
pip install -r requirements.txt

# 3. 修改数据库配置（如需要）
# 编辑 config.py，修改 MYSQL_USER、MYSQL_PASSWORD 等

# 4. 初始化数据库（建库 → 建表 → 导入 SQL 文件 → 插入示例数据）
python init_db.py

# 5. 启动应用
python app.py

# 6. 浏览器访问 http://localhost:5000
```

### 默认账号

| 角色 | 用户名/学号 | 密码 |
|------|-----------|------|
| 系统管理员 | 张管理 | 123456 |
| 普通管理员 | 李助理 | 123456 |
| 学生 | 2024001 ~ 2024005 | 123456 |

### 运行测试

```bash
python -m pytest test_app.py -v
```

## 项目结构

```
DateBase-lab/
├── app.py                   # Flask 主应用（所有路由和业务逻辑）
├── config.py                # 数据库连接、上传目录、密钥配置
├── init_db.py               # 数据库初始化脚本
├── requirements.txt         # Python 依赖
├── test_app.py              # pytest 测试套件（64 个测试用例）
├── sql/
│   ├── schema.sql           # 7 张表的建表语句
│   ├── indexes.sql          # 10 个查询索引
│   ├── views.sql            # 4 个视图
│   ├── functions.sql        # 4 个存储函数
│   ├── procedures.sql       # 2 个存储过程
│   ├── triggers.sql         # 3 个触发器
│   └── sample_data.sql      # 初始示例数据
├── templates/               # Jinja2 模板文件（17 个 HTML 页面）
│   ├── base.html            # 基础模板
│   ├── login.html           # 双通道登录页
│   ├── register.html        # 学生注册页
│   ├── index.html           # 管理员仪表盘
│   ├── books/               # 图书管理
│   ├── students/            # 学生管理
│   ├── borrow/              # 借阅管理
│   ├── reservation/         # 预定管理
│   ├── overdue/             # 逾期管理
│   ├── media/               # 多媒体管理
│   ├── librarian/           # 管理员账号管理
│   ├── student_portal.html  # 学生个人中心
│   ├── student_books.html   # 学生图书浏览
│   └── student_book_detail.html  # 学生图书详情
├── static/
│   ├── css/                 # 样式文件
│   └── uploads/             # 多媒体文件存储
│       ├── images/
│       ├── videos/
│       └── documents/
└── docs/                    # 文档（课程报告等，不入仓库）
```

## 许可

本项目为课程设计作业，仅供学习参考。

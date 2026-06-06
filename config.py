import os

class Config:
    # ==================== 数据库连接配置 ====================
    MYSQL_HOST = 'localhost'   # MySQL 服务器地址
    MYSQL_PORT = 3306          # MySQL 默认端口
    MYSQL_USER = 'root'        # 数据库用户名
    MYSQL_PASSWORD = '123456'  # 数据库密码
    MYSQL_DB = 'library_db'    # 使用的数据库名
    MYSQL_CHARSET = 'utf8mb4'  # 字符集（支持中文和emoji，完整UTF-8）

    # ==================== Flask 配置 ====================
    SECRET_KEY = 'library-secret-key-change-in-production'  # Session 加密密钥
    # 上传文件存储根目录 —— static/uploads/，其下有 images/ videos/ documents/ 三个子目录
    UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'uploads')
    MAX_CONTENT_LENGTH = 50 * 1024 * 1024  # 最大上传文件大小：50MB

    # ==================== 允许上传的文件类型 ====================
    ALLOWED_IMAGE_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'bmp', 'webp'}
    ALLOWED_VIDEO_EXTENSIONS = {'mp4', 'avi', 'mov', 'wmv', 'flv', 'mkv'}
    ALLOWED_DOCUMENT_EXTENSIONS = {'pdf', 'doc', 'docx', 'txt', 'xls', 'xlsx'}

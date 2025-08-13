import pymysql

# 数据库连接配置
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "123456",
    "database": "三江",
    "charset": "utf8mb4",
    "cursorclass": pymysql.cursors.DictCursor
}
# ✅ MySQL Configuration
MYSQL_CONN = {
    "host": "127.0.0.1",
    "port": "3306",
    "user": "root",
    "password": "root",
    "database": "etl_db"
}

# ✅ PostgreSQL Configuration
POSTGRES_CONN = {
    "host": "localhost",
    "port": 5432,
    "user": "your_pg_user",
    "password": "your_pg_password",
    "database": "your_pg_database"
}

# ✅ MongoDB Configuration
MONGO_CONN = {
    "host": "localhost",
    "port": 27017,
    "username": "your_mongo_user",
    "password": "your_mongo_pass",
    "database": "your_mongo_db"
}

# ✅ SQLite Configuration
SQLITE_PATH = "your_sqlite_file.db"

# ✅ File paths
CSV_PATH = "data/input.csv"
EXCEL_PATH = "data/input.xlsx"

# ✅ ODS and DWH
ODS_TABLE_NAME = "ods_table"
DWH_TABLE_NAME = "dwh_table"

# ✅ Logging
LOG_DB_CONN = {
    "host": "localhost",
    "port": 3306,
    "user": "log_user",
    "password": "log_pass",
    "database": "log_db"
}

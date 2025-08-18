import sqlalchemy
from sqlalchemy import create_engine, text

DESTINATION_CONN = "mysql+mysqlconnector://root:root@127.0.0.1:3306"
DATABASE_NAMES = ['etl_db_1', 'etl_db_2', 'etl_db_3']

for db_name in DATABASE_NAMES:
    try:
        engine = create_engine(DESTINATION_CONN)
        conn = engine.connect()
        
        check_db_query = text(f"SELECT SCHEMA_NAME FROM INFORMATION_SCHEMA.SCHEMATA WHERE SCHEMA_NAME = '{db_name}'")
        result = conn.execute(check_db_query).fetchall()
        
        if not result:
            create_db_query = text(f"CREATE DATABASE {db_name}")
            conn.execute(create_db_query)
            print(f"Database {db_name} created successfully.")
        else:
            print(f"Database {db_name} already exists. Skipping creation.")
        
        conn.close()
    
    except Exception as e:
        print(f"Error creating database {db_name}: {str(e)}")
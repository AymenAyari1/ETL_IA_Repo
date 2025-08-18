import sqlalchemy
from sqlalchemy import create_engine
from sqlalchemy.sql import text

DESTINATION_CONN = "mysql+mysqlconnector://root:root@127.0.0.1:3306/"
DATABASE_NAMES = ['etl_db_1', 'etl_db_2']

for db_name in DATABASE_NAMES:
    try:
        engine = create_engine(DESTINATION_CONN, echo=True)
        conn = engine.connect()
        
        check_db_query = text(f"SELECT SCHEMA_NAME FROM INFORMATION_SCHEMA.SCHEMATA WHERE SCHEMA_NAME = '{db_name}'")
        result = conn.execute(check_db_query)
        
        if not result.fetchone():
            create_db_query = text(f"CREATE DATABASE {db_name}")
            conn.execute(create_db_query)
            print(f"Database '{db_name}' created successfully.")
        else:
            print(f"Database '{db_name}' already exists. Skipping creation.")
        
        conn.close()
        
    except Exception as e:
        print(f"Error creating database '{db_name}': {str(e)}")
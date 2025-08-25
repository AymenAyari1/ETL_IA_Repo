import pandas as pd
import numpy as np
import os
import csv
import datetime
import re
from sqlalchemy import create_engine
import sqlalchemy

SOURCE_FILES = ['generated_scripts\\products.csv', 'generated_scripts\\regions.csv', 'generated_scripts\\Sales.csv', 'generated_scripts\\salespersons.csv', 'generated_scripts\\stock.csv', 'generated_scripts\\categories.csv', 'generated_scripts\\clients.csv', 'generated_scripts\\DonnéesFinance.csv', 'generated_scripts\\Imputation_avril.csv', 'generated_scripts\\products.csv', 'generated_scripts\\regions.csv', 'generated_scripts\\Sales.csv', 'generated_scripts\\salespersons.csv', 'generated_scripts\\stock.csv']
DESTINATION_CONN_DETAILS = "mysql+mysqlconnector://root:root@127.0.0.1:3306/etl_db_ods"
LOG_CONN_DETAILS = "mysql+mysqlconnector://root:root@127.0.0.1:3306/etl_db_log"
LOG_TABLE_NAME = "etl_log"

def clean_column_name(col_name):
    col_name = col_name.lower()
    col_name = col_name.replace(' ', '_')
    col_name = re.sub(r'\W+', '', col_name)
    col_name = col_name[:64]
    return col_name

def get_delimiter(file_path):
    with open(file_path, 'rb') as f:
        sample = f.read(2048).decode("utf-8", errors="ignore")
        dialect = csv.Sniffer().sniff(sample, delimiters=[';', ',', '\t', '|'])
        return dialect.delimiter

def load_file(file_path):
    try:
        if file_path.endswith('.csv'):
            delimiter = get_delimiter(file_path)
            encodings = ['utf-8-sig', 'utf-8', 'cp1252', 'latin1', 'iso-8859-1', 'windows-1252']
            for encoding in encodings:
                try:
                    df = pd.read_csv(file_path, delimiter=delimiter, encoding=encoding)
                    break
                except:
                    continue
            else:
                raise Exception(f"Failed to read file: {file_path}")
        elif file_path.endswith('.xlsx'):
            df = pd.read_excel(file_path)
        
        if len(df.columns) == 1:
            df = pd.read_csv(file_path, delimiter=delimiter, encoding=encoding, header=None)
            df.columns = df.iloc[0]
            df = df[1:]
        
        df.columns = [clean_column_name(col) for col in df.columns]
        df['insert_date'] = datetime.datetime.now()
        table_name = os.path.splitext(os.path.basename(file_path))[0].lower()
        
        engine = create_engine(DESTINATION_CONN_DETAILS)
        df.head(0).to_sql(table_name, engine, if_exists='fail')
        
        log_list.append({
            "file_name": os.path.basename(file_path),
            "table_name": table_name,
            "status": "success",
            "number_of_loaded_rows": len(df),
            "database_name": engine.url.database,
            "error_message": None,
            "load_timestamp": datetime.datetime.now()
        })
        
    except Exception as e:
        log_list.append({
            "file_name": os.path.basename(file_path),
            "table_name": None,
            "status": "failure",
            "number_of_loaded_rows": None,
            "database_name": None,
            "error_message": str(e),
            "load_timestamp": datetime.datetime.now()
        })
        print(e)

log_list = []

for file_path in SOURCE_FILES:
    load_file(file_path)

log_df = pd.DataFrame(log_list)
log_engine = create_engine(LOG_CONN_DETAILS)
log_df.to_sql(LOG_TABLE_NAME, log_engine, if_exists='append', index=False)

inspector = sqlalchemy.inspect(log_engine)
table_names = inspector.get_table_names()

for table_name in table_names:
    print(f"Table created: {table_name}")
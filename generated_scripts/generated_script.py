import csv
import pandas as pd
from sqlalchemy import create_engine
from datetime import datetime
import os

SOURCE_FILES = ['generated_scripts\\clients.csv', 'generated_scripts\\regions.csv', 'generated_scripts\\Sales.csv']
DESTINATION_CONN_DETAILS = "mysql+mysqlconnector://root:root@127.0.0.1:3306/etl_ods"
LOG_CONN_DETAILS = "mysql+mysqlconnector://root:root@127.0.0.1:3306/etl_log"
LOG_TABLE_NAME = "etl_log"

destination_engine = create_engine(DESTINATION_CONN_DETAILS)
log_engine = create_engine(LOG_CONN_DETAILS)

log_list = []

for file_path in SOURCE_FILES:
    try:
        with open(file_path, 'rb') as file:
            data = file.read()
            if data.startswith(b'\xef\xbb\xbf'):
                data = data.decode('utf-8-sig')
            dialect = csv.Sniffer().sniff(data)
            for encoding in ['utf-8-sig', 'utf-8', 'cp1252', 'latin1', 'iso-8859-1', 'windows-1252']:
                try:
                    df = pd.read_csv(file_path, encoding=encoding, delimiter=dialect.delimiter, engine='python', on_bad_lines='skip')
                    if len(df.columns) == 1:
                        df = pd.read_csv(file_path, encoding=encoding, delimiter=dialect.delimiter, header=None, engine='python', on_bad_lines='skip')
                        df.columns = df.iloc[0]
                        df = df[1:]
                    df.columns = df.columns.str.lower().str.replace(' ', '_').str.replace('[^\w]', '').str[:64]
                    df = df.add_suffix('_1')
                    df['insert_date'] = datetime.now()
                    table_name = os.path.splitext(os.path.basename(file_path))[0].lower()
                    df.to_sql(table_name, destination_engine, if_exists='replace', index=False)
                    log_list.append({"file_name": file_path, "table_name": table_name, "status": "success", "error_message": None, "load_timestamp": datetime.now()})
                    break
                except Exception as e:
                    print(e)
    except Exception as e:
        log_list.append({"file_name": file_path, "table_name": None, "status": "failure", "error_message": str(e), "load_timestamp": datetime.now()})
        print(e)

log_df = pd.DataFrame(log_list)
log_df.to_sql(LOG_TABLE_NAME, log_engine, if_exists='append', index=False)
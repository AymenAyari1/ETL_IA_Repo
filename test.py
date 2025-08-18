import pandas as pd
from sqlalchemy import create_engine

df = pd.DataFrame({'test_col': [1, 2, 3]})
engine = create_engine("mysql+mysqlconnector://root:root@127.0.0.1:3306/etl_db")
df.to_sql('ods_test_table', con=engine, if_exists='replace', index=False)

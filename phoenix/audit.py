from .db import conn
import pandas as pd
def add_event(event_type,detail):
    c=conn(); c.execute('INSERT INTO audit_events(event_type,detail) VALUES (?,?)',(event_type,detail)); c.commit(); c.close()
def get_events():
    c=conn(); d=pd.read_sql_query('SELECT id,event_type,detail,created_at FROM audit_events ORDER BY id DESC',c); c.close(); return d

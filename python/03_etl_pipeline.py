from pathlib import Path
from datetime import date,timedelta
from decimal import Decimal
import importlib, os, csv, json
clean=importlib.import_module('02_data_cleaning').clean
ROOT=Path(__file__).resolve().parents[1]
def build():
    raw,rows=clean(); tables={}; maps={}
    tables['Staging_Sales']=[(i,*r.values()) for i,r in enumerate(raw,1)]
    def dim(name,fields):
        values=sorted({tuple(r[k] for k in fields) for r in rows}); maps[name]={v:i for i,v in enumerate(values,1)}; tables[name]=[(i,*v) for v,i in maps[name].items()]; return lambda r: maps[name][tuple(r[k] for k in fields)]
    customer=dim('Dim_Customer',['Customer ID','Customer Name','Segment']); assert len({r[1] for r in tables['Dim_Customer']})==len(tables['Dim_Customer'])
    product=dim('Dim_Product',['Product ID','Product Name','Category','Sub-Category'])
    geo=dim('Dim_Geography',['Country','Region','State','City','Postal Code']); mode=dim('Dim_Ship_Mode',['Ship Mode'])
    key=lambda d:int(d.strftime('%Y%m%d'))
    start=min(date.fromisoformat(r['Order Date']) for r in rows); end=max(date.fromisoformat(r['Ship Date']) for r in rows)
    dates=[start+timedelta(days=i) for i in range((end-start).days+1)]
    tables['Dim_Date']=[(key(d),d.isoformat(),d.day,d.month,d.strftime('%B'),(d.month-1)//3+1,d.year,d.strftime('%A')) for d in dates]
    tables['Fact_Sales']=[]
    for r in rows:
        od,sd=map(date.fromisoformat,(r['Order Date'],r['Ship Date']))
        tables['Fact_Sales'].append((int(r['Row ID']),r['Order ID'],key(od),key(sd),customer(r),product(r),geo(r),mode(r),Decimal(r['Sales']),int(r['Quantity']),Decimal(r['Discount']),Decimal(r['Profit']),(sd-od).days))
    return tables

def connect():
    import mysql.connector
    return mysql.connector.connect(host=os.getenv('MYSQL_HOST','127.0.0.1'),port=int(os.getenv('MYSQL_PORT','3306')),user=os.getenv('MYSQL_USER','root'),password=os.environ['MYSQL_PASSWORD'],database='SuperstoreDW')
def load():
    tables=build(); con=connect(); cur=con.cursor()
    try:
        for name in reversed(list(tables)): cur.execute('DELETE FROM '+name)
        for name,rows in tables.items():
            sql='INSERT INTO '+name+' VALUES ('+','.join(['%s']*len(rows[0]))+')'
            for i in range(0,len(rows),500): cur.executemany(sql,rows[i:i+500])
            print(name,len(rows))
        con.commit()
    except Exception: con.rollback(); raise
    finally: cur.close(); con.close()
if __name__=='__main__': load()

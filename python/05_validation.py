import importlib,csv
from decimal import Decimal
from pathlib import Path
etl=importlib.import_module('03_etl_pipeline'); ROOT=etl.ROOT

def validate(t):
    raw=t['Staging_Sales']; facts=t['Fact_Sales']; checks=[]
    def check(name,a,b): checks.append((name,str(a),str(b),'PASS' if a==b else 'FAIL'))
    check('Row count',len(raw),len(facts)); check('Unique fact keys',len(facts),len({r[0] for r in facts}))
    for name,idx in [('Dim_Date',2),('Dim_Date',3),('Dim_Customer',4),('Dim_Product',5),('Dim_Geography',6),('Dim_Ship_Mode',7)]:
        keys={r[0] for r in t[name]}; check(name+' key '+str(idx)+' orphans',0,sum(r[idx] not in keys for r in facts)); check(name+' unique keys',len(t[name]),len(keys))
    for name,src,dst in [('Sales',18,8),('Quantity',19,9),('Profit',21,11)]:
        check(name,sum(Decimal(str(r[src])) for r in raw),sum(Decimal(str(r[dst])) for r in facts))
    check('Null fact cells',0,sum(v is None or v=='' for r in facts for v in r)); check('Negative shipping days',0,sum(r[-1]<0 for r in facts))
    return checks
if __name__=='__main__':
    con=etl.connect(); cur=con.cursor(); tables={}
    for name in etl.build(): cur.execute('SELECT * FROM '+name); tables[name]=cur.fetchall()
    cur.close(); con.close()
    checks=validate(tables)
    with (ROOT/'results/mysql_validation.csv').open('w',newline='') as f:
        w=csv.writer(f); w.writerow(['Test','Expected','Actual','Status']); w.writerows(checks)
    print(*checks,sep='\n'); assert all(r[-1]=='PASS' for r in checks)

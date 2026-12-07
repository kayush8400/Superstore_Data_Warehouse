from pathlib import Path
import sys, os, importlib, re, csv, io, threading
from flask import Flask, jsonify, request, send_from_directory, Response
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'python'))
etl=importlib.import_module('03_etl_pipeline')
app=Flask(__name__,static_folder=None)
lock=threading.Lock()
DIMS=['order_year','order_quarter','order_month','region','state','city','category','subcategory','segment','ship_mode']
MEAS=['sales','profit','quantity']
def query(sql,args=()):
    con=etl.connect()
    try:
        cur=con.cursor(dictionary=True); cur.execute(sql,args); return cur.fetchall()
    finally: con.close()
def records(df): return __import__('json').loads(df.to_json(orient='records'))
def data():
    if request.args.get('source','offline')=='mysql': return pd.DataFrame(query('SELECT * FROM vw_sales_detail'))
    d=pd.read_csv(ROOT/'data/processed/cleaned_superstore.csv',dtype={'Postal Code':str}); d.columns=[x.lower().replace(' ','_').replace('sub-category','subcategory') for x in d.columns]; dates=pd.to_datetime(d.order_date); d['order_year']=dates.dt.year; d['order_quarter']=dates.dt.quarter; d['order_month']=dates.dt.month; return d
@app.errorhandler(Exception)
def error(e): return jsonify(error=str(e)),400
@app.get('/api/dashboard')
def dashboard():
    d=data(); return jsonify(kpis=dict(sales=float(d.sales.sum()),profit=float(d.profit.sum()),orders=int(d.order_id.nunique()),customers=int(d.customer_id.nunique())),annual=records(d.groupby('order_year')[['sales','profit']].sum().reset_index()),regional=records(d.groupby('region')[['sales','profit']].sum().reset_index()))
@app.get('/api/olap')
def olap():
    d=data(); dim=request.args.get('dimension','region'); measure=request.args.get('measure','sales'); op=request.args.get('operation','Aggregation'); year=request.args.get('year',''); region=request.args.get('region','')
    if dim not in DIMS or measure not in MEAS: raise ValueError('Invalid dimension or measure')
    if year: d=d[d.order_year==int(year)]
    if region: d=d[d.region==region]
    hierarchy={'order_year':'order_quarter','order_quarter':'order_month','region':'state','state':'city','category':'subcategory'}
    keys=[dim];
    if op=='Drill-down' and dim in hierarchy: keys.append(hierarchy[dim])
    if op=='Pivot':
        other='category' if dim=='region' else 'region'; out=d.pivot_table(index=dim,columns=other,values=measure,aggfunc='sum',fill_value=0).reset_index()
    else:
        out=d.groupby(keys,dropna=False)[measure].sum().reset_index()
        if op=='Roll-up': out=pd.concat([out,pd.DataFrame([{dim:'Total',measure:d[measure].sum()}])],ignore_index=True)
    return jsonify(rows=records(out))
@app.get('/api/dataset')
def dataset(): return jsonify(rows=records(data().head(100)))
@app.get('/api/warehouse')
def warehouse():
    if request.args.get('source')=='mysql': rows=[dict(table=t,count=query('SELECT COUNT(*) AS n FROM '+t)[0]['n']) for t in etl.build()]
    else: rows=[dict(table=t,count=len(v)) for t,v in etl.build().items()]
    return jsonify(rows=rows)
@app.get('/api/validation')
def validation():
    if request.args.get('source')=='mysql': tables={t:[tuple(r.values()) for r in query('SELECT * FROM '+t)] for t in etl.build()}
    else: tables=etl.build()
    checks=importlib.import_module('05_validation').validate(tables); return jsonify(rows=[dict(test=a,expected=b,actual=c,status=d) for a,b,c,d in checks])
@app.get('/api/business')
def business():
    sql=(ROOT/'sql/04_business_queries.sql').read_text(); parts=re.split(r'(?m)^-- (Q\d+[^\n]*)\n',sql); items=[dict(title=parts[i],sql=parts[i+1].strip().rstrip(';')) for i in range(1,len(parts),2)]
    return jsonify(items=items)
@app.post('/api/business')
def run_business():
    sql=(ROOT/'sql/04_business_queries.sql').read_text(); parts=re.split(r'(?m)^-- (Q\d+[^\n]*)\n',sql); i=int(request.json['index']); return jsonify(rows=query(parts[2*i+2].strip().rstrip(';')))
@app.post('/api/etl')
def load():
    if not lock.acquire(False): return jsonify(error='ETL already running'),409
    try: etl.load(); return jsonify(message='MySQL load committed successfully')
    finally: lock.release()
@app.get('/api/cleaning')
def cleaning(): return jsonify(__import__('json').loads((ROOT/'data/processed/transformation_summary.json').read_text()))
@app.get('/assets/<kind>/<path:name>')
def assets(kind,name):
    if kind not in ['diagrams','visualizations','documentation','results']: return '',404
    return send_from_directory(ROOT/kind,name)
@app.get('/')
def home(): return send_from_directory(ROOT/'frontend/dist','index.html')
@app.get('/<path:name>')
def static(name): return send_from_directory(ROOT/'frontend/dist',name)
if __name__=='__main__': app.run(host='127.0.0.1',port=5000,debug=False)

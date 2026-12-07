import importlib, argparse
import pandas as pd
import matplotlib.pyplot as plt
etl=importlib.import_module('03_etl_pipeline'); ROOT=etl.ROOT

def charts(d):
    d=d.copy(); d['product_label']=d['product_id']+' | '+d['product_name']; d['customer_label']=d['customer_id']+' | '+d['customer_name']; d['order_date']=pd.to_datetime(d.order_date); d['month']=d.order_date.dt.to_period('M').astype(str); d['quarter']=d.order_date.dt.to_period('Q').astype(str); d['year']=d.order_date.dt.year
    specs=[('Annual sales','year','sales','line',None),('Monthly sales','month','sales','line',None),('Quarterly sales and profit','quarter',['sales','profit'],'bar',None),('Regional sales','region','sales','bar',None),('State profitability','state','profit','barh',15),('Category sales','category','sales','bar',None),('Subcategory profitability','subcategory','profit','barh',None),('Top products by sales','product_label','sales','barh',10),('Top customers by sales','customer_label','sales','barh',10),('Shipping mode lines','ship_mode',None,'bar',None),('Segment performance','segment',['sales','profit'],'bar',None)]
    for i,(title,group,measure,kind,n) in enumerate(specs,1):
        s=d.groupby(group).size() if measure is None else d.groupby(group)[measure].sum()
        if n: s=s.nlargest(n)
        if kind=='barh': s=s.sort_values()
        ax=s.plot(kind=kind,figsize=(11,6)); ax.set_title(title); ax.set_ylabel('Source currency units' if kind!='barh' and measure else ('Order lines' if measure is None else group)); ax.set_xlabel('Source currency units' if kind=='barh' else group); plt.tight_layout(); plt.savefig(ROOT/f'visualizations/{i:02d}.png',dpi=180); plt.close(); s.to_csv(ROOT/f'results/analysis/chart_{i:02d}.csv')
    ax=d.plot.scatter(x='discount',y='profit',alpha=.25,figsize=(9,5)); ax.set_title('Discount versus line profit'); plt.tight_layout(); plt.savefig(ROOT/'visualizations/12.png',dpi=180); plt.close()
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--offline',action='store_true'); a=p.parse_args()
    if a.offline: d=pd.read_csv(ROOT/'data/processed/cleaned_superstore.csv'); d.columns=[c.lower().replace(' ','_').replace('sub-category','subcategory') for c in d.columns]
    else:
        con=etl.connect(); cur=con.cursor(); cur.execute('SELECT * FROM vw_sales_detail'); d=pd.DataFrame(cur.fetchall(),columns=cur.column_names); cur.close(); con.close(); d[['sales','profit','discount']]=d[['sales','profit','discount']].astype(float)
    charts(d)

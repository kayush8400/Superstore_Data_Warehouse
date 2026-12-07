import importlib,re,csv
etl=importlib.import_module('03_etl_pipeline'); root=etl.ROOT
con=etl.connect(); cur=con.cursor(); out=root/'results/mysql_queries'; out.mkdir(exist_ok=True)
try:
    for file in sorted((root/'sql').glob('0[345]*.sql')):
        sql=re.sub(r'(?m)^--.*$','',file.read_text())
        for i,q in enumerate(filter(str.strip,sql.split(';')),1):
            cur.execute(q)
            if cur.description:
                with (out/f'{file.stem}_{i:02d}.csv').open('w',newline='',encoding='utf8') as f:
                    w=csv.writer(f); w.writerow(cur.column_names); w.writerows(cur.fetchall())
finally: cur.close(); con.close()

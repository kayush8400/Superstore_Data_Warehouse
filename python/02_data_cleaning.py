from pathlib import Path
from source_io import read_source, FIELDS
from datetime import datetime
from decimal import Decimal
import csv, json
ROOT=Path(__file__).resolve().parents[1]
def clean():
    raw,*_=read_source(ROOT/'data/raw/Superstore.csv',None)
    rows=[]; changes=0; postal=0
    for r in raw:
        t={k:v.strip() for k,v in r.items()}; changes+=sum(t[k]!=r[k] for k in t)
        for k in ('Order Date','Ship Date'): t[k]=datetime.strptime(t[k],'%m/%d/%Y').date().isoformat()
        p=t['Postal Code']; t['Postal Code']=p.zfill(5) if t['Country']=='United States' else p; postal+=p!=t['Postal Code']
        for k in ('Sales','Profit','Discount'): t[k]=str(Decimal(t[k]).quantize(Decimal('.0001')))
        assert all(t.values()) and t['Ship Date']>=t['Order Date']
        rows.append(t)
    assert len({r['Row ID'] for r in rows})==len(rows)
    out=ROOT/'data/processed'; out.mkdir(parents=True,exist_ok=True)
    with (out/'cleaned_superstore.csv').open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=list(FIELDS)); w.writeheader(); w.writerows(rows)
    (out/'transformation_summary.json').write_text(json.dumps(dict(rows=len(rows),trimmed_cells=changes,postal_codes_padded=postal,removed_rows=0),indent=2))
    return raw,rows
if __name__=='__main__': clean()

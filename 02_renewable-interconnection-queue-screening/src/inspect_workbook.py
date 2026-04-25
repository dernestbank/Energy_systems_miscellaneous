from pathlib import Path
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
p=ROOT/'data'/'raw'/'lbnl_ix_queue_data_file_thru2025.xlsx'
out=ROOT/'artifacts'; out.mkdir(exist_ok=True)
for sheet,name in [('03. Complete Queue Data','queue_head.txt'),('04. Data Codebook','codebook_head.txt')]:
    d=pd.read_excel(p,sheet_name=sheet,header=None,nrows=30)
    (out/name).write_text(d.to_csv(index=True,header=False),encoding='utf-8')
    print(sheet,d.shape)

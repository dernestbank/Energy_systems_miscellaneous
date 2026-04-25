from pathlib import Path
from urllib.request import urlopen, Request
import hashlib, zipfile, os
ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/'data'/'raw'; RAW.mkdir(parents=True,exist_ok=True)
url='https://eta-publications.lbl.gov/sites/default/files/2026-05/lbnl_ix_queue_data_file_thru2025.xlsx'
tmp=RAW/'lbnl_ix_queue_data_file_thru2025.xlsx.part'
out=RAW/'lbnl_ix_queue_data_file_thru2025.xlsx'
req=Request(url,headers={'User-Agent':'Mozilla/5.0 energy-systems-research'})
with urlopen(req,timeout=180) as r, tmp.open('wb') as f:
    total=0
    while True:
        chunk=r.read(1024*1024)
        if not chunk: break
        f.write(chunk); total+=len(chunk)
        print('downloaded',total,flush=True)
with zipfile.ZipFile(tmp) as z:
    bad=z.testzip()
    if bad is not None: raise RuntimeError(f'corrupt member: {bad}')
data=tmp.read_bytes()
print('ZIP_VALID members',len(zipfile.ZipFile(tmp).namelist()))
print('bytes',len(data),'sha256',hashlib.sha256(data).hexdigest())
os.replace(tmp,out)
print('saved',out)

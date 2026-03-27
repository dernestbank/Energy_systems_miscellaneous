from pathlib import Path
from urllib.request import urlopen, Request
from urllib.parse import urljoin
import re, zipfile, io, hashlib, csv

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'data' / 'raw'
YEAR_DIR = RAW / 'nyiso_2025_daily'
YEAR_DIR.mkdir(parents=True, exist_ok=True)
UA = {'User-Agent': 'Mozilla/5.0 energy-systems-research'}

def fetch(url: str) -> bytes:
    with urlopen(Request(url, headers=UA), timeout=180) as r:
        return r.read()

def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

index_url='https://mis.nyiso.com/public/P-2Alist.htm'
html=fetch(index_url).decode('utf-8', errors='ignore')
hrefs=re.findall(r'href=["\']([^"\']+)["\']',html,flags=re.I)
manifest=[]
extracted=0
for month in range(1,13):
    token=f'2025{month:02d}'
    cands=[h for h in hrefs if token in h and ('zip' in h.lower() or '_csv' in h.lower())]
    if not cands:
        raise RuntimeError(f'NYISO archive link missing for {token}')
    url=urljoin(index_url,cands[0])
    data=fetch(url)
    zpath=RAW/f'nyiso_damlbmp_zone_{token}_archive.zip'
    zpath.write_bytes(data)
    manifest.append(['NYISO DAM zonal archive',str(zpath.relative_to(ROOT)),sha(data),url])
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        names=[n for n in z.namelist() if n.lower().endswith('.csv') and token in n]
        for n in names:
            (YEAR_DIR/Path(n).name).write_bytes(z.read(n)); extracted+=1
    print(token,'files',len(names),'bytes',len(data),'sha256',sha(data))

# NASA POWER UTC hourly resource for full 2025, avoiding DST ambiguity in source timestamps.
nasa_url=(
 'https://power.larc.nasa.gov/api/temporal/hourly/point'
 '?parameters=ALLSKY_SFC_SW_DWN'
 '&community=RE'
 '&longitude=-73.75'
 '&latitude=42.65'
 '&start=20250101'
 '&end=20251231'
 '&format=CSV'
 '&time-standard=UTC'
)
nasa=fetch(nasa_url)
npath=RAW/'nasa_power_albany_2025_utc.csv'
npath.write_bytes(nasa)
manifest.append(['NASA POWER hourly irradiance',str(npath.relative_to(ROOT)),sha(nasa),nasa_url])

mpath=ROOT/'data'/'raw_manifest_2025.csv'
with mpath.open('w',newline='',encoding='utf-8') as f:
    w=csv.writer(f); w.writerow(['dataset','file','sha256','source_url']); w.writerows(manifest)
print('TOTAL_NYISO_DAILY_FILES',extracted)
print('NASA_BYTES',len(nasa),'NASA_SHA256',sha(nasa))
print('MANIFEST',mpath)

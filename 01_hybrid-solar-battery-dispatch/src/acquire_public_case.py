from pathlib import Path
from urllib.request import urlopen, Request
from urllib.parse import urljoin
import re, zipfile, io, hashlib, csv

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'data' / 'raw'
RAW.mkdir(parents=True, exist_ok=True)
UA = {'User-Agent': 'Mozilla/5.0 energy-systems-research'}

def fetch(url: str) -> bytes:
    with urlopen(Request(url, headers=UA), timeout=120) as r:
        return r.read()

def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

# NYISO: resolve August 2025 archive URL from official index, save archive, extract all daily zonal CSVs.
index_url = 'https://mis.nyiso.com/public/P-2Alist.htm'
html = fetch(index_url).decode('utf-8', errors='ignore')
hrefs = re.findall(r'href=["\']([^"\']+)["\']', html, flags=re.I)
candidates = [h for h in hrefs if '202508' in h and ('zip' in h.lower() or 'csv' in h.lower())]
if not candidates:
    raise RuntimeError('No August-2025 NYISO archive link found in official P-2A index')
archive_url = urljoin(index_url, candidates[0])
archive_data = fetch(archive_url)
archive_path = RAW / 'nyiso_damlbmp_zone_202508_archive.zip'
archive_path.write_bytes(archive_data)
print('NYISO_ARCHIVE', archive_path.name, len(archive_data), sha(archive_data), archive_url)

nyiso_dir = RAW / 'nyiso_202508_daily'
nyiso_dir.mkdir(exist_ok=True)
with zipfile.ZipFile(io.BytesIO(archive_data)) as z:
    daily = sorted(n for n in z.namelist() if n.lower().endswith('.csv') and '202508' in n)
    if len(daily) < 28:
        raise RuntimeError(f'Unexpected NYISO daily file count: {len(daily)}')
    for name in daily:
        (nyiso_dir / Path(name).name).write_bytes(z.read(name))
print('NYISO_DAILY_COUNT', len(daily))

# NASA POWER: entire aligned August 2025 month for Albany/Capital Region.
nasa_url = (
    'https://power.larc.nasa.gov/api/temporal/hourly/point'
    '?parameters=ALLSKY_SFC_SW_DWN'
    '&community=RE'
    '&longitude=-73.75'
    '&latitude=42.65'
    '&start=20250801'
    '&end=20250831'
    '&format=CSV'
    '&time-standard=LST'
)
nasa_data = fetch(nasa_url)
nasa_path = RAW / 'nasa_power_albany_202508.csv'
nasa_path.write_bytes(nasa_data)
print('NASA_MONTH', nasa_path.name, len(nasa_data), sha(nasa_data), nasa_url)

# Manifest makes provenance immutable and reviewable.
manifest = ROOT / 'data' / 'raw_manifest.csv'
rows = [
    ['dataset','file','sha256','source_url'],
    ['NYISO DAM zonal archive',str(archive_path.relative_to(ROOT)),sha(archive_data),archive_url],
    ['NASA POWER hourly irradiance',str(nasa_path.relative_to(ROOT)),sha(nasa_data),nasa_url],
]
with manifest.open('w', newline='', encoding='utf-8') as f:
    csv.writer(f).writerows(rows)
print('MANIFEST', manifest)

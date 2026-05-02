from pathlib import Path
import sys,pandas as pd
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from queue_analysis import load_queue

df=load_queue()
dup=df[df['unique_id'].duplicated(keep=False)].sort_values('unique_id')
print('DUP_ROWS',len(dup),'DUP_KEYS',dup['unique_id'].nunique())
print(dup[['unique_id','q_status','q_date','state','type_clean','total_mw','project_type']].head(80).to_string(index=False))
print('\nDUP_IDENTICAL_FULL_ROWS',int(dup.duplicated(keep=False).sum()))
print('\nACTIVE_STATUS_COUNTS')
print(df['q_status'].value_counts(dropna=False).to_string())

# Read Berkeley Lab's own sample-by-region summary with raw rows for exact active headline definition.
p=ROOT/'data'/'raw'/'lbnl_ix_queue_data_file_thru2025.xlsx'
s=pd.read_excel(p,sheet_name='02. Data Sample by Region',header=None)
print('\nSHEET02')
print(s.head(20).to_string(index=False,header=False))

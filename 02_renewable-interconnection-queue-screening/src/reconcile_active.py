from pathlib import Path
import sys,pandas as pd
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/'src'))
from queue_analysis import load_queue

df=load_queue(); a=df[df.q_status=='active'].copy()
print('raw active',len(a))
print('positive total_mw',int((a.total_mw>0).sum()))
print('zero total_mw',int((a.total_mw==0).sum()))
print('\nproject_type counts\n',a.project_type.value_counts(dropna=False).to_string())
print('\nzero capacity by project_type\n',a[a.total_mw==0].project_type.value_counts(dropna=False).to_string())
print('\ncounts positive MW by region')
print(a[a.total_mw>0].groupby('region').size().to_string())
print('\nraw counts by region')
print(a.groupby('region').size().to_string())
print('\nnon-generation active examples')
print(a[a.project_type!='Generation'][['q_id','region','project_type','type_clean','total_mw','q_status']].head(50).to_string(index=False))

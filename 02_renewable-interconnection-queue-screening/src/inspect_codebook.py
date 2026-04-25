from pathlib import Path
import pandas as pd
p=Path(__file__).resolve().parents[1]/'data'/'raw'/'lbnl_ix_queue_data_file_thru2025.xlsx'
for sheet in ['04. Data Codebook','02. Data Sample by Region']:
    df=pd.read_excel(p,sheet_name=sheet,header=None)
    print('\n###',sheet,'shape',df.shape)
    print(df.head(80).to_string(index=True,header=False))

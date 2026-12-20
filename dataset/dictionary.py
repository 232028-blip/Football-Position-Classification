"""Regenerate the field inventory from the source CSV and deployed model schemas."""
import ast,csv,sys
from pathlib import Path
import pandas as pd
root=Path(__file__).resolve().parent
ml=root.parent/'ml-service'
sys.path.insert(0,str(ml))
from backend.schema import CURRENT
tree=ast.parse((ml/'football_position_classification.py').read_text())
position=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and getattr(n.targets[0],'id','')=='FEATURES')
data=pd.read_csv(root/'FIFA_Male_Players_2015_2023.csv',low_memory=False)
with (root/'dictionary.csv').open('w',newline='') as output:
    writer=csv.writer(output)
    writer.writerow(['column','description','inferred_type','missing','position_input','forecast_current_input'])
    for i,name in enumerate(data):
        label=name.replace('_',' ')
        if 82<=i<=108: label='Game position rating at '+name.upper()+' (may include modifier)'
        if name in ('fifa_version','fifa_update','fifa_update_date','player_id','player_positions','overall'):
            label={'fifa_version':'Edition number, 15 through 23','fifa_update':'Update sequence within edition','fifa_update_date':'Snapshot date used for deduplication','player_id':'Cross-edition player key','player_positions':'First listed role defines the position group','overall':'Current rating and source of adjacent-edition targets'}[name]
        writer.writerow([name,label,str(data[name].dtype),data[name].isna().sum(),name in position,name in CURRENT])

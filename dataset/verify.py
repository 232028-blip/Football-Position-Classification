import csv, hashlib
from pathlib import Path
p=Path(__file__).with_name('FIFA_Male_Players_2015_2023.csv')
digest=hashlib.sha256(p.read_bytes()).hexdigest()
assert digest=='13389f463935d257e92811eebbd50405df1a982aa45233a63d1ce075daca133e'
with p.open(encoding='utf-8-sig',newline='') as stream:
    rows=csv.reader(stream)
    names=next(rows)
    count=sum(1 for _ in rows)
    print(count,len(names),digest)
    assert (count,len(names))==(161583,110)

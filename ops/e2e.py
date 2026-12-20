"""Run against the public-facing nginx endpoint only."""
import json, os, secrets, urllib.request as http
from http.cookiejar import CookieJar
from urllib.error import HTTPError
from pathlib import Path
base = os.getenv('APP_ORIGIN','http://localhost:4200')
client = http.build_opener(http.HTTPCookieProcessor(CookieJar()))
def call(path,data=None,status=200,origin=base):
    payload = json.dumps(data).encode() if data is not None else None
    request = http.Request(base+'/api/'+path,payload,{'Content-Type':'application/json','Origin':origin})
    try:
        response = client.open(request,timeout=65)
    except HTTPError as error:
        response = error
    with response:
        assert response.status == status,(path,response.status,status)
        if origin == base:
            assert response.headers.get('Access-Control-Allow-Origin') == base
        print(path,status)
        return json.load(response)
assert b'app-root' in client.open(base,timeout=15).read()
assert call('health')['model']['features']==41
call('results',status=401)
call('health',status=403,origin='https://invalid.example')
def account():
    user=dict(name='test_'+secrets.token_hex(5),password=secrets.token_urlsafe(16))
    call('register',user,201)
    call('register',user,409)
    call('login',dict(user,password='incorrect-password'),401)
    assert call('login',user)['name']==user['name']
account()
call('predict',{},400)
prediction=call('predict',json.loads(Path('frontend/public/sample-player.json').read_text()))
assert prediction['prediction'] in prediction['classes']
player=call('forecast/players?edition=22')[0]
detail=call(f"forecast/players/{player['id']}/22")
assert detail['player']['id']==player['id'] and detail['next_edition']==23
assert detail['prediction'] in ('Fall','Similar','Rise','No record') and detail['explanation']['most']
assert [r['id'] for r in call('results')['items']]==[detail['result_id'],prediction['result_id']]
observed=set()
for snapshot in call('forecast/players?edition=22'):
    row=call(f"forecast/players/{snapshot['id']}/22")
    observed.add(row['prediction'])
    assert 0<=row['record_probability']<=1
    assert len(row['explanation']['most'])==3
    if row['prediction']!='No record':
        assert abs(sum(row['probabilities'].values())-1)<0.00001
assert observed=={'No record','Fall','Similar','Rise'},observed
print('All four forecast outcomes verified')
call('logout',{})
call('results',status=401)
account()
assert not call('results')['items']
print('Full API flow passed')

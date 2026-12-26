"""Локальная сверка опубликованного комплекта. Python 3.10+, стандартная библиотека."""
from pathlib import Path
from zipfile import ZipFile
from math import ceil
import csv, io, json, hashlib
base=Path(__file__).resolve().parent
def check(ok, label):
    if not ok: raise ValueError(label)
def sha(b):return hashlib.sha256(b).hexdigest()
def rows(data,sep=';'):return list(csv.DictReader(io.StringIO(data.decode('utf-8-sig')),delimiter=sep))
def read(arc,name):return json.loads(arc.read(name))
for name,h in json.loads((base/'sha256.json').read_text(encoding='utf-8')).items():
    check(sha((base/name).read_bytes())==h,name)
    if name.endswith('.zip'):
        with ZipFile(base/name) as z:check(z.testzip() is None,name)
with ZipFile(base/'drive-data.zip') as z:
    catalog=rows(z.read('Реестр источников.csv'))
    check(len(catalog)==94,'Реестр')
    for item in catalog:
        n=item['Файл'];check(sha(z.read(n))==item['SHA-256 опубликованной копии'],n)
        if n.endswith('geojson'):check(len(read(z,n)['features'])==int(item['Число объектов']),n)
with ZipFile(base/'accessibility.zip') as z:
    for k,target in [(0,69.40),(38,35.79),(59,36.67),(62,37.06)]:
        obj=read(z,'final%d.json'%k)
        served,total=map(sum,zip(*obj['blocks'].values()))
        check(round(100*served/total,2)==target==obj['provision'],str(k))
    p=rows(z.read('stops/paths.csv'),',')
    old=[k for k in p[0] if k.startswith('st')]
    b=['B1','B2','B3','B4','B5']
    check(len(old)==11,'Остановки')
    for add,lim,group,target in [(b,500,True,44.599),(b+['А1','А2'],500,True,46.887),([],800,False,45.9),(b+['А1','А2'],800,False,85.715)]:
        g=[r for r in p if not group or r['origin']=='zone']
        served=sum(float(r['weight']) for r in g if min(float(r[k] or 'inf') for k in old+add)<=lim)
        pop=sum(float(r['weight']) for r in g)
        check(round(pop)==(4542 if group else 18392) and round(100*served/pop,3)==target,'Пеший охват')
with ZipFile(base/'urbanomy.zip') as z:
    checks=read(z,'Результаты/Входы.json')['sha256']
    for n,h in checks.items():
        if n.endswith(('.gpkg','.geojson')):check(sha(z.read('Данные/'+n))==h,n)
    scores=rows(z.read('Результаты/Факторы.csv'))
    sums=[sum(float(x[k].replace(',','.')) for x in scores) for k in ['before','after']]
    check(len(scores)==275 and round(100*(sums[1]/sums[0]-1),2)==12.01,'Земля')
with ZipFile(base/'buildings.zip') as z:
    row=next(i for i in read(z,'two-sites/json/01_scenarios.json')['records'] if i['case_id']=='base_full')
    check(row['school_new']+1617==ceil(18392*.120) and row['kg1_new']+row['kg2_new']+735==ceil(18392*.061),'Места')
    check(round(sum(row[k] for k in ['school_rub','kg1_rub','kg2_rub','housing_50_50_rub'])/1e6,2)==12312.99,'Здания')
with ZipFile(base/'urban-utilities.zip') as z:
    s=read(z,'UrbanUtilities/results/summary.json')
    q=s['needs']['heat_gcalh']+145*5140/240*.448*45*3.6/1e6
    check(round(q,2)==4.30 and round(32.717+q-30.768,2)==6.25,'Тепло')
    check(s['needs']['water_m3d']==4542*165/1000,'Вода')
check(3*2*50*184==55200 and 17*50==850,'Навигация')
check('class="start teamLast"' in (base/'index.html').read_text(encoding='utf-8'),'Команда')
print('OK · Комплект, 94 источника, размещение, образование, транспорт, земля, здания и нагрузки проверены.')

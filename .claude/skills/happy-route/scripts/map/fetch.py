"""Overture Maps 에서 한국 자료를 받는다.  python3 fetch.py <판 이름|list> [자료 이름 ...]"""
import sys,os,time,subprocess
if os.path.exists('/root/.ccr/ca-bundle.crt'):os.environ.setdefault('AWS_CA_BUNDLE','/root/.ccr/ca-bundle.crt')
from common import *
import pyarrow as pa,pyarrow.parquet as pq,pyarrow.compute as pc,pyarrow.dataset as ds
from pyarrow import fs
fs.initialize_s3(fs.S3LogLevel.Off)
s3=fs.S3FileSystem(anonymous=True,region='us-west-2',connect_timeout=30,request_timeout=120)
ROOT='overturemaps-us-west-2/release/'
f=ds.field;X0,X1,Y0,Y1=[f('bbox',k) for k in('xmin','xmax','ymin','ymax')]
IN=(X0>125.8)&(X1<131.0)&(Y0>33.0)&(Y1<38.7)          # 완전히 안에 든 것
WIDE=(X0<131)&(X1>124.5)&(Y0<38.7)&(Y1>33)             # 걸친 것까지 (물·산)
isin=lambda k,v:f(k).isin(v);ROAD=f('subtype')=='road';NAMED=f('names','primary').is_valid()
MINOR=['residential','unclassified','living_street','service','unknown']
SEG='theme=transportation/type=segment/';BASE='theme=base/type='
J={
 'seg':(SEG,['id','geometry','class','subclass','connectors','road_flags','access_restrictions','speed_limits','names','routes','level_rules'],IN&ROAD&isin('class',['motorway','trunk','primary','secondary','tertiary'])),
 'turn':(SEG,['id','prohibited_transitions'],WIDE&ROAD&f('prohibited_transitions').is_valid()),
 'st':(SEG,['geometry','class','names'],IN&ROAD&isin('class',['residential','unclassified','living_street','service','secondary','tertiary','primary'])&NAMED),
 'div':('theme=divisions/type=division/',['id','country','region','subtype','names','geometry'],IN&(f('country')=='KR')),
 'area':('theme=divisions/type=division_area/',['id','country','subtype','class','names','geometry'],(X1>124)&(X0<132)&(Y1>33)&(Y0<39)&(f('country')=='KR')&isin('subtype',['region','county'])),
 'pl':('theme=places/type=place/',['id','names','basic_category','confidence','addresses','geometry'],IN),
 'lu':(BASE+'land_use/',['geometry','class','names'],IN&NAMED),
 'inf':(BASE+'infrastructure/',['geometry','class','subtype','names'],IN&NAMED),
 'infw':(BASE+'infrastructure/',['names','subtype','class','bbox'],(X0>124.5)&(X1<131)&(Y0>33)&(Y1<38.7)&NAMED),
 'water':(BASE+'water/',['id','names','subtype','class','geometry','bbox'],WIDE&isin('subtype',['river','lake','reservoir','canal','water'])),
 'land':(BASE+'land/',['id','names','subtype','class','geometry','bbox','elevation'],WIDE&isin('subtype',['physical','land'])&isin('class',['peak','volcano','mountain_range','ridge'])),
 'forest':(BASE+'land_cover/',['id','cartography','geometry','bbox'],(X0<131)&(X1>125.5)&(Y0<38.6)&(Y1>33)&(f('subtype')=='forest')&(f('cartography','min_zoom')>=8)&(f('cartography','max_zoom')<=15)),
}
for k,(a,b) in enumerate([(125.8,127.05),(127.05,127.7),(127.7,128.7),(128.7,131)]):
    J[f'mn{k}']=(SEG,['geometry','class','subclass'],(X0>=a)&(X0<b)&(Y0>33)&(Y1<38.7)&isin('class',MINOR))
rel=[x.base_name for x in s3.get_file_info(fs.FileSelector(ROOT))]
if len(sys.argv)<2 or sys.argv[1]=='list':print('받을 수 있는 판:',*rel);sys.exit()
r=sys.argv[1];assert r in rel,(r,'없는 판. 받을 수 있는 판:',rel)
todo=sys.argv[2:]
if len(todo)==1:
    n=todo[0];path,cols,flt=J[n];t=time.time()
    T=ds.dataset(ROOT+r+'/'+path,filesystem=s3,format='parquet').to_table(columns=cols,filter=flt)
    assert T.num_rows,n+' 자료가 비었다. 항목 이름이나 조건이 바뀌었는지 확인할 것'
    pq.write_table(T,n+'.parquet');print(n,T.num_rows,'개',round(time.time()-t),'초',flush=True)
else:                                                     # 셋씩 나눠 따로 받는다 (기억 공간을 자료마다 비우려고)
    todo=todo or list(J);bad=[]
    while todo:
        P=[(n,subprocess.Popen([sys.executable,__file__,r,n])) for n in todo[:3]];todo=todo[3:]
        bad+=[n for n,p in P if p.wait()]
    open('release.txt','w').write(r)
    if bad:sys.exit('실패: '+' '.join(bad)+'  → 이 이름만 다시 받을 것')

"""만든 결과(OUT)를 저장소의 지금 파일과 비교한다. 이상하면 1 로 끝난다.  --apply 를 붙이면 통과했을 때만 저장소에 복사."""
import sys,shutil,glob
from common import *
F=['roads.json','places.json','streets.json','signs.json','terrain.json'];bad=[]
N={f:jload(out_path(f)) for f in F};O={f:jload(os.path.join(REPO,f)) for f in F}
def cnt(f,d):
    if f=='roads.json':return dict(도로=d['ne'],교차점=d['nn'],터널=len(d['tun']),터널1km이상=sum(t[1]>=1000 for t in d['tun']),안전지점자료=len(d.get('anc','')),회전금지자료=len(d.get('turn','')),시군구=len(d['cty']))
    return {'개수':len(d)} if isinstance(d,list) else {k:len(v) for k,v in d.items()}
for f in F:
    same=N[f]==O[f];a,b=cnt(f,O[f]),cnt(f,N[f]);print(f,'똑같음' if same else '')
    if not same:
        for k in a:
            r=(b.get(k,0)-a[k])/max(a[k],1)*100;print(f'   {k}: {a[k]} → {b.get(k,0)} ({r:+.1f}%)')
            if abs(r)>10:bad.append(f'{f} {k} {r:+.0f}%')
o,n=O['roads.json']['tun'],N['roads.json']['tun']
# 번호가 같은데 다른 곳이면 사용자가 정해 둔 '지나도 됨'이 엉뚱한 터널로 옮겨 간다
mv=[(i+1,a[:4],b[:4]) for i,(a,b) in enumerate(zip(o,n)) if abs(a[2]-b[2])>.02 or abs(a[3]-b[3])>.02]
stop=bool(mv) or len(n)<len(o)
if stop:bad.append(f'터널 번호가 어긋남 {len(mv)}개 {mv[:3]}')
nn=[t[:4] for t in n if t[1]>=2000 and not re.search('터널|지하|굴',t[0] or '')];print('제 이름이 없는(도로 이름으로 나오는) 2km 이상 터널:',len(nn),'개')
if N['roads.json']['cty']!=O['roads.json']['cty']:print('시·군·구 이름이 바뀜:',set(N['roads.json']['cty'])^set(O['roads.json']['cty']))
g=lambda p:{os.path.basename(x):os.path.getsize(x) for x in glob.glob(p+'/d/*.bin')};a,b=g(REPO),g(OUT)
df=[k for k in b if k in a and open(f'{OUT}/d/{k}','rb').read()!=open(f'{REPO}/d/{k}','rb').read()]
print('상세 지도 칸',len(a),'→',len(b),'| 내용이 달라진 칸',len(df),f'| {sum(a.values())/1e6:.1f} → {sum(b.values())/1e6:.1f}MB')
if abs(len(b)-len(a))>60:bad.append('상세 지도 칸 수가 크게 달라짐')
print('roads.json',round(os.path.getsize(out_path('roads.json'))/1e6,1),'MB')
if bad:print('\n확인 필요:');[print(' -',x) for x in bad]
if '--apply' in sys.argv:
    if stop:sys.exit('복사하지 않음. 터널 번호가 어긋난 채로는 --force 로도 복사하지 않는다. ids 단계부터 다시 만들 것')
    if bad and '--force' not in sys.argv:sys.exit('복사하지 않음. 원인을 확인하고 괜찮으면 --apply --force')
    for f in F:shutil.copy(out_path(f),os.path.join(REPO,f))
    for x in glob.glob(REPO+'/d/*.bin'):os.remove(x)
    for x in glob.glob(OUT+'/d/*.bin'):shutil.copy(x,REPO+'/d/')
    print('저장소에 복사함. README 와 index.html 의 자료 판 표시도 고칠 것')
sys.exit(1 if bad and '--apply' not in sys.argv else 0)

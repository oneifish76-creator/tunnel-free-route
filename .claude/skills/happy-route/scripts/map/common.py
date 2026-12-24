"""경로 설정과 공통 함수. 모든 단계는 WORK 폴더에서 원자료를 읽고 OUT 폴더에 결과를 쓴다."""
import os,re,sys,json
HERE=os.path.dirname(os.path.abspath(__file__))
REPO=os.environ.get('HR_REPO') or os.path.abspath(os.path.join(HERE,*['..']*5))
WORK=os.environ.get('HR_WORK') or os.path.expanduser('~/happy-route-work')
OUT=os.environ.get('HR_OUT') or os.path.join(WORK,'out')
sys.path.insert(0,HERE);os.makedirs(os.path.join(OUT,'d'),exist_ok=True)
os.chdir(WORK)   # 아래 단계의 parquet·pkl 이름은 모두 WORK 기준
out_path=lambda f:os.path.join(OUT,f)
jload=lambda f:json.load(open(f))
def jdump(d,f):
    s=json.dumps(d,ensure_ascii=False,separators=(',',':'));open(f,'w').write(s);return len(s.encode())
def ldump(L,f):
    """places·streets 는 한 줄에 하나씩 써서 git 변경 내역을 작게 한다."""
    open(f,'w').write('[\n'+',\n'.join(json.dumps(o,ensure_ascii=False,separators=(',',':')) for o in L)+'\n]')
class Buf:
    """가변 길이 정수 꾸러미. worker.js·index.html 의 풀기 코드와 짝이다."""
    def __init__(s):s.b=bytearray()
    def u(s,v):
        while v>127:s.b.append(v&127|128);v>>=7
        s.b.append(v)
    def z(s,v):s.u(v<<1 if v>=0 else (-v<<1)-1)
    def out(s):
        import base64;return base64.b64encode(bytes(s.b)).decode()
q5=lambda p:(round(p[0]*1e5),round(p[1]*1e5))

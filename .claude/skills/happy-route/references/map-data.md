# 지도 자료 갱신

원자료는 Overture Maps(도로는 OpenStreetMap)이고 매달 새 판이 나온다. 2~3개월에 한 번, 또는 새로 뚫린 도로·터널 제보가 있을 때 바꾼다. Overture 는 최근 두 판 정도만 남겨 두므로 옛 판으로 되돌리려면 git 기록의 파일을 쓴다.

## 순서

필요한 것: Python 3, `pip install pyarrow pandas shapely scipy numpy`, 기억 공간 8GB 이상, 디스크 3GB, `*.amazonaws.com` 접속.

작업 폴더는 저장소 밖(기본 `~/happy-route-work`, `HR_WORK` 로 바꿈)이다. 원자료 700MB 가 저장소에 들어가지 않게 하려는 것이다.

```bash
python3 .claude/skills/happy-route/scripts/map/fetch.py list
```
```bash
python3 .claude/skills/happy-route/scripts/map/fetch.py 2026-12-16.0
```
```bash
bash .claude/skills/happy-route/scripts/map/build.sh
```
```bash
python3 .claude/skills/happy-route/scripts/map/compare.py
```

받기는 1분, 만들기는 7분쯤 걸린다(4코어 기준). 중간에 멈추면 `build.sh <단계 이름>` 으로 이어서 한다.

`compare.py` 가 알리는 것을 읽고 나서 `--apply` 를 붙여 저장소에 복사한다. 그다음:

1. `README.md` 의 판 이름을 고친다.
2. `bash scripts/test/run_all.sh`. 특히 `routes.js` 의 '새 터널' 0건.
3. 달라진 긴 터널(사라짐·새로 생김)을 사용자에게 알린다.

## 단계

| 단계 | 만드는 것 | 요점 |
|---|---|---|
| `graph` | `raw.pkl` | 도로 조각을 잇고, 붙어 있는 터널·지하차도 조각을 하나로 묶어 길이를 잰다 |
| `ids` | `raw.pkl` | **공개된 터널 번호에 맞춘다** |
| `pack` | `roads.json`, `places.json` | 갈림 없는 도로를 합쳐 줄인다. 속도 추정도 여기 있다 |
| `turns` | `roads.json` 의 `turn` | 회전 금지. 도로 번호로 적으므로 `pack` 을 다시 하면 이것도 다시 한다 |
| `tunnel_names` | `roads.json` | 이름 채우기. 손으로 정한 이름은 `FIX` |
| `places` `address` `city_halls` | `places.json`, `streets.json` | 아파트, 도로명과 건물번호 기준점, 빠진 청사 |
| `signs` | `signs.json` | 고속도로 번호·이름, IC·JC |
| `forest` `terrain` | `terrain.json` | 숲·물·산 |
| `anchors` `anchors_pack` | `roads.json` 의 `anc` | 도로마다 다른 길과 가장 먼 지점 |
| `tiles` | `d/` | 크게 볼 때 쓰는 상세 지도 |

## 왜 터널 번호를 맞추는가

사용자의 '지나도 됨'과 '꼭 피함'은 브라우저에 **번호로** 저장된다. 번호는 자료 순서로 매겨져서 판이 바뀌면 거의 전부 밀린다. 2026-11 판과 12 판을 비교했을 때 7,203개 중 7,143개가 다른 터널을 가리켰다. 그대로 올리면 피해야 할 긴 터널이 조용히 '지나도 됨'이 된다.

`ids.py` 는 위치·길이·이름으로 같은 터널을 찾아 옛 번호를 주고, 새 터널은 뒤에 붙인다. 짝을 못 찾은 터널은 새 번호를 받으므로 '지나도 됨'이 풀려 피하는 쪽으로 간다. 이 방향이 안전하다. `compare.py` 는 번호가 같은데 위치가 다른 터널이 있으면 복사를 막고, 이것은 `--force` 로도 넘어가지 않는다.

## 손으로 바로잡은 것

원자료에 이름이 없던 터널 이름과 건물번호 기준점 일부는 손으로 넣었다. `tunnel_names` 와 `address` 가 지금 공개된 파일에서 이것을 이어받으므로, 제보를 받아 이름을 고칠 때는 `roads.json` 의 `tun` 을 직접 고쳐도 다음 갱신에 남는다. 단, 새 판에 '○○터널' 꼴의 이름이 생기면 새 이름이 우선한다.

## 원자료의 한계

- 터널 표시가 없는 도로가 있다. 이름 없는 터널은 화면에 도로 이름으로 나온다.
- 지하차도는 터널 표시나 덮인 도로(`is_covered`) 표시가 있어야 잡힌다.
- 건물번호는 상점·시설 주소에서 뽑은 기준점이라, 없는 번호는 가까운 번호 사이로 추정하고 화면에 '건물 부근'이라고 적는다.
- 일부 시·군청은 위치가 없어 지역 중심으로 안내한다.
- 회전 금지는 등록된 것만 있다. 시간대·차종 조건이 붙은 것과 여러 도로를 거치는 금지는 넣지 않았다.
- 자료의 항목 이름이 바뀌면 `fetch.py` 가 '자료가 비었다'로 멈춘다. 그때는 Overture 의 변경 안내를 본다.

## 출처 표시

도로·강·산 이름은 ODbL, 장소는 Overture, 숲은 ESA WorldCover(CC BY 4.0)다. README 와 화면의 출처 문구를 지우지 않는다.

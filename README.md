# 해피 길찾기

**https://oneifish76-creator.github.io/tunnel-free-route/**

긴 터널과 지하차도를 피해 가는 길을 찾고, 그 길로 안내하도록 경유지를 골라 내비 앱으로 넘겨주는 웹페이지입니다. 계산은 모두 브라우저 안에서 하며, 입력한 주소를 서버로 보내지 않습니다. 내비 버튼을 누르면 출발지·경유지·도착지 좌표가 해당 내비 앱으로 전달됩니다.

- `index.html` 화면
- `worker.js` 경로 계산
- `roads.json` 도로망, 터널, 회전 금지
- `signs.json` 고속도로 번호·이름과 IC·JC
- `terrain.json` 숲·강·호수·산 이름
- `d/` 크게 볼 때만 받는 상세 도로 지도 (0.1도 칸별)
- `places.json`, `streets.json` 장소와 도로명
- `.claude/skills/happy-route/` 고치고 시험하는 방법, 지도 자료를 새로 만드는 도구 (Claude Code 에서 이 저장소를 열면 자동으로 쓰임)

시간은 막히지 않을 때의 추정치이며, 지도에 없는 터널은 빠질 수 있습니다. 출발 전에 내비 앱에서 경로를 확인하세요.

빠진 터널이나 잘못된 길은 [의견 보내기 설문지](https://docs.google.com/forms/d/e/1FAIpQLSctVIkgyl3cu5uraw6XIFkNU0d3ZeGZzz3Sd_ZywYdQHOQgGw/viewform)로 알려 주세요. 이름이나 집 주소는 적지 마세요.

## 자료 출처

© OpenStreetMap contributors, Overture Maps Foundation (2026-12-16.0). 도로망 자료(`roads.json`, `streets.json`, `signs.json`, `d/`)와 강·산 이름(`terrain.json`)은 [ODbL](https://opendatacommons.org/licenses/odbl/) 조건을 따릅니다. 장소 자료는 [Overture Maps](https://docs.overturemaps.org/attribution/)에서 가져왔습니다. 숲 영역은 Overture Maps의 토지 피복 자료(ESA WorldCover, CC BY 4.0)를 단순화한 것입니다.

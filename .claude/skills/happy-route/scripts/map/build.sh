#!/usr/bin/env bash
# 내려받은 원자료(WORK)로 지도 파일을 모두 다시 만들어 OUT 에 둔다. 저장소는 건드리지 않는다.
#   bash build.sh            처음부터
#   bash build.sh signs      그 단계부터 이어서 (중간에 멈췄을 때)
set -euo pipefail
H="$(cd "$(dirname "$0")" && pwd)"; export HR_WORK="${HR_WORK:-$HOME/happy-route-work}"; export HR_OUT="${HR_OUT:-$HR_WORK/out}"
FROM="${1:-graph}"; ON=0
run(){ local n=$1; [ "$n" = "$FROM" ] && ON=1; [ $ON = 1 ] || return 0; local t=$SECONDS; echo "== $n"; python3 "$H/$n.py"; echo "   $((SECONDS-t))초"; }
four(){ local n=$1 k p=(); [ "$n" = "$FROM" ] && ON=1; [ $ON = 1 ] || return 0; local t=$SECONDS; echo "== $n"; for k in 0 1 2 3; do python3 "$H/$n.py" $k & p+=($!); done; for k in "${p[@]}"; do wait "$k"; done; echo "   $((SECONDS-t))초"; }
run graph; run ids; run pack; run turns; run tunnel_names; run places; run address; run city_halls; run signs; run forest; run terrain
four anchors; run anchors_pack
if [ "$ON" = 1 ] || [ "$FROM" = tiles ]; then rm -f "$HR_OUT"/d/*.bin; fi
four tiles
[ $ON = 1 ] || { echo "모르는 단계: $FROM"; exit 1; }
echo "끝. 다음: python3 $H/compare.py"

#!/usr/bin/env bash
# 모든 시험. 계산 시험을 넷씩, 이어서 화면 시험 셋을 동시에 돌린다(함께 돌리면 서로 느려져 시간 초과가 난다).
cd "$(dirname "$0")"; T=$(mktemp -d); R=0
batch(){ local p=() k; for k in "$@"; do node ${k/:/.js } > "$T/$k.txt" 2>&1 & p+=("$!"); done; local i=0; for k in "$@"; do wait "${p[$i]}" || R=1; i=$((i+1)); echo "=== $k"; cat "$T/$k.txt"; done; }
batch routes:0 routes:1 routes:2 routes:3
batch turns:0 turns:1 turns:2 turns:3
batch traffic:고양홍천 traffic:서울강릉 traffic:서울속초 traffic:부산대구
batch page: edit: search:
echo; [ $R = 0 ] && echo "전체 통과" || echo "실패가 있음"; exit $R

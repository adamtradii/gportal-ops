#!/bin/bash
# After cycle 2: snapshot the world and run every comparison (no server running, lock released).
S=/tmp/claude-0/s/964308353904/scratchpad; D=$S/lab-template; T=$S/template; P=/home/user/wt-template/scripts/terrain
mkdir -p $T/c2/region; for r in r.-3.8 r.-2.8 r.-3.9 r.-2.9; do cp $D/world/region/$r.mca $T/c2/region/; done; cp $D/out.txt $T/c2/out.txt
SZ="164 35 457"; R1=$T/c1/region; R2=$T/c2/region; F=$T/military_airbase_rot.nbt
cmp(){ # name regionA ax ay az labelA regionB bx by bz labelB [extra]
  python3 $P/compare_template.py --region-a $2 --a $3 $4 $5 --label-a "$6" --region-b $7 --b $8 $9 ${10} --label-b "${11}" --size $SZ --expect-blocks 69762 --report $T/$1.json ${12} ${13} > $T/$1.txt 2>&1
  echo "== $1 (exit $?)"; cat $T/$1.txt | cut -c1-260
}
cmp proofB_S1_B   $R2 -1132 200 4600 "S1 original clockwise_90 open air y200" $R2 -1132 240 4600 "B pre-rotated none open air y240" --template $F
cmp ground_G1_G2  $R2 -1132 120 4600 "G1 original clockwise_90 on dirt y120"  $R2 -1132 160 4600 "G2 pre-rotated none on dirt y160" --template $F
cmp air_ground_S1_G2 $R2 -1132 200 4600 "S1 original clockwise_90 open air y200" $R2 -1132 160 4600 "G2 pre-rotated none on dirt y160"
cmp stable_S1     $R1 -1132 200 4600 "S1 after cycle 1" $R2 -1132 200 4600 "S1 after cycle 2"
cmp stable_G1     $R1 -1132 120 4600 "G1 after cycle 1" $R2 -1132 120 4600 "G1 after cycle 2"

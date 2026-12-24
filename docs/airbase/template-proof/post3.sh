#!/bin/bash
# After cycle 3: snapshot world3 and run every comparison (no server running, lock released).
S=/tmp/claude-0/s/964308353904/scratchpad; D=$S/lab-template; T=$S/template; P=/home/user/wt-template/scripts/terrain
mkdir -p $T/c3/region; for r in r.-3.8 r.-2.8 r.-3.9 r.-2.9; do cp $D/world3/region/$r.mca $T/c3/region/; done; cp $D/out.txt $T/c3/out.txt
SZ="164 35 457"; R2=$T/c2/region; R3=$T/c3/region
cmp(){ # name regionA ax ay az labelA regionB bx by bz labelB
  python3 $P/compare_template.py --region-a $2 --a $3 $4 $5 --label-a "$6" --region-b $7 --b $8 $9 ${10} --label-b "${11}" --size $SZ --expect-blocks 69762 --report $T/$1.json > $T/$1.txt 2>&1
  echo "== $1 (exit $?)"; cat $T/$1.txt | cut -c1-260
}
cmp proofR_S1_R    $R2 -1132 200 4600 "S1 original clockwise_90 open air y200 (cycle 1/2 world)" $R3 -1132 160 4600 "R pure rotation none open air y160 (cycle 3 world)"
cmp proofR_G1_RG   $R2 -1132 120 4600 "G1 original clockwise_90 on dirt y120 (cycle 1/2 world)"  $R3 -1132 120 4600 "RG pure rotation none on grass y120 (cycle 3 world)"
cmp proofR_S2_R    $R3 -1132 240 4600 "S2 original clockwise_90 open air y240 (cycle 3 world, same boot)" $R3 -1132 160 4600 "R pure rotation none open air y160 (cycle 3 world)"
cmp proofR_S2_RG   $R3 -1132 240 4600 "S2 original clockwise_90 open air y240 (cycle 3 world, same boot)" $R3 -1132 120 4600 "RG pure rotation none on grass y120 (cycle 3 world)"
cmp control_S1_S2  $R2 -1132 200 4600 "S1 original clockwise_90 (cycle 1/2 world)" $R3 -1132 240 4600 "S2 original clockwise_90 (cycle 3 world)"
cmp hedge_S1_H     $R2 -1132 200 4600 "S1 original clockwise_90 open air y200 (cycle 1/2 world)" $R3 -1132 200 4600 "H hybrid none open air y200 (cycle 3 world)"
python3 $P/rotate_template.py --original $S/sch/schematics/uploaded/Selion/military_airbase.nbt --table $T/r/rotate_CLOCKWISE_90.tsv --out $T/r/check/military_airbase_rot.nbt --report $T/r/file_vs_R_world.json --compare-region $R3 --compare-origin -1132 160 4600 > $T/r/file_vs_R_world.txt 2>&1
echo "== file vs R world (exit $?)"; cut -c1-240 $T/r/file_vs_R_world.txt; sha256sum $T/r/check/military_airbase_rot.nbt $T/r/military_airbase_rot.nbt | cut -c1-80

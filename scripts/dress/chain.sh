#!/bin/bash
# chain.sh: the interrupted evenings, one lab slot each; between two slots everybody else can take the lab (20 s idle rule)
cd "$(dirname "$0")"; export DRESS_IDLE=20; o=$(cat runs/4/opt)
nice -n 15 python3 rehearse.py 4 --stages prep,upload $o > runs/4/out.txt 2>&1 && python3 mistakes.py 4 stop1 $o >> runs/4/out.txt 2>&1
rm -rf runs/4/world_stop1; cp -r ../lab-dress/world4 runs/4/world_stop1
python3 mistakes.py 4 stop2 $o >> runs/4/out.txt 2>&1; rm -rf runs/4/world; cp -r ../lab-dress/world4 runs/4/world; rm -rf runs/4/kitrepo
nice -n 15 python3 rehearse.py 5 --stages prep,upload $o > runs/5/out.txt 2>&1 && python3 mistakes.py 5 killdone $o >> runs/5/out.txt 2>&1; rm -rf runs/5/kitrepo

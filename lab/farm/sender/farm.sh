#!/bin/bash
# farm.sh <name> [options] <file ...> -- <command> ["<command>" ...]     one test on a GitHub machine; see farm.py or S/base/phases/labfarm.md
exec python3 -I /tmp/claude-0/s/964308353904/scratchpad/base/phases/labfarm/farm.py "$@"

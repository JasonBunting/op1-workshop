#!/bin/bash
cd "/mnt/d/src/op-1/my repos/local-workshop"
python3 local_site.py --root "/mnt/d/src/op-1/my repos/hundekraft-vpitch" --version 3.3.2-vp20 --id 332vp20 --web-tag v3.3.2 --firmware "/mnt/d/src/op-1/my repos/OP1-r246/og-firmware/op1_246.op1" \
  --output sites/3.3.2-vp20 --local-cores sites/3.3.2-vp19 sites/3.3.2-vp18 sites/3.3.2-vp17 sites/3.3.2-vp16 sites/3.3.2-vp15 sites/3.3.2-vp14 sites/3.3.2-vp13 sites/3.3.2-vp12 sites/3.3.2-vp11 sites/3.3.2-vp10 sites/3.3.2-vp9 sites/3.3.2-vp8 sites/3.3.2-vp7 sites/3.3.2-vp6 sites/3.3.2-vp5 sites/3.3.2-vp4 sites/3.3.2-vp3 sites/3.3.2-vp2 sites/3.3.2-vp1 sites/3.3.1-local sites/3.3.1-vp1 sites/3.3.1-vp2 sites/3.3.1-vp3 \
  > sites/3.3.2-vp20.log 2>&1
echo "exit $?"

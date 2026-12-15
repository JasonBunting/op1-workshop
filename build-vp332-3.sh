#!/bin/bash
cd "/mnt/d/src/op-1/my repos/local-workshop"
python3 local_site.py --root "/mnt/d/src/op-1/my repos/hundekraft-vpitch" --version 3.3.2-vp3 --id 332vp3 --web-tag v3.3.2 \
  --output sites/3.3.2-vp3 --local-cores sites/3.3.2-vp2 sites/3.3.2-vp1 sites/3.3.1-local sites/3.3.1-vp1 sites/3.3.1-vp2 sites/3.3.1-vp3 \
  > sites/3.3.2-vp3.log 2>&1
echo "exit $?"

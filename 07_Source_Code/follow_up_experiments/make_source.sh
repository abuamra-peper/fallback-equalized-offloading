#!/bin/bash
# Build a working copy of the testbed that also knows the follow-up policies. The delivered files are not changed.   make_source.sh SOURCE_DIR NEW_DIR
set -e; H=$(cd "$(dirname "$0")" && pwd); mkdir -p "$2"; cp "$1"/*.py "$1"/netemu.c "$2"/; cp "$H"/{confroute,extra_policies}.py "$H/chen_tables.json" "$2"/; gcc -O2 -o "$2/netemu" "$2/netemu.c" -lm
# device.py takes its rules from policies.py; the imports come last because the new files import Policy from there
cat >> "$2/policies.py" <<'P'


class AdaptiveEdgeOnly(Adaptive):
    """B6 with the tiers of the Chen adaptation: local and edge. Parameters of B6, not tuned again."""
    def setup(self, tau, cost): super().setup(tau, cost, tiers=(1,))


from confroute import ConfRouteAdapted
from extra_policies import ChenMDPAdapted, UGSIInspired, UGSIPublished
POLICIES.update(CRA=ConfRouteAdapted, UGSI=UGSIInspired, UGSIP=UGSIPublished, CHEN=ChenMDPAdapted, B6E=AdaptiveEdgeOnly)
P

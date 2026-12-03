"""Render the profile README artwork into assets/v2/ (light + dark).

    python scripts/profile/build.py                  # collect fresh data, then render
    python scripts/profile/build.py --from-json x    # re-render from a saved snapshot (no network)
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CACHE = ROOT / ".cache" / "profile"
sys.path.insert(0, str(HERE))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--from-json", type=Path, help="render from this snapshot instead of calling GitHub")
    args = ap.parse_args()

    snap_path = args.from_json or CACHE / "data.json"
    if not args.from_json:
        import data
        snap = data.collect(CACHE)
        snap_path.write_text(json.dumps(snap, indent=1, default=str), encoding="utf-8")
    os.environ["PROFILE_DATA"] = str(snap_path)

    import arcade      # noqa: E402  these read the snapshot at import time
    import card
    import common
    import config
    import panels
    import scene
    import terrain

    for dark in (False, True):
        sfx = "-dark" if dark else ""
        common.write(f"title{sfx}.svg", scene.banner("anime", dark))
        common.write(f"card{sfx}.svg", card.card(dark))
        common.write(f"skyline{sfx}.svg", terrain.terrain(dark))
        common.write(f"galaxy{sfx}.svg", panels.galaxy(dark))
        common.write(f"ridges{sfx}.svg", panels.ridges(dark))
        common.write(f"arcade{sfx}.svg", arcade.arcade(dark))
        for name in config.LINKS:
            common.write(f"link-{name.lower().replace('.', '')}{sfx}.svg", card.link(name, dark))
    print(f"rendered {common.TOTAL} contributions over {common.ACTIVE_DAYS} active days -> {common.OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

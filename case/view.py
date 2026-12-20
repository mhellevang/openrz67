# SPDX-License-Identifier: CERN-OHL-S-2.0
# /// script
# requires-python = ">=3.12"
# dependencies = ["solidcraft>=0.68"]
# ///
"""Board + case as GLB for CAD Viewer: closed, and with the floor slid out.

    uv run view.py <board.step> <outdir>
"""

import runpy
import sys
from pathlib import Path

import solidcraft as sc

here = Path(__file__).resolve().parent
g = runpy.run_path(str(here / "openrz67_nrf_case.py"), run_name="case")
step, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()

with sc.session() as s:
    p = g["build"](s)
    see_through = [b for b in (p["lid"], p["lid_text"]) if b]
    s.cmd.appearance.assign(bodies=see_through, color="#9a9a9e", opacity=0.35)
    # the board turned 180 deg about Z (antenna at the front wall), then moved into place
    s.cmd.file.insert_step(path=str(step), matrix=[-1, 0, 0, g["bx"](0), 0, -1, 0, g["by"](0), 0, 0, 1, g["pcb_z"]])
    for name, floor_dy in (("nrf-closed", 0), ("nrf-floor-out", 25)):
        if floor_dy:
            s.cmd.solid.move(bodies=[p["base"]], translate=[0, floor_dy, 0])
        s.cmd.file.export(path=str(out / f"{name}.glb"), format="glb")
        print(out / f"{name}.glb")

#!/usr/bin/env python3
"""Real-world pipeline example for taxis: multi-wave Bernstein-disjoint orchestration."""
from __future__ import annotations

import taxis


def main() -> None:
    omap = taxis.compile_orchestration_map(
        goal="Upgrade API server and client SDK in disjoint waves",
        subtasks=[
            {
                "step_id": "recon",
                "task": "Map API endpoints and schema diffs",
                "phase": "discovery",
                "target_id": "api",
            },
            {
                "step_id": "patch_server",
                "task": "Update server route handlers",
                "phase": "execution",
                "target_id": "server",
                "owned_paths": ["src/server/routes.py"],
                "depends_on": ["recon"],
            },
            {
                "step_id": "patch_client",
                "task": "Update client SDK bindings",
                "phase": "execution",
                "target_id": "client",
                "owned_paths": ["src/client/sdk.py"],
                "depends_on": ["recon"],
            },
            {
                "step_id": "verify",
                "task": "Run contract verification across server and client",
                "phase": "verification",
                "target_id": "qa",
                "depends_on": ["patch_server", "patch_client"],
            },
        ],
    )
    assert omap.non_overlap_verified  # noqa: S101
    print("Compiled waves:", len(omap.waves), "non_overlap:", omap.non_overlap_verified)


if __name__ == "__main__":
    main()

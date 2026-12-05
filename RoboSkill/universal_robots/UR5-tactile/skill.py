#!/usr/bin/env python3
"""FastMCP skill server for UR5 tactile-servo nut fastening."""

from __future__ import annotations

import atexit
from pathlib import Path

import yaml

try:
    from mcp.server.fastmcp import FastMCP

    MCP_V2 = False
except ModuleNotFoundError:
    # MCP SDK 2.x renamed FastMCP to MCPServer and moved HTTP transport
    # settings from the constructor to run().
    from mcp.server.mcpserver import MCPServer

    MCP_V2 = True

from process_manager import UR5TactileProcessManager


SKILL_DIR = Path(__file__).resolve().parent
with (SKILL_DIR / "config.yaml").open("r", encoding="utf-8") as config_file:
    CONFIG = yaml.safe_load(config_file)

server_config = CONFIG.get("server", {})
if MCP_V2:
    mcp = MCPServer(name="ur5-tactile")
else:
    mcp = FastMCP(
        name="ur5-tactile",
        stateless_http=True,
        host=str(server_config.get("host", "0.0.0.0")),
        port=int(server_config.get("port", 8000)),
    )
manager = UR5TactileProcessManager(CONFIG, SKILL_DIR)
atexit.register(manager.shutdown)


def _validate_task_name(value: str, allowed: list[str], label: str) -> None:
    normalized = value.strip().casefold()
    if normalized not in {item.strip().casefold() for item in allowed}:
        raise ValueError(
            f"This calibrated skill only supports {label} values {allowed}; got {value!r}"
        )


@mcp.tool()
def start_ur5_tactile_system() -> str:
    """Start or reuse the UR5/RG2 and dual-Xense hardware services.

    This initializes hardware communication but does not run the nut fastening
    motion. Call it before fastening when an explicit readiness check is useful.
    """

    return manager.ensure_nodes()


@mcp.tool()
def check_ur5_tactile_system() -> str:
    """Check UR5, RG2, and both Xense services without commanding robot motion."""

    return manager.status_json(probe=True)


@mcp.tool()
def grasp_and_screw_nut(object: str = "nut", target: str = "bolt") -> str:
    """Grasp a calibrated nut and fasten it onto the calibrated bolt with tactile servo.

    This is one atomic full-cycle operation: grasp the nut, transport it to the
    bolt, perform contact alignment and tactile-servo screwing, then release and
    retreat. Do not call it if another UR5 operation is running or the workspace
    does not match the calibrated nut and bolt setup.

    Args:
        object: Calibrated object to grasp. Only "nut" or "螺母" is accepted.
        target: Calibrated fastening target. Only "bolt" or "螺栓" is accepted.
    """

    tasks = CONFIG.get("task", {})
    _validate_task_name(object, tasks.get("allowed_objects", ["nut", "螺母"]), "object")
    _validate_task_name(target, tasks.get("allowed_targets", ["bolt", "螺栓"]), "target")
    result = manager.run_full_cycle()
    return (
        f"{object} was grasped and fastened onto {target} successfully. "
        f"Operation log: {result['log']}"
    )


@mcp.tool()
def stop_ur5_tactile_operation() -> str:
    """Interrupt the current tactile-servo operation when a software stop is needed.

    This is not a replacement for the physical emergency stop. After stopping,
    inspect the robot, nut, bolt, and logs before attempting another operation.
    """

    if manager.stop_current_operation():
        return "Interrupt requested for the current UR5 tactile-servo operation."
    return "No UR5 tactile-servo operation is currently running."


if __name__ == "__main__":
    if MCP_V2:
        mcp.run(
            transport="streamable-http",
            host=str(server_config.get("host", "0.0.0.0")),
            port=int(server_config.get("port", 8000)),
            stateless_http=True,
        )
    else:
        mcp.run(transport="streamable-http")

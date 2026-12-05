#!/usr/bin/env python3
"""Probe the existing UR5, left Xense, and right Xense ZMQ services."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-root", type=Path, required=True)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--robot-port", type=int, default=6001)
    parser.add_argument("--left-tactile-port", type=int, default=5100)
    parser.add_argument("--right-tactile-port", type=int, default=5101)
    parser.add_argument("--timeout-ms", type=int, default=2000)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    project_root = args.project_root.expanduser().resolve()
    sys.path.insert(0, str(project_root))

    from gello.zmq_core.robot_node import ZMQClientRobot
    from gello.zmq_core.tactile_node import ZMQClientTactile

    robot = ZMQClientRobot(
        host=args.host, port=args.robot_port, timeout_ms=args.timeout_ms
    )
    left = ZMQClientTactile(
        host=args.host, port=args.left_tactile_port, timeout_ms=args.timeout_ms
    )
    right = ZMQClientTactile(
        host=args.host, port=args.right_tactile_port, timeout_ms=args.timeout_ms
    )
    try:
        dofs = int(robot.num_dofs())
        if dofs != 7:
            raise RuntimeError(f"expected UR5 + RG2 to expose 7 DoF, got {dofs}")
        left_frame = left.read()
        right_frame = right.read()
        if not isinstance(left_frame, dict) or not isinstance(right_frame, dict):
            raise RuntimeError("one or both Xense nodes returned a non-dictionary frame")
        print(
            json.dumps(
                {
                    "robot_dofs": dofs,
                    "left_tactile": "ready",
                    "right_tactile": "ready",
                },
                ensure_ascii=False,
            )
        )
    finally:
        right.close()
        left.close()
        robot.close()


if __name__ == "__main__":
    main()


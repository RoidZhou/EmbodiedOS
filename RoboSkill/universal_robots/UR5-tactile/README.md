# UR5 tactile-servo RoboSkill

This FastMCP skill contains a vendored copy of the complete UR5/RG2/Xense
tactile-servo controller. Hardware drivers, model code, weights, and calibration
assets are loaded from `/home/mel/ur5-tactile-servo_lhy`, configured through
`runtime.project_root`.

The MCP tool `grasp_and_screw_nut` runs the equivalent of:

```bash
python launch_nodes.py \
  --robot ur \
  --camera-width 424 --camera-height 240 --camera-fps 15 \
  --tactile-source xense \
  --xense-left-serial OG001783 \
  --xense-right-serial OG001782

python tactile_servo_controller.py \
  --execute --yes --mode full-cycle
```

`--yes` only skips the interactive `RUN` prompt because an MCP server has no
interactive terminal. Safety checks implemented by the inference script remain
active.

The vendored controller was copied from:

```text
/home/mel/ur5-tactile-servo_lhy/tactile_policy/
infer_tactile_servo_dual_controller_nutbolt_stable.py
```

Source SHA-256 at vendoring time:
`a122be46598f141ce542c393e6ef683055cfdc0fcf0130883f8c2406a279ee01`.
The only source-level changes are configurable project-root resolution and a
relative default checkpoint path; the control algorithm is unchanged.

Important controller entry points in `tactile_servo_controller.py` are:

- `check_safety`: tactile and configured wrench protection.
- `run_descent_servo`: bounded descent, contact detection, and alignment.
- `full_cycle_grasp`: grasp, balance, lift, transport, and descent handoff.
- `run_screw`: rotation/feed trajectory, tactile pose correction, force-balance
  recovery, command limiting, and stop conditions.
- `release_and_retreat`: gripper release and post-fastening retreat.

## Files

- `skill.py`: FastMCP tools.
- `process_manager.py`: node/inference process supervision and mutual exclusion.
- `probe_nodes.py`: non-motion ZMQ readiness probe.
- `tactile_servo_controller.py`: complete grasp, contact, balance, screw-servo,
  release, safety-stop, and logging implementation vendored from the working
  controller.
- `config.yaml`: paths, ports, device serials, timeouts, and command arguments.
- `logs/`: node and operation logs created at runtime.

## Environment setup

First find the Python interpreter that already runs the two original commands:

```bash
which python
python -c "import torch, zmq, tyro, rtde_control, xensesdk; print('hardware env OK')"
```

Put the absolute `which python` result into `runtime.python_executable` in
`config.yaml`. This lets the MCP server itself run in the RoboOS environment
while its child hardware processes run in the existing robot environment.

Install the small adapter dependencies in the environment used to start
`skill.py`:

```bash
pip install -r requirements.txt
```

## Start the skill server

```bash
cd /home/mel/ybzhou/RoboOS/RoboSkill/universal_robots/UR5-tactile
python skill.py
```

The MCP endpoint is:

```text
http://127.0.0.1:8000/mcp
```

If `launch_nodes.py` is already running, the skill probes and reuses those
external services. Otherwise it starts the configured node command. On server
shutdown, only a node process started by this skill is stopped; an externally
started node process is left running.

## RoboOS configuration

In `RoboOS/slaver/config.yaml` use:

```yaml
robot:
  name: ur5_tactile
  call_type: remote
  path: "http://127.0.0.1:8000"
```

RoboOS appends `/mcp`, so do not include `/mcp` in `path`.

Start the skill server before `slaver/run.py`. Available tools are:

- `start_ur5_tactile_system`: start/reuse and probe hardware nodes; no motion.
- `check_ur5_tactile_system`: read readiness and process status; no motion.
- `grasp_and_screw_nut`: execute the complete calibrated full cycle.
- `stop_ur5_tactile_operation`: request a graceful software interruption.

## Safety and failure behavior

- Only one full-cycle operation can run at a time.
- Only the calibrated `nut`/`螺母` and `bolt`/`螺栓` task names are accepted.
- A 15-minute default operation timeout is configured.
- A successful process exit is accepted only when the original script prints
  `Tactile-servo screw sequence completed.`
- Interrupts send `SIGINT` first so the original script can close its tactile,
  force, and robot clients.
- A software stop does not replace the physical emergency stop.
- After any timeout, safety stop, force stop, or interruption, inspect the
  physical setup and the reported log before retrying.

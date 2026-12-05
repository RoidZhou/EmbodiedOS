"""Process lifecycle management for the UR5 tactile-servo skill.

The existing hardware project already owns all real-time robot and tactile
control.  This adapter deliberately treats it as a pair of supervised
processes instead of importing and modifying its control implementation.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import threading
import time
from typing import Any


class SkillBusyError(RuntimeError):
    """Raised when a second hardware operation is requested."""


class UR5TactileProcessManager:
    """Supervise the ZMQ hardware nodes and one tactile-servo operation."""

    def __init__(self, config: dict[str, Any], skill_dir: Path) -> None:
        self.config = config
        self.skill_dir = skill_dir.resolve()

        runtime = config["runtime"]
        self.project_root = Path(runtime["project_root"]).expanduser().resolve()
        configured_python = str(runtime.get("python_executable", "")).strip()
        self.python = configured_python or sys.executable
        self.shutdown_grace_s = float(runtime.get("shutdown_grace_s", 10.0))

        configured_log_dir = Path(runtime.get("log_dir", "logs")).expanduser()
        if configured_log_dir.is_absolute():
            self.log_dir = configured_log_dir.resolve()
        else:
            self.log_dir = (self.skill_dir / configured_log_dir).resolve()
        self.log_dir.mkdir(parents=True, exist_ok=True)

        self._nodes_process: subprocess.Popen[str] | None = None
        self._operation_process: subprocess.Popen[str] | None = None
        self._nodes_log: Path | None = None
        self._operation_log: Path | None = None
        self._nodes_owned = False
        self._stop_requested = threading.Event()
        self._state_lock = threading.RLock()
        self._operation_lock = threading.Lock()

        self._validate_configuration()

    def _validate_configuration(self) -> None:
        if not self.project_root.is_dir():
            raise FileNotFoundError(
                f"UR5 tactile project does not exist: {self.project_root}"
            )

        if os.sep in self.python:
            python_path = Path(self.python).expanduser()
            if not python_path.is_file():
                raise FileNotFoundError(
                    f"Configured hardware Python does not exist: {python_path}"
                )
            self.python = str(python_path.resolve())
        elif shutil.which(self.python) is None:
            raise FileNotFoundError(f"Configured hardware Python not found: {self.python}")

        for section_name in ("nodes", "inference"):
            script = self._script_path(section_name)
            if not script.is_file():
                raise FileNotFoundError(
                    f"Configured {section_name} script does not exist: {script}"
                )

        checkpoint = str(self.config["inference"].get("checkpoint", "")).strip()
        if checkpoint and not Path(checkpoint).expanduser().is_file():
            raise FileNotFoundError(f"Configured checkpoint does not exist: {checkpoint}")

    @staticmethod
    def _timestamp() -> str:
        return time.strftime("%Y%m%d_%H%M%S")

    def _script_path(self, section_name: str) -> Path:
        section = self.config[section_name]
        script = Path(section["script"]).expanduser()
        if script.is_absolute():
            return script.resolve()
        base = (
            self.skill_dir
            if section.get("script_base") == "skill"
            else self.project_root
        )
        return (base / script).resolve()

    def _spawn(self, command: list[str], log_path: Path) -> subprocess.Popen[str]:
        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        env["UR5_TACTILE_PROJECT_ROOT"] = str(self.project_root)
        log_stream = log_path.open("w", encoding="utf-8")
        try:
            process = subprocess.Popen(
                command,
                cwd=self.project_root,
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=log_stream,
                stderr=subprocess.STDOUT,
                text=True,
                start_new_session=True,
            )
        finally:
            log_stream.close()
        return process

    def _node_command(self) -> list[str]:
        node_config = self.config["nodes"]
        return [
            self.python,
            str(self._script_path("nodes")),
            *[str(item) for item in node_config.get("arguments", [])],
        ]

    def _inference_command(self) -> list[str]:
        inference = self.config["inference"]
        command = [
            self.python,
            str(self._script_path("inference")),
            "--execute",
            "--yes",
            "--mode",
            str(inference.get("mode", "full-cycle")),
        ]
        checkpoint = str(inference.get("checkpoint", "")).strip()
        if checkpoint:
            command.extend(["--checkpoint", str(Path(checkpoint).expanduser().resolve())])
        command.extend(str(item) for item in inference.get("arguments", []))
        return command

    def _probe_command(self) -> list[str]:
        node_config = self.config["nodes"]
        return [
            self.python,
            str(self.skill_dir / "probe_nodes.py"),
            "--project-root",
            str(self.project_root),
            "--host",
            str(node_config.get("host", "127.0.0.1")),
            "--robot-port",
            str(node_config.get("robot_port", 6001)),
            "--left-tactile-port",
            str(node_config.get("left_tactile_port", 5100)),
            "--right-tactile-port",
            str(node_config.get("right_tactile_port", 5101)),
            "--timeout-ms",
            str(node_config.get("probe_timeout_ms", 2000)),
        ]

    def probe_nodes(self) -> tuple[bool, str]:
        timeout_s = max(
            5.0,
            3.0 * float(self.config["nodes"].get("probe_timeout_ms", 2000)) / 1000.0,
        )
        try:
            result = subprocess.run(
                self._probe_command(),
                cwd=self.project_root,
                env=os.environ.copy(),
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=timeout_s,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return False, f"hardware probe timed out after {timeout_s:.1f}s"
        except OSError as exc:
            return False, f"hardware probe could not start: {exc}"

        output = "\n".join(
            part.strip() for part in (result.stdout, result.stderr) if part.strip()
        )
        if result.returncode == 0:
            return True, output or "UR5 and both tactile nodes are ready"
        return False, output or f"hardware probe exited with code {result.returncode}"

    def ensure_nodes(self) -> str:
        ready, detail = self.probe_nodes()
        if ready:
            with self._state_lock:
                source = "managed" if self._nodes_owned else "external"
            return f"UR5 tactile nodes are ready ({source}): {detail}"

        with self._state_lock:
            if self._nodes_process is not None and self._nodes_process.poll() is not None:
                self._nodes_process = None
                self._nodes_owned = False

            if self._nodes_process is None:
                self._nodes_log = self.log_dir / f"nodes_{self._timestamp()}.log"
                self._nodes_process = self._spawn(self._node_command(), self._nodes_log)
                self._nodes_owned = True

            process = self._nodes_process
            log_path = self._nodes_log

        deadline = time.monotonic() + float(
            self.config["nodes"].get("startup_timeout_s", 60.0)
        )
        last_detail = detail
        while time.monotonic() < deadline:
            if process.poll() is not None:
                tail = self.tail_log(log_path)
                raise RuntimeError(
                    "launch_nodes.py exited before hardware became ready "
                    f"(code {process.returncode}). Log: {log_path}\n{tail}"
                )
            ready, last_detail = self.probe_nodes()
            if ready:
                return f"UR5 tactile nodes started successfully: {last_detail}"
            time.sleep(1.0)

        self._stop_process(process)
        raise TimeoutError(
            "Timed out waiting for UR5/tactile nodes. "
            f"Last probe: {last_detail}. Log: {log_path}"
        )

    def run_full_cycle(self) -> dict[str, Any]:
        if not self._operation_lock.acquire(blocking=False):
            raise SkillBusyError("A UR5 tactile-servo operation is already running")

        try:
            nodes_message = self.ensure_nodes()
            self._stop_requested.clear()
            log_path = self.log_dir / f"full_cycle_{self._timestamp()}.log"
            process = self._spawn(self._inference_command(), log_path)
            with self._state_lock:
                self._operation_process = process
                self._operation_log = log_path

            timeout_s = float(
                self.config["inference"].get("operation_timeout_s", 900.0)
            )
            try:
                return_code = process.wait(timeout=timeout_s)
            except subprocess.TimeoutExpired as exc:
                self._stop_requested.set()
                self._stop_process(process)
                raise TimeoutError(
                    f"UR5 full-cycle exceeded {timeout_s:.0f}s and was interrupted. "
                    f"Inspect {log_path} and the physical robot before retrying."
                ) from exc
            finally:
                with self._state_lock:
                    self._operation_process = None

            tail = self.tail_log(log_path, line_count=80)
            if self._stop_requested.is_set():
                raise RuntimeError(
                    f"UR5 tactile-servo operation was interrupted. Log: {log_path}\n{tail}"
                )
            if return_code != 0:
                raise RuntimeError(
                    f"UR5 tactile-servo operation failed with code {return_code}. "
                    f"Log: {log_path}\n{tail}"
                )

            expected = str(
                self.config["inference"].get(
                    "success_text", "Tactile-servo screw sequence completed."
                )
            )
            if expected and expected not in tail:
                raise RuntimeError(
                    "Inference process exited without its success marker. "
                    f"Log: {log_path}\n{tail}"
                )

            return {
                "status": "completed",
                "nodes": nodes_message,
                "log": str(log_path),
                "output_tail": tail,
            }
        finally:
            self._operation_lock.release()

    def stop_current_operation(self) -> bool:
        with self._state_lock:
            process = self._operation_process
        if process is None or process.poll() is not None:
            return False
        self._stop_requested.set()
        self._signal_process(process, signal.SIGINT)
        return True

    def status(self, *, probe: bool = False) -> dict[str, Any]:
        with self._state_lock:
            nodes_process = self._nodes_process
            operation_process = self._operation_process
            result: dict[str, Any] = {
                "project_root": str(self.project_root),
                "hardware_python": self.python,
                "nodes": {
                    "owned_by_skill": self._nodes_owned,
                    "running": nodes_process is not None and nodes_process.poll() is None,
                    "pid": (
                        nodes_process.pid
                        if nodes_process is not None and nodes_process.poll() is None
                        else None
                    ),
                    "log": str(self._nodes_log) if self._nodes_log else None,
                },
                "operation": {
                    "running": (
                        operation_process is not None
                        and operation_process.poll() is None
                    ),
                    "pid": (
                        operation_process.pid
                        if operation_process is not None
                        and operation_process.poll() is None
                        else None
                    ),
                    "log": str(self._operation_log) if self._operation_log else None,
                },
            }
        if probe:
            ready, detail = self.probe_nodes()
            result["hardware_probe"] = {"ready": ready, "detail": detail}
        return result

    @staticmethod
    def _signal_process(process: subprocess.Popen[str], sig: signal.Signals) -> None:
        if process.poll() is not None:
            return
        try:
            os.killpg(process.pid, sig)
        except ProcessLookupError:
            return

    def _stop_process(self, process: subprocess.Popen[str]) -> None:
        if process.poll() is not None:
            return
        self._signal_process(process, signal.SIGINT)
        try:
            process.wait(timeout=self.shutdown_grace_s)
            return
        except subprocess.TimeoutExpired:
            pass
        self._signal_process(process, signal.SIGTERM)
        try:
            process.wait(timeout=5.0)
            return
        except subprocess.TimeoutExpired:
            pass
        self._signal_process(process, signal.SIGKILL)
        process.wait(timeout=5.0)

    def shutdown(self) -> None:
        self.stop_current_operation()
        with self._state_lock:
            operation = self._operation_process
            nodes = self._nodes_process if self._nodes_owned else None
        if operation is not None:
            self._stop_process(operation)
        if nodes is not None:
            self._stop_process(nodes)
        with self._state_lock:
            self._operation_process = None
            self._nodes_process = None
            self._nodes_owned = False

    @staticmethod
    def tail_log(path: Path | None, line_count: int = 40) -> str:
        if path is None or not path.exists():
            return ""
        try:
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError as exc:
            return f"Could not read log: {exc}"
        return "\n".join(lines[-line_count:])

    def status_json(self, *, probe: bool = False) -> str:
        return json.dumps(self.status(probe=probe), ensure_ascii=False, indent=2)

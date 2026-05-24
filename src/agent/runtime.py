"""Agent Runtime — Manages agent process lifecycle."""

import os
import signal
import subprocess
import logging
import threading
from enum import Enum
from typing import Dict, Optional

from src.common.metrics import MetricsCollector

logger = logging.getLogger(__name__)


class RuntimeState(Enum):
    STOPPED = "stopped"
    STARTING = "starting"
    RUNNING = "running"
    PAUSED = "paused"
    RESUMING = "resuming"
    STOPPING = "stopping"
    CRASHED = "crashed"


class AgentRuntime:
    def __init__(self):
        self._processes: Dict[str, subprocess.Popen] = {}
        self._states: Dict[str, RuntimeState] = {}
        self._resume_attempts: Dict[str, int] = {}
        self._state_versions: Dict[str, int] = {}
        self._lock = threading.RLock()
        self.metrics = MetricsCollector()

    def start(self, agent_id: str, command: list, env: Optional[Dict] = None) -> bool:
        with self._lock:
            if agent_id in self._processes and self._processes[agent_id].poll() is None:
                logger.warning(f"Agent {agent_id} is already running")
                return False

            self._set_state(agent_id, RuntimeState.STARTING)
            process_env = os.environ.copy()
            if env:
                process_env.update(env)
            process_env["AO_AGENT_ID"] = agent_id

            try:
                proc = subprocess.Popen(
                    command,
                    env=process_env,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                )
                self._processes[agent_id] = proc
                self._resume_attempts.pop(agent_id, None)
                self._set_state(agent_id, RuntimeState.RUNNING)
                logger.info(f"Agent {agent_id} started (PID: {proc.pid})")
                return True
            except Exception as e:
                self._set_state(agent_id, RuntimeState.CRASHED)
                logger.error(f"Failed to start agent {agent_id}: {e}")
                return False

    def pause(self, agent_id: str) -> bool:
        with self._lock:
            proc = self._processes.get(agent_id)
            if not proc or proc.poll() is not None:
                return False
            if self._states.get(agent_id) != RuntimeState.RUNNING:
                return False
            proc.send_signal(signal.SIGSTOP)
            self._set_state(agent_id, RuntimeState.PAUSED)
            logger.info(f"Agent {agent_id} paused")
            return True

    def resume(self, agent_id: str, expected_version: Optional[int] = None) -> bool:
        with self._lock:
            proc = self._processes.get(agent_id)
            current_state = self.get_state(agent_id)
            current_version = self._state_versions.get(agent_id, 0)
            if expected_version is not None and expected_version != current_version:
                self.metrics.increment("runtime_resume_rejected_stale_version")
                logger.warning(
                    "Rejected stale resume for agent %s at version %s (expected %s)",
                    agent_id,
                    current_version,
                    expected_version,
                )
                return False
            if current_state != RuntimeState.PAUSED or not proc or proc.poll() is not None:
                self.metrics.increment("runtime_resume_rejected_invalid_state")
                logger.warning("Rejected resume for agent %s in state %s", agent_id, current_state.value)
                return False
            if self._resume_attempts.get(agent_id, 0) >= 1:
                self.metrics.increment("runtime_resume_rejected_duplicate")
                logger.warning("Rejected duplicate resume for agent %s", agent_id)
                return False

            self._resume_attempts[agent_id] = self._resume_attempts.get(agent_id, 0) + 1
            self._set_state(agent_id, RuntimeState.RESUMING)
            proc.send_signal(signal.SIGCONT)
            self._set_state(agent_id, RuntimeState.RUNNING)
            logger.info(f"Agent {agent_id} resumed")
            return True

    def stop(self, agent_id: str, timeout: int = 10) -> bool:
        with self._lock:
            proc = self._processes.get(agent_id)
            if not proc or proc.poll() is not None:
                return False

            self._set_state(agent_id, RuntimeState.STOPPING)
            proc.send_signal(signal.SIGTERM)
            try:
                proc.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()

            self._resume_attempts.pop(agent_id, None)
            self._set_state(agent_id, RuntimeState.STOPPED)
            logger.info(f"Agent {agent_id} stopped")
            return True

    def get_state(self, agent_id: str) -> RuntimeState:
        proc = self._processes.get(agent_id)
        if proc and proc.poll() is not None:
            self._set_state(agent_id, RuntimeState.CRASHED)
        return self._states.get(agent_id, RuntimeState.STOPPED)

    def get_state_version(self, agent_id: str) -> int:
        return self._state_versions.get(agent_id, 0)

    def _set_state(self, agent_id: str, state: RuntimeState) -> None:
        if self._states.get(agent_id) == state:
            return
        self._states[agent_id] = state
        self._state_versions[agent_id] = self._state_versions.get(agent_id, 0) + 1
        self.metrics.increment(f"runtime_state_transition_{state.value}")

    def is_running(self, agent_id: str) -> bool:
        proc = self._processes.get(agent_id)
        return proc is not None and proc.poll() is None

# 2019-01-11T10:56:26 update

# 2019-01-22T16:22:30 update

# 2019-03-06T18:13:59 update

# 2019-03-15T11:30:26 update

# 2019-03-18T11:22:04 update

# 2019-03-29T09:30:22 update

# 2019-05-06T17:17:42 update

# 2019-07-08T10:46:12 update

# 2019-10-30T15:01:34 update

# 2019-11-21T11:46:57 update

# 2019-12-09T13:23:07 update

# 2020-02-18T14:01:01 update

# 2020-02-19T11:51:07 update

# 2020-02-27T18:21:42 update

# 2020-03-11T12:29:19 update

# 2020-04-13T09:40:09 update

# 2020-06-16T14:21:27 update

# 2020-08-12T12:56:50 update

# 2020-08-13T09:41:21 update

# 2020-09-10T08:08:18 update

# 2020-10-02T12:22:16 update

# 2020-10-14T13:05:00 update

# 2020-10-19T14:32:13 update

# 2021-02-11T08:23:22 update

# 2021-02-19T19:20:29 update

# 2021-03-24T19:22:02 update

# 2021-09-03T16:39:23 update

# 2021-10-11T10:52:21 update

# 2021-12-13T09:33:23 update

# 2022-01-04T11:11:07 update

# 2022-07-31T15:24:35 update

# 2022-08-05T19:33:09 update

# 2022-10-07T20:08:25 update

# 2022-10-20T09:57:32 update

# 2023-01-06T17:26:45 update

# 2023-01-12T18:21:36 update

# 2023-03-30T19:52:43 update

# 2023-06-06T16:53:33 update

# 2023-09-21T18:21:37 update

# 2024-01-02T10:34:11 update

# 2024-01-04T10:43:54 update

# 2024-03-28T11:14:49 update

# 2024-04-22T10:30:24 update

# 2024-05-16T14:19:27 update

# 2024-06-04T10:50:47 update

# 2024-08-08T20:51:15 update

# 2024-10-14T18:24:05 update

# 2024-10-28T09:06:13 update

# 2024-12-27T18:03:47 update

# 2025-01-03T09:46:58 update

# 2025-01-20T08:28:48 update

# 2025-02-21T20:23:27 update

# 2025-04-25T13:08:47 update

# 2025-06-11T20:55:12 update

# 2025-06-16T17:35:40 update

# 2025-08-01T19:25:37 update

# 2025-08-27T20:53:40 update

# 2026-01-15T13:31:14 update

# 2026-02-06T16:29:56 update

# 2026-04-02T10:52:38 update

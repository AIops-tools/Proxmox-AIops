"""Shared MCP server primitives: the MCPServer instance, connection helper,
error sanitisation, and the ``@tool_errors`` decorator.

Tool modules under ``proxmox_aiops/mcp_server/tools/`` import ``mcp`` from here and register
their ``@mcp.tool()`` functions onto it. ``proxmox_aiops/mcp_server/server.py`` then imports
those modules and runs the server.

Keep ``Optional[X]`` (never PEP 604 ``X | None``) in any reflected tool
signature. mcp>=2.0 accepts the union, but the legacy form is retained for
consistency and to stay safe under any pydantic reflection path (踩坑 #33 —
older mcp/pydantic eval'd the union to ``types.UnionType`` and crashed the
``issubclass`` check).
"""

import functools
import logging
import os
from collections.abc import Callable
from pathlib import Path
from typing import Any, Optional

import requests

from proxmox_aiops import __version__
from proxmox_aiops.config import load_config
from proxmox_aiops.connection import ConnectionManager
from proxmox_aiops.governance import mark_unknown, sanitize
from proxmox_aiops.governance.outcome import ExecutionErrorList, ExecutionErrorText
from proxmox_aiops.mcp_server._protocol import OutcomeMCPServer
from proxmox_aiops.ops._task import TaskFailed
from proxmox_aiops.ops.lxc import ContainerNotFoundError
from proxmox_aiops.ops.vm_lifecycle import NodeRequiredError, VMNotFoundError

logger = logging.getLogger(__name__)

_DOCTOR_HINT = "Run 'proxmox-aiops doctor' to verify connectivity and credentials."


# Failures that leave the request's fate genuinely undetermined: the bytes went
# out and either the response or the rest of the connection was lost. A write
# that hits one of these MAY have taken effect on the node.
#
# requests reaches this layer through proxmoxer. Deliberately narrow: its
# ConnectTimeout / ConnectionError also cover a connection that was never
# established, and an API error carrying a status means the node answered.
# Marking those 'unknown' would cry wolf on every unreachable node.
_UNDETERMINED_ERRORS = (
    requests.exceptions.ReadTimeout,
    requests.exceptions.ChunkedEncodingError,
)


# Long enough to carry the remediation sentence. These messages teach the
# caller what to do instead, and that clause comes last — a 300-char cap cut
# it off silently on every refusal long enough to need one.
_ERROR_MAX = 800


def _safe_error(exc: Exception, tool: str) -> str:
    """Return an agent-safe error string; log full detail server-side only."""
    logger.error("Tool %s failed", tool, exc_info=True)
    _passthrough = (
        ValueError,
        FileNotFoundError,
        KeyError,
        PermissionError,
        TimeoutError,
        ConnectionError,
        VMNotFoundError,
        NodeRequiredError,
        ContainerNotFoundError,
        # The node's own reason a task failed ("start failed: QEMU exited with
        # code 1") IS the diagnostic. Collapsing it to "TaskFailed: operation
        # failed." throws away the only sentence that tells the operator what
        # to fix — the same defect as truncating a remediation hint away.
        TaskFailed,
    )
    if isinstance(exc, _passthrough):
        return sanitize(str(exc), _ERROR_MAX)
    return f"{type(exc).__name__}: operation failed."


def tool_errors(shape: str = "dict") -> Callable:
    """Wrap a tool body in the canonical try/except → ``_safe_error`` pattern.

    Place this *between* ``@governed_tool`` and the function so the audit
    decorator and MCPServer still see the original signature.
    """

    def decorator(func: Callable) -> Callable:
        name = func.__name__

        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            try:
                return func(*args, **kwargs)
            except Exception as e:  # noqa: BLE001 — sanitised below
                msg = _safe_error(e, name)
                payload = {"error": msg, "hint": _DOCTOR_HINT}
                # Flatten the exception into a dict and its type is gone
                # for good — so classify here, while it is still known,
                # whether the operation may nonetheless have taken effect.
                unknown = isinstance(e, _UNDETERMINED_ERRORS)
                if unknown:
                    payload = mark_unknown(payload)
                if shape == "list":
                    return ExecutionErrorList([payload])
                if shape == "str":
                    text = f"Error: {msg} {_DOCTOR_HINT}"
                    if unknown:
                        text += f" {payload['note']}"
                    return ExecutionErrorText(text, unknown=unknown)
                return payload

        return wrapper

    return decorator


mcp = OutcomeMCPServer(
    "proxmox-aiops",
    version=__version__,
    instructions=(
        "Proxmox VE operations: QEMU VM lifecycle (list/get/config, "
        "start/stop/shutdown/reboot, reconfigure, clone, delete, migrate), "
        "snapshots (create/delete/list/rollback), LXC containers (list/start/stop), "
        "cluster/nodes + async task polling, and storage listing. Every tool runs "
        "through the proxmox-aiops governance harness (audit / budget / risk-tier / "
        "undo)."
    ),
)

_conn_mgr: Optional[ConnectionManager] = None


def _get_connection(target: Optional[str] = None) -> Any:
    """Return a proxmoxer connection, lazily initialising the manager."""
    global _conn_mgr  # noqa: PLW0603
    if _conn_mgr is None:
        config_path_str = os.environ.get("PROXMOX_AIOPS_CONFIG")
        config_path = Path(config_path_str) if config_path_str else None
        _conn_mgr = ConnectionManager(load_config(config_path))
    return _conn_mgr.connect(target)

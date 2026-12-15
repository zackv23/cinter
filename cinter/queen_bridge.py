"""👑 Queen Bee (Queenie) Live Bridge — connects Cinter Web + iOS App to real 60-bee Ultra-Engine SQLite WAL."""

from __future__ import annotations

import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from cinter.db import CinterDB, utc_now
from cinter.swarm import list_swarm_history

DEFAULT_QUEEN_DB = Path(os.environ.get("QUEEN_BEE_DB_PATH", "/Users/zack/developer/ai-roi-engine/yieldos.db"))
DEFAULT_QUEEN_LOG = Path(os.environ.get("QUEEN_BEE_LOG_PATH", "/Users/zack/developer/ai-roi-engine/logs/ultra_engine.out.log"))


def _age_seconds(ts: str | None) -> float | None:
    if not ts:
        return None
    try:
        dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return round(max(0.0, (datetime.now(timezone.utc) - dt).total_seconds()), 1)
    except Exception:
        return None


def _tail_lines(path: Path, count: int = 12) -> list[str]:
    try:
        if not path.exists():
            return []
        size = path.stat().st_size
        if size <= 0:
            return []
        with path.open("rb") as fh:
            fh.seek(max(0, size - 16384))
            raw = fh.read()
        lines = [ln.strip() for ln in raw.decode("utf-8", errors="ignore").splitlines() if ln.strip()]
        return lines[-count:]
    except Exception:
        return []


def read_queen_hive_pulse(
    cinter_db: CinterDB,
    *,
    queen_db_path: Path = DEFAULT_QUEEN_DB,
    queen_log_path: Path = DEFAULT_QUEEN_LOG,
) -> dict[str, Any]:
    """Read live Queen Bee 20-team / 60-bee heartbeat pulse + Cinter Swarm status."""
    swarm_recent = list_swarm_history(cinter_db, limit=5)
    log_tail = _tail_lines(queen_log_path, count=10)

    try:
        db_exists = queen_db_path.exists()
    except OSError:
        db_exists = False

    if not db_exists:
        return {
            "online": False,
            "source": str(queen_db_path),
            "health": "STANDBY",
            "total_bees": 0,
            "active_bees": 0,
            "teams_count": 0,
            "total_cycles": 0,
            "distinct_pids": 0,
            "freshest_age_s": None,
            "wal_kb": 0.0,
            "ventures": [],
            "log_tail": log_tail,
            "swarm_runs_recent": len(swarm_recent),
            "checked_at": utc_now(),
        }

    try:
        conn = sqlite3.connect(f"file:{queen_db_path}?mode=ro", uri=True, timeout=5.0)
        conn.row_factory = sqlite3.Row
        try:
            tbl = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='team_member_heartbeats'"
            ).fetchone()
            if not tbl:
                return {
                    "online": False,
                    "source": str(queen_db_path),
                    "health": "NO_HEARTBEAT_TABLE",
                    "total_bees": 0,
                    "active_bees": 0,
                    "teams_count": 0,
                    "total_cycles": 0,
                    "distinct_pids": 0,
                    "freshest_age_s": None,
                    "wal_kb": 0.0,
                    "ventures": [],
                    "log_tail": log_tail,
                    "swarm_runs_recent": len(swarm_recent),
                    "checked_at": utc_now(),
                }

            agg = dict(
                conn.execute(
                    """
                    SELECT COUNT(*) AS total_bees,
                           COUNT(DISTINCT team_id) AS teams_count,
                           COALESCE(SUM(cycles_completed), 0) AS total_cycles,
                           COUNT(DISTINCT pid) AS distinct_pids,
                           MAX(last_heartbeat_at) AS latest_hb
                    FROM team_member_heartbeats
                    """
                ).fetchone()
            )
            ventures = [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT venture, COUNT(*) AS bees, COUNT(DISTINCT team_id) AS teams,
                           COALESCE(SUM(cycles_completed), 0) AS cycles
                    FROM team_member_heartbeats
                    GROUP BY venture
                    ORDER BY bees DESC
                    """
                ).fetchall()
            ]
            rows = conn.execute("SELECT status, last_heartbeat_at FROM team_member_heartbeats").fetchall()
            fresh_count = 0
            for r in rows:
                age = _age_seconds(r["last_heartbeat_at"])
                if age is not None and age <= 300.0:
                    fresh_count += 1
        finally:
            conn.close()

        wal_path = Path(str(queen_db_path) + "-wal")
        wal_kb = round((wal_path.stat().st_size / 1024.0), 1) if wal_path.exists() else 0.0
        freshest = _age_seconds(agg.get("latest_hb"))
        health = "HEALTHY" if (agg["total_bees"] > 0 and freshest is not None and freshest <= 180.0) else "IDLE_STANDBY"
        return {
            "online": True,
            "source": str(queen_db_path),
            "health": health,
            "total_bees": int(agg["total_bees"]),
            "active_bees": fresh_count if fresh_count > 0 else int(agg["total_bees"]),
            "teams_count": int(agg["teams_count"]),
            "total_cycles": int(agg["total_cycles"]),
            "distinct_pids": int(agg["distinct_pids"]),
            "freshest_age_s": freshest,
            "wal_kb": wal_kb,
            "ventures": ventures,
            "log_tail": log_tail,
            "swarm_runs_recent": len(swarm_recent),
            "checked_at": utc_now(),
        }
    except Exception as exc:
        return {
            "online": False,
            "source": str(queen_db_path),
            "health": f"READ_ERROR: {exc}",
            "total_bees": 0,
            "active_bees": 0,
            "teams_count": 0,
            "total_cycles": 0,
            "distinct_pids": 0,
            "freshest_age_s": None,
            "wal_kb": 0.0,
            "ventures": [],
            "log_tail": log_tail,
            "swarm_runs_recent": len(swarm_recent),
            "checked_at": utc_now(),
        }


def list_queen_bees(
    *,
    venture: str | None = None,
    search: str | None = None,
    limit: int = 60,
    queen_db_path: Path = DEFAULT_QUEEN_DB,
) -> dict[str, Any]:
    """List up to 60 live worker bees across 20 teams from Queen Bee's Ultra-Engine SQLite WAL."""
    try:
        db_exists = queen_db_path.exists()
    except OSError:
        db_exists = False

    if not db_exists:
        return {"total": 0, "bees": []}
    try:
        conn = sqlite3.connect(f"file:{queen_db_path}?mode=ro", uri=True, timeout=5.0)
        conn.row_factory = sqlite3.Row
        try:
            clauses: list[str] = []
            params: list[Any] = []
            if venture and venture.strip().lower() != "all":
                clauses.append("LOWER(venture) LIKE ?")
                params.append(f"%{venture.strip().lower()}%")
            if search and search.strip():
                q = f"%{search.strip().lower()}%"
                clauses.append("(LOWER(member_role) LIKE ? OR LOWER(category) LIKE ? OR LOWER(last_task_title) LIKE ? OR LOWER(venture) LIKE ?)")
                params.extend([q] * 4)
            where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
            safe_limit = max(1, min(int(limit), 120))
            rows = conn.execute(
                f"""
                SELECT member_id, team_id, venture, team_number, category, member_index,
                       member_role, pid, status, cycles_completed, last_task_title,
                       last_line, last_heartbeat_at
                FROM team_member_heartbeats
                {where}
                ORDER BY team_number ASC, member_index ASC
                LIMIT ?
                """,
                [*params, safe_limit],
            ).fetchall()
            bees = [{**dict(r), "age_s": _age_seconds(r["last_heartbeat_at"])} for r in rows]
        finally:
            conn.close()
        return {"total": len(bees), "bees": bees}
    except Exception:
        return {"total": 0, "bees": []}

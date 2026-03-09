"""
Hybrid Database Manager for Calendar Notes & Analytics
------------------------------------------------------
• Online  → MongoDB Atlas (primary)
• Offline → SQLite  (local fallback)
• Auto-sync SQLite → MongoDB when internet is restored.

All public methods mirror the DatabaseManager interface so
the rest of the application does NOT need to change.
"""

import sqlite3
import threading
import socket
import time
import json
import os
from datetime import datetime
from typing import Optional, List, Dict, Any

from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError
from bson import ObjectId

# ─────────────────────────────────────────────────────────────────────────────
# Constants
# ─────────────────────────────────────────────────────────────────────────────
MONGO_URI = (
    "mongodb+srv://manankamboj66_db_user:HeZJf1a7BKEQq3IF"
    "@globaldb.jmzxyvp.mongodb.net/?appName=GlobalDB"
)
SQLITE_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "local_cache.db"
)
CONNECTIVITY_CHECK_HOST = "8.8.8.8"
CONNECTIVITY_CHECK_PORT = 53
CONNECTIVITY_TIMEOUT = 2          # seconds per probe
POLL_INTERVAL = 10                # seconds between connectivity checks


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────
def _check_internet() -> bool:
    """Return True if internet is reachable (DNS probe to Google)."""
    try:
        socket.setdefaulttimeout(CONNECTIVITY_TIMEOUT)
        socket.socket(socket.AF_INET, socket.SOCK_STREAM).connect(
            (CONNECTIVITY_CHECK_HOST, CONNECTIVITY_CHECK_PORT)
        )
        return True
    except OSError:
        return False


# ─────────────────────────────────────────────────────────────────────────────
# SQLite local store
# ─────────────────────────────────────────────────────────────────────────────
class _SQLiteStore:
    """Thin wrapper around the local SQLite database."""

    def __init__(self, path: str = SQLITE_PATH):
        self._path = path
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._lock = threading.RLock()  # re-entrant: methods may call each other
        self._init_schema()

    # ------------------------------------------------------------------
    # Schema
    # ------------------------------------------------------------------
    def _init_schema(self):
        with self._lock:
            cur = self._conn.cursor()
            cur.executescript("""
                CREATE TABLE IF NOT EXISTS checkbox_types (
                    id          TEXT PRIMARY KEY,
                    name        TEXT NOT NULL,
                    color       TEXT DEFAULT '#007ACC',
                    category    TEXT DEFAULT 'General',
                    created_at  TEXT,
                    synced      INTEGER DEFAULT 0
                );

                CREATE TABLE IF NOT EXISTS days (
                    id          TEXT PRIMARY KEY,
                    date        TEXT UNIQUE NOT NULL,
                    notes       TEXT DEFAULT '',
                    created_at  TEXT,
                    updated_at  TEXT,
                    synced      INTEGER DEFAULT 0
                );

                CREATE TABLE IF NOT EXISTS checkboxes (
                    id                 TEXT PRIMARY KEY,
                    day_date           TEXT NOT NULL,
                    checkbox_type_id   TEXT NOT NULL,
                    checked            INTEGER DEFAULT 0,
                    time               TEXT,
                    notes              TEXT,
                    synced             INTEGER DEFAULT 0
                );

                CREATE TABLE IF NOT EXISTS sync_log (
                    id         INTEGER PRIMARY KEY AUTOINCREMENT,
                    table_name TEXT,
                    record_id  TEXT,
                    operation  TEXT,
                    payload    TEXT,
                    synced_at  TEXT
                );
            """)
            self._conn.commit()

    # ------------------------------------------------------------------
    # Checkbox types
    # ------------------------------------------------------------------
    def add_checkbox_type(self, type_id: str, name: str,
                          color: str = "#007ACC",
                          category: str = "General") -> None:
        with self._lock:
            cur = self._conn.cursor()
            now = datetime.now().isoformat()
            cur.execute(
                """INSERT OR IGNORE INTO checkbox_types
                   (id, name, color, category, created_at, synced)
                   VALUES (?, ?, ?, ?, ?, 0)""",
                (type_id, name, color, category, now)
            )
            self._conn.commit()

    def get_checkbox_types(self) -> List[Dict[str, Any]]:
        with self._lock:
            cur = self._conn.cursor()
            cur.execute("SELECT * FROM checkbox_types ORDER BY created_at")
            return [dict(row) for row in cur.fetchall()]

    def mark_type_synced(self, type_id: str):
        with self._lock:
            self._conn.execute(
                "UPDATE checkbox_types SET synced=1 WHERE id=?", (type_id,)
            )
            self._conn.commit()

    def get_unsynced_types(self) -> List[Dict[str, Any]]:
        with self._lock:
            cur = self._conn.cursor()
            cur.execute("SELECT * FROM checkbox_types WHERE synced=0")
            return [dict(row) for row in cur.fetchall()]

    # ------------------------------------------------------------------
    # Day data
    # ------------------------------------------------------------------
    def save_day_data(self, date: str, notes: str,
                      checkboxes: List[Dict[str, Any]]) -> None:
        with self._lock:
            cur = self._conn.cursor()
            now = datetime.now().isoformat()

            # Upsert day
            cur.execute("SELECT id FROM days WHERE date=?", (date,))
            row = cur.fetchone()
            if row:
                day_id = row["id"]
                cur.execute(
                    "UPDATE days SET notes=?, updated_at=?, synced=0 WHERE date=?",
                    (notes, now, date)
                )
            else:
                import uuid
                day_id = str(uuid.uuid4())
                cur.execute(
                    """INSERT INTO days (id, date, notes, created_at, updated_at, synced)
                       VALUES (?, ?, ?, ?, ?, 0)""",
                    (day_id, date, notes, now, now)
                )

            # Replace checkboxes for this day
            cur.execute("DELETE FROM checkboxes WHERE day_date=?", (date,))
            import uuid as _uuid
            for cb in checkboxes:
                cur.execute(
                    """INSERT INTO checkboxes
                       (id, day_date, checkbox_type_id, checked, time, notes, synced)
                       VALUES (?, ?, ?, ?, ?, ?, 0)""",
                    (
                        str(_uuid.uuid4()),
                        date,
                        cb.get("checkbox_type_id", ""),
                        1 if cb.get("checked") else 0,
                        cb.get("time", ""),
                        cb.get("notes", ""),
                    )
                )
            self._conn.commit()

    def get_day_data(self, date: str) -> Dict[str, Any]:
        with self._lock:
            cur = self._conn.cursor()
            cur.execute("SELECT * FROM days WHERE date=?", (date,))
            day_row = cur.fetchone()
            day_data = dict(day_row) if day_row else None

            cur.execute(
                "SELECT * FROM checkboxes WHERE day_date=?", (date,)
            )
            checkboxes = [dict(r) for r in cur.fetchall()]

            # Enrich checkboxes with type info
            types = {t["id"]: t for t in self.get_checkbox_types()}
            for cb in checkboxes:
                tid = cb.get("checkbox_type_id", "")
                if tid in types:
                    cb["name"] = types[tid]["name"]
                    cb["color"] = types[tid]["color"]
                cb["checked"] = bool(cb.get("checked", 0))

            return {"day_data": day_data, "checkboxes": checkboxes}

    def get_unsynced_days(self) -> List[Dict[str, Any]]:
        with self._lock:
            cur = self._conn.cursor()
            cur.execute("SELECT * FROM days WHERE synced=0")
            return [dict(row) for row in cur.fetchall()]

    def get_checkboxes_for_date(self, date: str) -> List[Dict[str, Any]]:
        with self._lock:
            cur = self._conn.cursor()
            cur.execute("SELECT * FROM checkboxes WHERE day_date=?", (date,))
            return [dict(r) for r in cur.fetchall()]

    def mark_day_synced(self, date: str):
        with self._lock:
            self._conn.execute(
                "UPDATE days SET synced=1 WHERE date=?", (date,)
            )
            self._conn.commit()

    def get_analytics_data(self, start_date: str,
                           end_date: str) -> Dict[str, Any]:
        with self._lock:
            cur = self._conn.cursor()
            cur.execute(
                "SELECT * FROM days WHERE date>=? AND date<=?",
                (start_date, end_date)
            )
            days_in_range = [dict(r) for r in cur.fetchall()]

            types = {t["id"]: t for t in self.get_checkbox_types()}
            activity_counts: Dict[str, Any] = {}
            missed_counts: Dict[str, Any]  = {}
            daily_data = []

            for day in days_in_range:
                date = day["date"]
                cur.execute(
                    "SELECT * FROM checkboxes WHERE day_date=?", (date,)
                )
                cbs = [dict(r) for r in cur.fetchall()]
                total = len(cbs)
                completed = sum(1 for cb in cbs if cb.get("checked"))

                daily_data.append({
                    "date": date,
                    "total": total if total > 0 else 1,
                    "completed": completed,
                    "completion_rate": completed / total if total > 0 else 0,
                })

                for cb in cbs:
                    tid = cb.get("checkbox_type_id", "")
                    if tid not in activity_counts:
                        name = types.get(tid, {}).get("name", "Unknown")
                        activity_counts[tid] = {"name": name, "count": 0}
                        missed_counts[tid]   = {"name": name, "count": 0}
                    if cb.get("checked"):
                        activity_counts[tid]["count"] += 1
                    else:
                        missed_counts[tid]["count"] += 1

            daily_data.sort(key=lambda x: x["date"])
            return {
                "most_checked": sorted(
                    activity_counts.values(), key=lambda x: x["count"],
                    reverse=True
                ),
                "least_checked": sorted(
                    missed_counts.values(), key=lambda x: x["count"],
                    reverse=True
                ),
                "daily_completion": daily_data,
            }

    def seed_types_from_mongo(self, types: List[Dict[str, Any]]):
        """Seed local SQLite with checkbox types pulled from MongoDB Atlas."""
        for t in types:
            self.add_checkbox_type(
                t["id"], t["name"], t.get("color", "#007ACC"),
                t.get("category", "General")
            )
            self.mark_type_synced(t["id"])

    def seed_days_from_mongo(self, days: List[Dict[str, Any]]):
        """Seed local SQLite with day records pulled from MongoDB Atlas."""
        for day in days:
            self.save_day_data(
                day["date"], day.get("notes", ""),
                day.get("checkboxes", [])
            )
            self.mark_day_synced(day["date"])


# ─────────────────────────────────────────────────────────────────────────────
# MongoDB helper (wrapped for safety)
# ─────────────────────────────────────────────────────────────────────────────
class _MongoStore:
    def __init__(self, uri: str = MONGO_URI):
        self._uri = uri
        self._client: Optional[MongoClient] = None
        self._db = None

    def connect(self) -> bool:
        try:
            self._client = MongoClient(
                self._uri, serverSelectionTimeoutMS=3000
            )
            self._client.admin.command("ping")
            self._db = self._client["calendar_notes"]
            self._init_indexes()
            return True
        except Exception:
            self._client = None
            self._db = None
            return False

    def _init_indexes(self):
        try:
            self._db["days"].create_index("date", unique=True)
        except Exception:
            pass

    @property
    def checkbox_types(self):
        return self._db["checkbox_types"]

    @property
    def days(self):
        return self._db["days"]

    def is_connected(self) -> bool:
        if self._client is None:
            return False
        try:
            self._client.admin.command("ping")
            return True
        except Exception:
            return False

    # Mirrors of the DatabaseManager methods --------------------------------

    def add_checkbox_type(self, name: str, color: str = "#007ACC",
                          category: str = "General") -> str:
        result = self.checkbox_types.insert_one({
            "name": name,
            "color": color,
            "category": category,
            "created_at": datetime.now(),
        })
        return str(result.inserted_id)

    def get_checkbox_types(self) -> List[Dict[str, Any]]:
        results = list(self.checkbox_types.find())
        for r in results:
            r["id"] = str(r["_id"])
        return results

    def get_day_data(self, date: str) -> Dict[str, Any]:
        day_doc = self.days.find_one({"date": date})
        types_list = self.get_checkbox_types()
        types_map = {t["id"]: t for t in types_list}

        day_data = None
        checkboxes = []

        if day_doc:
            day_data = {
                "id": str(day_doc["_id"]),
                "date": day_doc["date"],
                "notes": day_doc.get("notes", ""),
                "created_at": day_doc.get("created_at"),
                "updated_at": day_doc.get("updated_at"),
            }
            for cb in day_doc.get("checkboxes", []):
                tid = cb.get("checkbox_type_id")
                if tid in types_map:
                    cb["name"] = types_map[tid]["name"]
                    cb["color"] = types_map[tid]["color"]
                checkboxes.append(cb)

        return {"day_data": day_data, "checkboxes": checkboxes}

    def save_day_data(self, date: str, notes: str,
                      checkboxes_data: List[Dict[str, Any]]):
        now = datetime.now()
        self.days.update_one(
            {"date": date},
            {
                "$set": {
                    "notes": notes,
                    "checkboxes": checkboxes_data,
                    "updated_at": now,
                },
                "$setOnInsert": {"created_at": now},
            },
            upsert=True,
        )

    def get_analytics_data(self, start_date: str,
                           end_date: str) -> Dict[str, Any]:
        days_in_range = list(
            self.days.find({"date": {"$gte": start_date, "$lte": end_date}})
        )
        activity_counts: Dict[str, Any] = {}
        missed_counts: Dict[str, Any]  = {}

        for day in days_in_range:
            for cb in day.get("checkboxes", []):
                tid = cb.get("checkbox_type_id")
                if tid not in activity_counts:
                    type_doc = self.checkbox_types.find_one(
                        {"_id": ObjectId(tid)}
                    )
                    name = type_doc["name"] if type_doc else "Unknown"
                    activity_counts[tid] = {"name": name, "count": 0}
                    missed_counts[tid]   = {"name": name, "count": 0}
                if cb.get("checked"):
                    activity_counts[tid]["count"] += 1
                else:
                    missed_counts[tid]["count"] += 1

        daily_data = []
        for day in days_in_range:
            cbs = day.get("checkboxes", [])
            total = len(cbs)
            completed = sum(1 for cb in cbs if cb.get("checked"))
            daily_data.append({
                "date": day["date"],
                "total": total if total > 0 else 1,
                "completed": completed,
                "completion_rate": completed / total if total > 0 else 0,
            })
        daily_data.sort(key=lambda x: x["date"])

        return {
            "most_checked": sorted(
                activity_counts.values(), key=lambda x: x["count"],
                reverse=True
            ),
            "least_checked": sorted(
                missed_counts.values(), key=lambda x: x["count"],
                reverse=True
            ),
            "daily_completion": daily_data,
        }

    def seed_defaults_if_empty(self):
        if self.checkbox_types.count_documents({}) == 0:
            defaults = [
                {"name": "Exercise",   "color": "#4CAF50", "category": "Health"},
                {"name": "Reading",    "color": "#2196F3", "category": "Personal"},
                {"name": "Coding",     "color": "#9C27B0", "category": "Work"},
                {"name": "Meditation", "color": "#FF9800", "category": "Health"},
            ]
            for d in defaults:
                self.add_checkbox_type(d["name"], d["color"], d["category"])


# ─────────────────────────────────────────────────────────────────────────────
# HybridDatabaseManager  ← main public API
# ─────────────────────────────────────────────────────────────────────────────
class HybridDatabaseManager:
    """
    Drop-in replacement for DatabaseManager.

    • Uses MongoDB Atlas when internet is available.
    • Falls back to SQLite when offline.
    • Automatically syncs SQLite → MongoDB when reconnected.
    • Emits status changes via an optional callback:
          on_status_change(is_online: bool, pending_sync: int)
    """

    def __init__(self,
                 connection_string: str = MONGO_URI,
                 on_status_change=None):
        self._mongo_uri = connection_string
        self._on_status_change = on_status_change

        self._sqlite = _SQLiteStore()
        self._mongo  = _MongoStore(connection_string)

        self._is_online   = False
        self._sync_lock   = threading.Lock()
        self._stop_event  = threading.Event()

        # Try to connect immediately
        self._attempt_mongo_connect()

        # Background polling thread
        self._poller = threading.Thread(
            target=self._connectivity_loop, daemon=True
        )
        self._poller.start()

    # ------------------------------------------------------------------
    # Internal connectivity management
    # ------------------------------------------------------------------
    def _attempt_mongo_connect(self):
        """Try to establish / verify MongoDB connection."""
        if _check_internet():
            if self._mongo.connect():
                self._mongo.seed_defaults_if_empty()
                was_offline = not self._is_online
                self._is_online = True
                if was_offline:
                    # Seed SQLite from Mongo on first connect
                    self._seed_sqlite_from_mongo()
                self._notify_status()
                return
        self._is_online = False
        self._notify_status()

    def _connectivity_loop(self):
        """Periodically check connectivity and trigger sync on reconnect."""
        while not self._stop_event.is_set():
            time.sleep(POLL_INTERVAL)
            was_online = self._is_online
            self._attempt_mongo_connect()
            # If we just came back online, sync pending writes
            if not was_online and self._is_online:
                self._sync_sqlite_to_mongo()

    def _notify_status(self):
        if self._on_status_change:
            pending = self._count_pending_sync()
            try:
                self._on_status_change(self._is_online, pending)
            except Exception:
                pass

    def _count_pending_sync(self) -> int:
        types = self._sqlite.get_unsynced_types()
        days  = self._sqlite.get_unsynced_days()
        return len(types) + len(days)

    # ------------------------------------------------------------------
    # Sync: SQLite → MongoDB
    # ------------------------------------------------------------------
    def _seed_sqlite_from_mongo(self):
        """Pull all Mongo data into SQLite for offline use."""
        try:
            types = self._mongo.get_checkbox_types()
            self._sqlite.seed_types_from_mongo(types)

            # Pull all days (up to 500 most recent is practical)
            all_days = list(self._mongo.days.find().sort("date", -1).limit(500))
            days_to_seed = []
            for day in all_days:
                days_to_seed.append({
                    "date": day["date"],
                    "notes": day.get("notes", ""),
                    "checkboxes": day.get("checkboxes", []),
                })
            self._sqlite.seed_days_from_mongo(days_to_seed)
        except Exception as e:
            print(f"[HybridDB] Seed from Mongo failed: {e}")

    def _sync_sqlite_to_mongo(self):
        """Push unsynced SQLite records to MongoDB Atlas."""
        with self._sync_lock:
            if not self._is_online:
                return

            # Sync checkbox types
            for t in self._sqlite.get_unsynced_types():
                try:
                    existing = self._mongo.checkbox_types.find_one(
                        {"name": t["name"]}
                    )
                    if not existing:
                        self._mongo.add_checkbox_type(
                            t["name"], t.get("color", "#007ACC"),
                            t.get("category", "General")
                        )
                    self._sqlite.mark_type_synced(t["id"])
                except Exception as e:
                    print(f"[HybridDB] Type sync failed for {t['name']}: {e}")

            # Sync day records
            for day in self._sqlite.get_unsynced_days():
                date = day["date"]
                try:
                    checkboxes = self._sqlite.get_checkboxes_for_date(date)
                    # Convert sqlite booleans
                    for cb in checkboxes:
                        cb["checked"] = bool(cb.get("checked", 0))
                    self._mongo.save_day_data(
                        date, day.get("notes", ""), checkboxes
                    )
                    self._sqlite.mark_day_synced(date)
                except Exception as e:
                    print(f"[HybridDB] Day sync failed for {date}: {e}")

            self._notify_status()

    # ------------------------------------------------------------------
    # Public API  (same surface as DatabaseManager)
    # ------------------------------------------------------------------
    @property
    def is_online(self) -> bool:
        return self._is_online

    def add_checkbox_type(self, name: str, color: str = "#007ACC",
                          category: str = "General"):
        """Add a new checkbox type to the active backend (both stores)."""
        import uuid
        local_id = str(uuid.uuid4())

        # Always write locally first
        self._sqlite.add_checkbox_type(local_id, name, color, category)

        if self._is_online:
            try:
                mongo_id = self._mongo.add_checkbox_type(name, color, category)
                # Use the Mongo _id as canonical; update local record
                self._sqlite.mark_type_synced(local_id)
            except Exception as e:
                print(f"[HybridDB] Mongo add_checkbox_type failed: {e}")

    def get_checkbox_types(self) -> List[Dict[str, Any]]:
        if self._is_online:
            try:
                return self._mongo.get_checkbox_types()
            except Exception:
                pass
        return self._sqlite.get_checkbox_types()

    def get_day_data(self, date: str) -> Dict[str, Any]:
        if self._is_online:
            try:
                return self._mongo.get_day_data(date)
            except Exception:
                pass
        return self._sqlite.get_day_data(date)

    def save_day_data(self, date: str, notes: str,
                      checkboxes_data: List[Dict[str, Any]]):
        """Save to both stores; SQLite is always written, Mongo only if online."""
        # Always persist locally
        self._sqlite.save_day_data(date, notes, checkboxes_data)

        if self._is_online:
            try:
                self._mongo.save_day_data(date, notes, checkboxes_data)
                self._sqlite.mark_day_synced(date)
            except Exception as e:
                print(f"[HybridDB] Mongo save_day_data failed: {e}")
                # Remains unsynced in SQLite — will be pushed on reconnect

    def get_analytics_data(self, start_date: str,
                           end_date: str) -> Dict[str, Any]:
        if self._is_online:
            try:
                return self._mongo.get_analytics_data(start_date, end_date)
            except Exception:
                pass
        return self._sqlite.get_analytics_data(start_date, end_date)

    def manual_sync(self) -> str:
        """
        Trigger a manual sync.  Returns a human-readable status message.
        """
        if not self._is_online:
            # Re-probe connection first
            self._attempt_mongo_connect()
        if not self._is_online:
            return "❌ No internet connection. Data will sync automatically when back online."
        self._sync_sqlite_to_mongo()
        pending = self._count_pending_sync()
        if pending == 0:
            return "✅ All data synced to MongoDB Atlas successfully."
        return f"⚠️  Sync partial: {pending} record(s) still pending."

    def shutdown(self):
        """Stop the background polling thread gracefully."""
        self._stop_event.set()

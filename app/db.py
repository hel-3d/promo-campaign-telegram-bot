import aiosqlite
from typing import Optional

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    started_at TEXT,
    photo_file_id TEXT,
    photo_ok INTEGER DEFAULT 0,
    subscribed_ok INTEGER DEFAULT 0,
    promo_code TEXT,
    promo_tier INTEGER,
    promo_given_at TEXT
);

CREATE TABLE IF NOT EXISTS promo_codes (
    code TEXT PRIMARY KEY,
    tier INTEGER NOT NULL,          -- 10/15/20
    is_used INTEGER DEFAULT 0,
    used_by INTEGER,
    used_at TEXT
);
"""

class Database:
    def __init__(self, path: str):
        self.path = path
        self._conn: Optional[aiosqlite.Connection] = None

    async def connect(self) -> None:
        self._conn = await aiosqlite.connect(self.path)
        await self._conn.execute("PRAGMA journal_mode=WAL;")
        await self._conn.executescript(SCHEMA_SQL)
        await self._conn.commit()

    async def close(self) -> None:
        if self._conn:
            await self._conn.close()
            self._conn = None

    @property
    def conn(self) -> aiosqlite.Connection:
        if not self._conn:
            raise RuntimeError("DB is not connected")
        return self._conn

    async def upsert_user_start(self, user_id: int, iso_ts: str) -> None:
        await self.conn.execute(
            """
            INSERT INTO users(user_id, started_at)
            VALUES(?, ?)
            ON CONFLICT(user_id) DO UPDATE SET started_at=excluded.started_at
            """,
            (user_id, iso_ts),
        )
        await self.conn.commit()

    async def save_photo(self, user_id: int, file_id: str, photo_ok: bool) -> None:
        await self.conn.execute(
            """
            INSERT INTO users(user_id, photo_file_id, photo_ok)
            VALUES(?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET photo_file_id=excluded.photo_file_id, photo_ok=excluded.photo_ok
            """,
            (user_id, file_id, 1 if photo_ok else 0),
        )
        await self.conn.commit()

    async def set_subscribed(self, user_id: int, subscribed_ok: bool) -> None:
        await self.conn.execute(
            """
            INSERT INTO users(user_id, subscribed_ok)
            VALUES(?, ?)
            ON CONFLICT(user_id) DO UPDATE SET subscribed_ok=excluded.subscribed_ok
            """,
            (user_id, 1 if subscribed_ok else 0),
        )
        await self.conn.commit()

    async def get_user_flags(self, user_id: int) -> tuple[bool, bool, Optional[str]]:
        cur = await self.conn.execute(
            "SELECT photo_ok, subscribed_ok, promo_code FROM users WHERE user_id=?",
            (user_id,),
        )
        row = await cur.fetchone()
        await cur.close()
        if not row:
            return (False, False, None)
        return (bool(row[0]), bool(row[1]), row[2])

    async def promo_exists(self) -> bool:
        cur = await self.conn.execute("SELECT COUNT(1) FROM promo_codes")
        n = (await cur.fetchone())[0]
        await cur.close()
        return n > 0

    async def add_promo_code(self, code: str, tier: int) -> None:
        await self.conn.execute(
            "INSERT OR IGNORE INTO promo_codes(code, tier, is_used) VALUES(?, ?, 0)",
            (code.strip(), tier),
        )

    async def bulk_add_promo_codes(self, codes: list[str], tier: int) -> int:
        added = 0
        for c in codes:
            c = c.strip()
            if not c:
                continue
            await self.add_promo_code(c, tier)
            added += 1
        await self.conn.commit()
        return added

    async def count_unused(self, tier: int) -> int:
        cur = await self.conn.execute(
            "SELECT COUNT(1) FROM promo_codes WHERE tier=? AND is_used=0",
            (tier,),
        )
        n = (await cur.fetchone())[0]
        await cur.close()
        return n

    async def give_next_promo_code(self, user_id: int, tier: int, iso_ts: str) -> Optional[str]:
        """
        Атомарно берёт следующий неиспользованный код нужного tier и помечает его использованным.
        Защита от гонок.
        """
        await self.conn.execute("BEGIN IMMEDIATE")
        try:
            cur = await self.conn.execute(
                """
                SELECT code FROM promo_codes
                WHERE tier=? AND is_used=0
                ORDER BY RANDOM()
                LIMIT 1
                """,
                (tier,),
            )
            row = await cur.fetchone()
            await cur.close()
            if not row:
                await self.conn.execute("ROLLBACK")
                return None

            code = row[0]

            await self.conn.execute(
                """
                UPDATE promo_codes
                SET is_used=1, used_by=?, used_at=?
                WHERE code=? AND is_used=0
                """,
                (user_id, iso_ts, code),
            )

            await self.conn.execute(
                """
                UPDATE users
                SET promo_code=?, promo_tier=?, promo_given_at=?
                WHERE user_id=?
                """,
                (code, tier, iso_ts, user_id),
            )

            await self.conn.commit()
            return code
        except Exception:
            await self.conn.execute("ROLLBACK")
            raise
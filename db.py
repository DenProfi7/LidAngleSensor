import aiosqlite
from config import DB_PATH


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("PRAGMA foreign_keys = ON;")
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_id INTEGER UNIQUE,
                order_type TEXT NOT NULL DEFAULT 'GTC',
                margin TEXT NOT NULL DEFAULT 'CROSS',
                leverage INTEGER NOT NULL DEFAULT 10
            );
            """
        )

        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS accounts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                api_key TEXT NOT NULL,
                api_secret TEXT NOT NULL,
                proxy TEXT,
                proxy_enabled INTEGER NOT NULL DEFAULT 1,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );
            """
        )

        await db.commit()


async def get_or_create_user(telegram_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT id FROM users WHERE telegram_id = ?;", (telegram_id,))
        row = await cur.fetchone()
        if row:
            return row[0]

        cur = await db.execute("INSERT INTO users (telegram_id) VALUES (?);", (telegram_id,))
        await db.commit()
        return cur.lastrowid


async def add_account(user_id: int, name: str, api_key: str, api_secret: str, proxy: str | None):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """
            INSERT INTO accounts (user_id, name, api_key, api_secret, proxy, proxy_enabled)
            VALUES (?, ?, ?, ?, ?, 1);
            """,
            (user_id, name, api_key, api_secret, proxy),
        )
        await db.commit()


async def get_accounts(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            """
            SELECT id, name, proxy_enabled, proxy
            FROM accounts
            WHERE user_id = ?
            ORDER BY id;
            """,
            (user_id,),
        )
        return await cur.fetchall()


async def get_account(user_id: int, acc_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            """
            SELECT id, name, proxy_enabled, proxy, api_key, api_secret
            FROM accounts
            WHERE id = ? AND user_id = ?;
            """,
            (acc_id, user_id),
        )
        return await cur.fetchone()


async def update_account_proxy(user_id: int, acc_id: int, proxy: str | None):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """
            UPDATE accounts
            SET proxy = ?
            WHERE id = ? AND user_id = ?;
            """,
            (proxy, acc_id, user_id),
        )
        await db.commit()


async def set_proxy_enabled(user_id: int, acc_id: int, value: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """
            UPDATE accounts
            SET proxy_enabled = ?
            WHERE id = ? AND user_id = ?;
            """,
            (value, acc_id, user_id),
        )
        await db.commit()


async def delete_account(user_id: int, acc_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM accounts WHERE id = ? AND user_id = ?;", (acc_id, user_id))
        await db.commit()


async def get_order_type(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT order_type FROM users WHERE id = ?;", (user_id,))
        row = await cur.fetchone()
        return row[0] if row else "GTC"


async def set_order_type(user_id: int, order_type: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET order_type = ? WHERE id = ?;", (order_type, user_id))
        await db.commit()


async def get_margin(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT margin FROM users WHERE id = ?;", (user_id,))
        row = await cur.fetchone()
        return row[0] if row else "CROSS"


async def set_margin(user_id: int, margin: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET margin = ? WHERE id = ?;", (margin, user_id))
        await db.commit()


async def get_leverage(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT leverage FROM users WHERE id = ?;", (user_id,))
        row = await cur.fetchone()
        return int(row[0]) if row else 10


async def set_leverage(user_id: int, leverage: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET leverage = ? WHERE id = ?;", (leverage, user_id))
        await db.commit()

import aiosqlite
from config import DATABASE_PATH


async def init_db():
    """데이터베이스 초기화 및 테이블 생성"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        # 개인 업무 테이블
        await db.execute("""
            CREATE TABLE IF NOT EXISTS personal_tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                title TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # 개인 마감 테이블
        await db.execute("""
            CREATE TABLE IF NOT EXISTS personal_deadlines (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                title TEXT NOT NULL,
                deadline DATE NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # 메시지 추적 테이블
        await db.execute("""
            CREATE TABLE IF NOT EXISTS tracked_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                message_type TEXT NOT NULL,
                channel_id TEXT NOT NULL,
                message_id TEXT NOT NULL,
                UNIQUE(message_type, channel_id)
            )
        """)

        await db.commit()


# 개인 업무 CRUD
async def add_personal_task(user_id: str, title: str) -> int:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        cursor = await db.execute(
            "INSERT INTO personal_tasks (user_id, title) VALUES (?, ?)",
            (user_id, title)
        )
        await db.commit()
        return cursor.lastrowid


async def get_personal_tasks(user_id: str = None) -> list:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        if user_id:
            cursor = await db.execute(
                "SELECT * FROM personal_tasks WHERE user_id = ? ORDER BY created_at",
                (user_id,)
            )
        else:
            cursor = await db.execute(
                "SELECT * FROM personal_tasks ORDER BY user_id, created_at"
            )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]


async def update_personal_task(task_id: int, user_id: str, title: str):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            "UPDATE personal_tasks SET user_id = ?, title = ? WHERE id = ?",
            (user_id, title, task_id)
        )
        await db.commit()


async def delete_personal_task(task_id: int):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute("DELETE FROM personal_tasks WHERE id = ?", (task_id,))
        await db.commit()


# 개인 마감 CRUD
async def add_personal_deadline(user_id: str, title: str, deadline: str) -> int:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        cursor = await db.execute(
            "INSERT INTO personal_deadlines (user_id, title, deadline) VALUES (?, ?, ?)",
            (user_id, title, deadline)
        )
        await db.commit()
        return cursor.lastrowid


async def get_personal_deadlines(user_id: str = None) -> list:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        if user_id:
            cursor = await db.execute(
                "SELECT * FROM personal_deadlines WHERE user_id = ? ORDER BY deadline",
                (user_id,)
            )
        else:
            cursor = await db.execute(
                "SELECT * FROM personal_deadlines ORDER BY user_id, deadline"
            )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]


async def update_personal_deadline(deadline_id: int, user_id: str, title: str, deadline: str):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            "UPDATE personal_deadlines SET user_id = ?, title = ?, deadline = ? WHERE id = ?",
            (user_id, title, deadline, deadline_id)
        )
        await db.commit()


async def delete_personal_deadline(deadline_id: int):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute("DELETE FROM personal_deadlines WHERE id = ?", (deadline_id,))
        await db.commit()


# 메시지 추적 CRUD
async def save_tracked_message(message_type: str, channel_id: str, message_id: str):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute("""
            INSERT OR REPLACE INTO tracked_messages (message_type, channel_id, message_id)
            VALUES (?, ?, ?)
        """, (message_type, channel_id, message_id))
        await db.commit()


async def get_tracked_message(message_type: str, channel_id: str = None) -> dict | None:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        if channel_id:
            cursor = await db.execute(
                "SELECT * FROM tracked_messages WHERE message_type = ? AND channel_id = ?",
                (message_type, channel_id)
            )
        else:
            cursor = await db.execute(
                "SELECT * FROM tracked_messages WHERE message_type = ?",
                (message_type,)
            )
        row = await cursor.fetchone()
        return dict(row) if row else None


async def delete_tracked_message(message_type: str, channel_id: str):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            "DELETE FROM tracked_messages WHERE message_type = ? AND channel_id = ?",
            (message_type, channel_id)
        )
        await db.commit()


async def clear_tracked_messages():
    """모든 추적 메시지 삭제 (재스캔 전)"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute("DELETE FROM tracked_messages")
        await db.commit()


# 백업/복구
async def get_backup_data() -> dict:
    """백업용 데이터 추출"""
    tasks = await get_personal_tasks()
    deadlines = await get_personal_deadlines()
    return {
        "personal_tasks": tasks,
        "personal_deadlines": deadlines
    }


async def restore_from_backup(data: dict):
    """백업 데이터에서 복구"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        # 기존 데이터 삭제
        await db.execute("DELETE FROM personal_tasks")
        await db.execute("DELETE FROM personal_deadlines")

        # 복구
        for task in data.get("personal_tasks", []):
            await db.execute(
                "INSERT INTO personal_tasks (id, user_id, title) VALUES (?, ?, ?)",
                (task["id"], task["user_id"], task["title"])
            )

        for deadline in data.get("personal_deadlines", []):
            await db.execute(
                "INSERT INTO personal_deadlines (id, user_id, title, deadline) VALUES (?, ?, ?, ?)",
                (deadline["id"], deadline["user_id"], deadline["title"], deadline["deadline"])
            )

        await db.commit()


async def is_db_empty() -> bool:
    """개인 업무/마감 데이터가 비어있는지 확인"""
    tasks = await get_personal_tasks()
    deadlines = await get_personal_deadlines()
    return len(tasks) == 0 and len(deadlines) == 0

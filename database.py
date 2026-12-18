from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import (
    Boolean, DateTime, ForeignKey, Integer, String, Text,
    UniqueConstraint, func, select, update, delete, inspect,
)
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class BotRecord(Base):
    __tablename__ = "managed_bots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    owner_id: Mapped[str] = mapped_column(String(64), index=True)
    bot_user_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    username: Mapped[str] = mapped_column(String(128), default="")
    display_name: Mapped[str] = mapped_column(String(255), default="")
    platform: Mapped[str] = mapped_column(
        String(32), default="bale", server_default="bale", nullable=False
    )
    encrypted_token: Mapped[str] = mapped_column(Text)
    token_fingerprint: Mapped[str] = mapped_column(String(64), unique=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
    )


class BotUser(Base):
    __tablename__ = "bot_users"
    __table_args__ = (
        UniqueConstraint("bot_id", "user_id", name="uq_bot_user"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    bot_id: Mapped[int] = mapped_column(
        ForeignKey("managed_bots.id", ondelete="CASCADE"),
        index=True,
    )
    user_id: Mapped[str] = mapped_column(String(64))
    first_seen: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
    )
    last_seen: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
    )
    message_count: Mapped[int] = mapped_column(Integer, default=0)


class Database:
    def __init__(self, url: str):
        if url.startswith("postgres://"):
            url = url.replace("postgres://", "postgresql+asyncpg://", 1)
        elif url.startswith("postgresql://"):
            url = url.replace("postgresql://", "postgresql+asyncpg://", 1)

        if url.startswith("sqlite+aiosqlite:///"):
            path = url.replace("sqlite+aiosqlite:///", "", 1)
            if path and path != ":memory:":
                Path(path).parent.mkdir(parents=True, exist_ok=True)

        self.engine = create_async_engine(url, pool_pre_ping=True)
        self.sessions = async_sessionmaker(self.engine, expire_on_commit=False)

    @staticmethod
    def _migrate_schema(connection):
        """Apply additive migrations without dropping existing bot/user data."""
        inspector = inspect(connection)
        if "managed_bots" not in inspector.get_table_names():
            return
        columns = {column["name"] for column in inspector.get_columns("managed_bots")}
        if "platform" not in columns:
            connection.exec_driver_sql(
                "ALTER TABLE managed_bots "
                "ADD COLUMN platform VARCHAR(32) NOT NULL DEFAULT 'bale'"
            )

    async def initialize(self):
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
            await conn.run_sync(self._migrate_schema)

    async def close(self):
        await self.engine.dispose()

    async def list_bots(self, owner_id: str, platform: str | None = None):
        async with self.sessions() as session:
            query = select(BotRecord).where(BotRecord.owner_id == str(owner_id))
            if platform:
                query = query.where(BotRecord.platform == platform)
            rows = await session.scalars(query.order_by(BotRecord.id))
            return list(rows)

    async def bot_counts(self, owner_id: str, platform: str):
        async with self.sessions() as session:
            total = await session.scalar(
                select(func.count()).select_from(BotRecord).where(
                    BotRecord.owner_id == str(owner_id),
                    BotRecord.platform == platform,
                )
            )
            active = await session.scalar(
                select(func.count()).select_from(BotRecord).where(
                    BotRecord.owner_id == str(owner_id),
                    BotRecord.platform == platform,
                    BotRecord.is_active.is_(True),
                )
            )
            return int(total or 0), int(active or 0)

    async def get_bot(self, bot_id: int):
        async with self.sessions() as session:
            return await session.get(BotRecord, bot_id)

    async def add_bot(
        self,
        owner_id,
        me,
        encrypted_token,
        fingerprint,
        limit=10,
        global_limit=100,
        platform="bale",
        active_limit=2,
    ):
        async with self.sessions() as session:
            async with session.begin():
                exists = await session.scalar(
                    select(BotRecord).where(
                        BotRecord.token_fingerprint == fingerprint
                    )
                )
                if exists:
                    return False, "این توکن قبلاً ثبت شده است.", None

                count = await session.scalar(
                    select(func.count())
                    .select_from(BotRecord)
                    .where(
                        BotRecord.owner_id == str(owner_id),
                        BotRecord.platform == platform,
                    )
                )
                if int(count or 0) >= limit:
                    return False, "هر کاربر در این پلتفرم فقط می‌تواند ۲ ربات داشته باشد.", None

                user_active_count = await session.scalar(
                    select(func.count())
                    .select_from(BotRecord)
                    .where(
                        BotRecord.owner_id == str(owner_id),
                        BotRecord.platform == platform,
                        BotRecord.is_active.is_(True),
                    )
                )
                if int(user_active_count or 0) >= active_limit:
                    return (
                        False,
                        f"حداکثر {active_limit} ربات می‌تواند هم‌زمان فعال باشد. ابتدا یکی را متوقف کن.",
                        None,
                    )

                active_count = await session.scalar(
                    select(func.count())
                    .select_from(BotRecord)
                    .where(BotRecord.is_active.is_(True))
                )
                if int(active_count or 0) >= global_limit:
                    return (
                        False,
                        f"ظرفیت فعلی ربات‌ساز ({global_limit} ربات روشن) تکمیل است.",
                        None,
                    )

                row = BotRecord(
                    owner_id=str(owner_id),
                    # Platform prefix prevents ID collisions between messengers.
                    bot_user_id=f"{platform}:{me.id}",
                    username=me.username or "",
                    display_name=me.first_name or "",
                    platform=platform,
                    encrypted_token=encrypted_token,
                    token_fingerprint=fingerprint,
                    is_active=True,
                )
                session.add(row)
                await session.flush()
                return True, "ربات ثبت شد.", row.id

    async def set_active(self, bot_id, owner_id, active):
        async with self.sessions() as session:
            result = await session.execute(
                update(BotRecord)
                .where(
                    BotRecord.id == bot_id,
                    BotRecord.owner_id == str(owner_id),
                )
                .values(is_active=active)
            )
            await session.commit()
            return bool(result.rowcount)

    async def delete_bot(self, bot_id, owner_id):
        async with self.sessions() as session:
            await session.execute(
                delete(BotUser).where(BotUser.bot_id == bot_id)
            )
            result = await session.execute(
                delete(BotRecord).where(
                    BotRecord.id == bot_id,
                    BotRecord.owner_id == str(owner_id),
                )
            )
            await session.commit()
            return bool(result.rowcount)

    async def record_message(self, bot_id, user_id):
        now = datetime.now(timezone.utc)
        async with self.sessions() as session:
            async with session.begin():
                row = await session.scalar(
                    select(BotUser).where(
                        BotUser.bot_id == bot_id,
                        BotUser.user_id == str(user_id),
                    )
                )
                if row is None:
                    session.add(
                        BotUser(
                            bot_id=bot_id,
                            user_id=str(user_id),
                            first_seen=now,
                            last_seen=now,
                            message_count=1,
                        )
                    )
                else:
                    row.last_seen = now
                    row.message_count += 1

    async def get_stats(self, bot_id):
        today = datetime.now(timezone.utc).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        async with self.sessions() as session:
            total = await session.scalar(
                select(func.count())
                .select_from(BotUser)
                .where(BotUser.bot_id == bot_id)
            )
            messages = await session.scalar(
                select(func.coalesce(func.sum(BotUser.message_count), 0))
                .where(BotUser.bot_id == bot_id)
            )
            new = await session.scalar(
                select(func.count())
                .select_from(BotUser)
                .where(
                    BotUser.bot_id == bot_id,
                    BotUser.first_seen >= today,
                )
            )
            active = await session.scalar(
                select(func.count())
                .select_from(BotUser)
                .where(
                    BotUser.bot_id == bot_id,
                    BotUser.last_seen >= today,
                )
            )
            return {
                "users": int(total or 0),
                "messages": int(messages or 0),
                "today_new": int(new or 0),
                "active_today": int(active or 0),
            }

    async def user_ids(self, bot_id):
        async with self.sessions() as session:
            rows = await session.scalars(
                select(BotUser.user_id).where(BotUser.bot_id == bot_id)
            )
            return list(rows)

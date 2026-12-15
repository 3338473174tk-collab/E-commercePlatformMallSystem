"""数据库连接与会话管理。"""
from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker, Session

from app.core.config import settings

# 创建数据库引擎
# SQLite 需要 check_same_thread=False 以支持多线程访问
connect_args = {}
if settings.DB_TYPE.lower() == "sqlite":
    connect_args = {"check_same_thread": False}

engine = create_engine(
    settings.database_url,
    connect_args=connect_args,
    pool_pre_ping=True,
    echo=False,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """所有 ORM 模型的基类。"""
    pass


def get_db() -> Generator[Session, None, None]:
    """FastAPI 依赖：提供数据库会话并在请求结束后关闭。"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_database() -> None:
    """创建所有数据表（开发环境便捷入口）。"""
    # 导入所有模型以确保被 Base 注册
    from app import models  # noqa: F401
    Base.metadata.create_all(bind=engine)
    _run_lightweight_migrations()


def _run_lightweight_migrations() -> None:
    """对已存在的表做幂等的列补齐（SQLite 不支持 create_all 自动加列）。"""
    from sqlalchemy import inspect, text

    inspector = inspect(engine)
    if "operation_logs" not in inspector.get_table_names():
        return
    existing = {c["name"] for c in inspector.get_columns("operation_logs")}
    additions = {
        "target": "ALTER TABLE operation_logs ADD COLUMN target VARCHAR(255)",
        "description": "ALTER TABLE operation_logs ADD COLUMN description VARCHAR(500)",
    }
    with engine.begin() as conn:
        for col, sql in additions.items():
            if col not in existing:
                conn.execute(text(sql))

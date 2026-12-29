import os
import time
from contextlib import contextmanager
from pathlib import Path
from threading import RLock

from sqlalchemy import JSON, ForeignKey, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from simulator.virtual_lab import base, build

home = Path(os.getenv("LAB_HOME", ".runtime"))
home.mkdir(parents=True, exist_ok=True)
engine = create_engine("sqlite:///" + str(home / "faculty.sqlite3"))
lock = RLock()


class Base(DeclarativeBase):
    pass


class Lab(Base):
    __tablename__ = "labs"
    mode: Mapped[str] = mapped_column(primary_key=True)
    data: Mapped[dict] = mapped_column(JSON)


class Device(Base):
    __tablename__ = "devices"
    id: Mapped[str] = mapped_column(primary_key=True)
    installation: Mapped[str] = mapped_column(unique=True)
    token: Mapped[str] = mapped_column(unique=True)
    approved: Mapped[bool] = mapped_column(default=False)
    sequence: Mapped[int] = mapped_column(default=0)


class Job(Base):
    __tablename__ = "jobs"
    id: Mapped[str] = mapped_column(primary_key=True)
    pc: Mapped[str] = mapped_column(ForeignKey("devices.id"), index=True)
    kind: Mapped[str]
    practical: Mapped[str]
    created: Mapped[float] = mapped_column(default=time.time)
    expires: Mapped[float]
    state: Mapped[str] = mapped_column(default="Queued", index=True)
    payload: Mapped[dict] = mapped_column(JSON)
    result: Mapped[str] = mapped_column(default="")


class Archive(Base):
    __tablename__ = "archives"
    id: Mapped[int] = mapped_column(primary_key=True)
    mode: Mapped[str] = mapped_column(index=True)
    created: Mapped[float] = mapped_column(default=time.time)
    report: Mapped[dict] = mapped_column(JSON)


class File(Base):
    __tablename__ = "files"
    id: Mapped[int] = mapped_column(primary_key=True)
    pc: Mapped[str] = mapped_column(index=True)
    kind: Mapped[str]
    practical: Mapped[str]
    created: Mapped[float] = mapped_column(default=time.time)
    data: Mapped[dict] = mapped_column(JSON)


@contextmanager
def tx():
    with lock, Session(engine) as db, db.begin():
        yield db


Base.metadata.create_all(engine)
with tx() as db:
    if not db.get(Lab, "real"):
        db.add_all(
            [Lab(mode="real", data=base()), Lab(mode="sim", data=build(scenario=1))]
        )


def jobs(db, pc=None):
    query = select(Job).where(Job.state.in_(["Running", "Queued"]))
    if pc is not None:
        query = query.where(Job.pc == pc)
    return db.scalars(query.order_by(Job.created)).all()

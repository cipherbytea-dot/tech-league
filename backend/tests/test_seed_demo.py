"""Uji seed demo tetap menautkan proyek ke akun peneliti aktif."""

from __future__ import annotations

import importlib.util
import types
from pathlib import Path

import pytest
import sqlalchemy as sa
from conftest import test_settings as make_test_settings

from app.db.base import Base
from app.db.models import Project, Role, Run, User
from app.db.session import build_engine, build_session_factory
from app.services.demo_data import PENELITI_EMAIL, PROJECT_ID, demo_id

ROOT = Path(__file__).resolve().parents[2]


def _load_seed_module() -> types.ModuleType:
    spec = importlib.util.spec_from_file_location(
        "seed_demo_run",
        ROOT / "scripts" / "seed_demo_run.py",
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.asyncio
async def test_seed_demo_memindahkan_kepemilikan_proyek_lama_ke_peneliti(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seed_module = _load_seed_module()
    database_url = f"sqlite+aiosqlite:///{tmp_path / 'seed-demo.db'}"
    settings = make_test_settings(database_url, storage_root=str(tmp_path / "storage"))
    monkeypatch.setattr(seed_module, "load_settings", lambda: settings)

    engine = build_engine(database_url)
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    await engine.dispose()

    await seed_module.seed()

    demo_project_ids = [
        PROJECT_ID,
        *(demo_id(f"project:{item['key']}") for item in seed_module.EXTRA_PROJECTS),
        demo_id("project:riwayat"),
    ]
    factory = build_session_factory(build_engine(database_url))
    async with factory() as session:
        old_owner = User(
            email="pengusul@telisik.example",
            full_name="Akun Demo Lama",
            role=Role.PENELITI,
            password_hash="hash-lama",
        )
        session.add(old_owner)
        await session.flush()
        for project_id in demo_project_ids:
            project = await session.get(Project, project_id)
            assert project is not None
            project.owner_id = old_owner.id
        runs = await session.scalars(sa.select(Run).where(Run.project_id.in_(demo_project_ids)))
        for run in runs:
            run.created_by = old_owner.id
        await session.commit()

    await seed_module.seed()

    async with factory() as session:
        peneliti = await session.scalar(sa.select(User).where(User.email == PENELITI_EMAIL))
        assert peneliti is not None
        for project_id in demo_project_ids:
            project = await session.get(Project, project_id)
            assert project is not None
            assert project.owner_id == peneliti.id
            runs = await session.scalars(sa.select(Run).where(Run.project_id == project_id))
            for run in runs:
                assert run.created_by == peneliti.id

"""Uji node ``find_replacement``: target problem, skip jujur, dan usulan tersimpan."""

from __future__ import annotations

import uuid
from typing import Any

import httpx
import sqlalchemy as sa
from conftest import mock_client, tape_response

from app.agent.nodes.find_replacement import SKIP_REASONS, find_replacements
from app.db.models import Reference, ReferenceStatus, Run, RunEvent, RunStatus
from app.services.crossref import CrossrefClient
from app.services.final_approval import pending_approvals
from app.services.openalex import OpenAlexClient


async def _prepare(app: Any, *, with_problem: bool) -> tuple[uuid.UUID, uuid.UUID | None]:
    dataset = app.state.dataset
    reference_id = None
    if with_problem:
        reference = Reference(
            id=uuid.uuid4(),
            project_id=dataset.project.id,
            run_id=dataset.run.id,
            raw_text="Andi Pratama (2020). Evaluasi Program Pangan Komunitas Pesisir.",
            raw_hash=uuid.uuid4().hex,
            doi="10.1234/ref.09",
            title="Evaluasi Program Pangan Komunitas Pesisir",
            authors="Andi Pratama",
            year=2020,
            journal="Jurnal Fiktif Pangan",
            status=ReferenceStatus.PROBLEM,
            retraction_note="Ditarik oleh penerbit.",
        )
        reference_id = reference.id
        async with app.state.session_factory() as session:
            session.add(reference)
            await session.commit()
    async with app.state.session_factory() as session:
        run = await session.get(Run, dataset.run.id)
        assert run is not None
        run.status = RunStatus.RUNNING
        run.plan = [
            {
                "step": 1,
                "action": "find_replacement",
                "label": "Mencari pengganti terverifikasi",
                "status": "pending",
            }
        ]
        await session.commit()
    return dataset.run.id, reference_id


def _clients() -> tuple[httpx.AsyncClient, CrossrefClient, OpenAlexClient]:
    http_client = mock_client(
        lambda request: (
            tape_response("api/crossref/06_crossref_search_200.json")
            if "api.crossref.org" in str(request.url)
            else tape_response("api/openalex/04_openalex_200.json")
        )
    )
    return (
        http_client,
        CrossrefClient(mailto="contoh@telisik.test", client=http_client, retry_delays=()),
        OpenAlexClient(mailto="contoh@telisik.test", client=http_client, retry_delays=()),
    )


async def test_find_replacements_menyimpan_usulan_tanpa_mengubah_referensi(app: Any) -> None:
    run_id, reference_id = await _prepare(app, with_problem=True)
    assert reference_id is not None
    http_client, crossref, openalex = _clients()
    try:
        processed = await find_replacements(
            app.state.session_factory,
            run_id,
            crossref=crossref,
            openalex=openalex,
        )
    finally:
        await http_client.aclose()

    async with app.state.session_factory() as session:
        run = await session.get(Run, run_id)
        reference = await session.get(Reference, reference_id)
        events = list(
            await session.scalars(
                sa.select(RunEvent).where(RunEvent.run_id == run_id).order_by(RunEvent.seq)
            )
        )
    assert processed == 1
    assert run is not None
    done_step = next(step for step in run.plan or [] if step["action"] == "find_replacement")
    assert done_step["status"] == "done"
    assert "skip_reason" not in done_step
    assert reference is not None
    assert reference.status == ReferenceStatus.PROBLEM
    assert reference.doi == "10.1234/ref.09"
    assert reference.raw_text.startswith("Andi Pratama")
    assert reference.replacement is not None
    assert reference.replacement["none_found"] is False
    assert reference.replacement["reason"] == "retracted"
    assert reference.replacement["candidates"][0]["doi"] == "10.1234/jfk.2021.008"
    results = [
        event
        for event in events
        if event.type.value == "tool_result" and event.tool_name == "find_replacement"
    ]
    assert results
    assert results[0].payload["progress"]["references"] == 1
    assert results[0].payload["progress"]["candidates"] == 1
    assert "Perencanaan" not in str(results[0].payload)


async def test_find_replacements_tanpa_referensi_problem_menandai_skipped(app: Any) -> None:
    run_id, _ = await _prepare(app, with_problem=False)
    called = False

    def handler(_request: httpx.Request) -> httpx.Response:
        nonlocal called
        called = True
        return httpx.Response(500)

    http_client = mock_client(handler)
    crossref = CrossrefClient(mailto="contoh@telisik.test", client=http_client, retry_delays=())
    openalex = OpenAlexClient(mailto="contoh@telisik.test", client=http_client, retry_delays=())
    try:
        processed = await find_replacements(
            app.state.session_factory,
            run_id,
            crossref=crossref,
            openalex=openalex,
        )
    finally:
        await http_client.aclose()

    async with app.state.session_factory() as session:
        run = await session.get(Run, run_id)
        events = list(
            await session.scalars(
                sa.select(RunEvent).where(RunEvent.run_id == run_id).order_by(RunEvent.seq)
            )
        )
    assert processed == 0
    assert called is False
    assert run is not None
    statuses = {step["action"]: step["status"] for step in run.plan or []}
    assert statuses["find_replacement"] == "skipped"
    step = next(item for item in run.plan or [] if item["action"] == "find_replacement")
    assert step["skip_reason"] == SKIP_REASONS["no_problem_references"]
    skipped = [
        event
        for event in events
        if event.type.value == "tool_result" and event.tool_name == "find_replacement"
    ]
    assert skipped and skipped[-1].payload["reason"] == "no_problem_references"


async def test_find_replacements_tanpa_klien_menandai_skipped(app: Any) -> None:
    run_id, _ = await _prepare(app, with_problem=True)

    processed = await find_replacements(
        app.state.session_factory,
        run_id,
        crossref=None,
        openalex=None,
    )

    async with app.state.session_factory() as session:
        run = await session.get(Run, run_id)
    assert processed == 0
    assert run is not None
    statuses = {step["action"]: step["status"] for step in run.plan or []}
    assert statuses["find_replacement"] == "skipped"
    step = next(item for item in run.plan or [] if item["action"] == "find_replacement")
    assert step["skip_reason"] == SKIP_REASONS["clients_unavailable"]


async def test_find_replacements_tanpa_kandidat_menandai_skipped_dengan_alasan(
    app: Any,
) -> None:
    run_id, _ = await _prepare(app, with_problem=True)

    def empty(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"found": False, "candidates": []})

    http_client = mock_client(empty)
    crossref = CrossrefClient(
        mailto="contoh@telisik.test",
        client=http_client,
        retry_delays=(),
    )
    openalex = OpenAlexClient(
        mailto="contoh@telisik.test",
        client=http_client,
        retry_delays=(),
    )
    try:
        processed = await find_replacements(
            app.state.session_factory,
            run_id,
            crossref=crossref,
            openalex=openalex,
        )
    finally:
        await http_client.aclose()

    async with app.state.session_factory() as session:
        run = await session.get(Run, run_id)
    assert processed == 1
    assert run is not None
    step = next(item for item in run.plan or [] if item["action"] == "find_replacement")
    assert step["status"] == "skipped"
    assert step["skip_reason"] == SKIP_REASONS["no_verified_candidates"]


async def test_usulan_pengganti_masuk_payload_persetujuan_final(app: Any) -> None:
    run_id, reference_id = await _prepare(app, with_problem=True)
    assert reference_id is not None
    http_client, crossref, openalex = _clients()
    try:
        await find_replacements(
            app.state.session_factory,
            run_id,
            crossref=crossref,
            openalex=openalex,
        )
    finally:
        await http_client.aclose()

    async with app.state.session_factory() as session:
        run = await session.get(Run, run_id)
        assert run is not None
        payload = await pending_approvals(session, run)

    assert payload["replacement_proposals"]
    proposal = payload["replacement_proposals"][0]
    assert proposal["reference_id"] == str(reference_id)
    assert proposal["status"] == "problem"
    assert proposal["replacement"]["candidates"][0]["title"] == "Perencanaan Biaya Program Pangan"

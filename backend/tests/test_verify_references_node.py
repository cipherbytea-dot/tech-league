"""Uji node ``verify_references``: ingest, rantai alat, simpan, langkah 7–9.

Tanpa jaringan: seluruh respons metadata berasal dari rekaman
``fixtures/api/references/responses.json`` lewat transport palsu.
"""

from __future__ import annotations

import json
from io import BytesIO
from pathlib import Path
from typing import Any
from urllib.parse import unquote

import httpx
import sqlalchemy as sa
from conftest import FIXTURES, mock_client
from docx import Document as DocxDocument

from app.agent.graph import build_agent_graph, graph_config
from app.agent.nodes.references import (
    CLIENTS_UNAVAILABLE_REASON,
    NO_BIBLIOGRAPHY_REASON,
    SOURCE_NOT_NEEDED_REASON,
    verify_references,
)
from app.db.models import (
    CitationStyle,
    Project,
    ProjectStatus,
    Reference,
    ReferenceStatus,
    Run,
    RunEvent,
    RunStatus,
    VerificationAttempt,
)
from app.services.crossref import CrossrefClient
from app.services.doaj import DoajClient
from app.services.openalex import OpenAlexClient

MANIFEST = json.loads((FIXTURES / "manifest.json").read_text(encoding="utf-8"))
RESPONSES = json.loads(
    (FIXTURES / "api" / "references" / "responses.json").read_text(encoding="utf-8")
)
CASES = {item["id"]: item for item in MANIFEST["reference_cases"]}
QUERY_ACTIONS = ("query_crossref", "query_openalex", "query_doaj")


def _apa_entry(case: dict[str, Any]) -> str:
    family = str(case["authors"]).split()[-1]
    return (
        f"{family}, A. ({case['year']}). {case['title']}. "
        f"{case['journal']}, 8(1), 33-49. https://doi.org/{case['doi']}"
    )


def _draft_bytes(entries: list[str], *, with_bibliography: bool = True) -> bytes:
    document = DocxDocument()
    document.add_paragraph("Pendahuluan penelitian ini membahas pokok bahasan.")
    if with_bibliography:
        document.add_paragraph("Daftar Pustaka")
        for entry in entries:
            document.add_paragraph(entry)
    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def _handler(request: httpx.Request) -> httpx.Response:
    url = unquote(str(request.url))
    source = _source_of(url)
    case = next((item for item in CASES.values() if item["doi"] in url), None)
    assert case is not None, f"Tape referensi tidak ditemukan untuk {url}"
    spec = RESPONSES["cases"][case["id"]][source]
    return httpx.Response(status_code=spec["status"], json=spec["body"])


def _source_of(url: str) -> str:
    if "api.crossref.org" in url:
        return "crossref"
    if "api.openalex.org" in url:
        return "openalex"
    assert "doaj.org" in url, url
    return "doaj"


async def _prepare_run(
    app: Any,
    entries: list[str],
    *,
    with_bibliography: bool = True,
) -> Any:
    dataset = app.state.dataset
    draft_path = Path(app.state.settings.storage_root) / dataset.draft_doc.storage_key
    draft_path.parent.mkdir(parents=True, exist_ok=True)
    draft_path.write_bytes(_draft_bytes(entries, with_bibliography=with_bibliography))
    plan = [
        {"step": index, "action": action, "label": action, "status": "pending"}
        for index, action in enumerate(QUERY_ACTIONS, start=1)
    ]
    async with app.state.session_factory() as session:
        run = await session.get(Run, dataset.run.id)
        assert run is not None
        run.status = RunStatus.RUNNING
        run.plan = plan
        run.base_document_id = dataset.draft_doc.id
        await session.commit()
        return run.id


async def _run_node(app: Any, run_id: Any) -> tuple[int, list[Any]]:
    http_client = mock_client(_handler)
    crossref = CrossrefClient(mailto="contoh@telisik.test", client=http_client)
    openalex = OpenAlexClient(mailto="contoh@telisik.test", client=http_client)
    doaj = DoajClient(client=http_client)
    try:
        checked = await verify_references(
            app.state.session_factory,
            run_id,
            crossref=crossref,
            openalex=openalex,
            doaj=doaj,
            storage_root=str(app.state.settings.storage_root) or None,
        )
    finally:
        await http_client.aclose()
    async with app.state.session_factory() as session:
        run = await session.get(Run, run_id)
        assert run is not None
        return checked, list(run.plan or [])


async def _references(app: Any) -> list[Reference]:
    async with app.state.session_factory() as session:
        return list(
            await session.scalars(
                sa.select(Reference)
                .where(Reference.project_id == app.state.dataset.project.id)
                .order_by(Reference.created_at, Reference.id)
            )
        )


async def _attempts(app: Any, reference_id: Any) -> list[VerificationAttempt]:
    async with app.state.session_factory() as session:
        return list(
            await session.scalars(
                sa.select(VerificationAttempt)
                .where(VerificationAttempt.reference_id == reference_id)
                .order_by(VerificationAttempt.created_at, VerificationAttempt.id)
            )
        )


async def test_verify_references_hanya_crossref_menandai_openalex_doaj_skipped(app: Any) -> None:
    entry = _apa_entry(CASES["ref-01"])
    run_id = await _prepare_run(app, [entry])

    checked, plan = await _run_node(app, run_id)

    assert checked == 1
    statuses = {step["action"]: step["status"] for step in plan}
    assert statuses["query_crossref"] == "done"
    assert statuses["query_openalex"] == "skipped"
    assert statuses["query_doaj"] == "skipped"
    reasons = {step["action"]: step.get("skip_reason") for step in plan}
    assert reasons["query_crossref"] is None
    assert reasons["query_openalex"] == SOURCE_NOT_NEEDED_REASON
    assert reasons["query_doaj"] == SOURCE_NOT_NEEDED_REASON
    rows = await _references(app)
    assert len(rows) == 1
    assert rows[0].status == ReferenceStatus.VERIFIED
    assert rows[0].verified_via is not None
    assert rows[0].verified_via.value == "crossref"
    attempts = await _attempts(app, rows[0].id)
    assert [attempt.source.value for attempt in attempts] == ["crossref"]


async def test_verify_references_rantai_lengkap_menandai_semua_sumber_ditanya(app: Any) -> None:
    entries = [
        _apa_entry(CASES["ref-14"]),
        _apa_entry(CASES["ref-09"]),
        _apa_entry(CASES["ref-19"]),
    ]
    run_id = await _prepare_run(app, entries)

    checked, plan = await _run_node(app, run_id)

    assert checked == 3
    statuses = {step["action"]: step["status"] for step in plan}
    assert statuses == {action: "done" for action in QUERY_ACTIONS}
    rows = {row.doi: row for row in await _references(app)}
    assert rows["10.1234/ref.14"].status == ReferenceStatus.VERIFIED
    assert rows["10.1234/ref.14"].verified_via is not None
    assert rows["10.1234/ref.14"].verified_via.value == "doaj"
    assert len(await _attempts(app, rows["10.1234/ref.14"].id)) == 3
    assert rows["10.1234/ref.09"].status == ReferenceStatus.PROBLEM
    assert rows["10.1234/ref.09"].retraction_note
    assert len(await _attempts(app, rows["10.1234/ref.09"].id)) == 1
    assert rows["10.1234/ref.19"].status == ReferenceStatus.REVIEW
    assert rows["10.1234/ref.19"].verified_via is None
    assert len(await _attempts(app, rows["10.1234/ref.19"].id)) == 3


async def test_verify_references_mencatat_event_tool_untuk_sumber_ditanya(app: Any) -> None:
    entries = [_apa_entry(CASES["ref-14"])]
    run_id = await _prepare_run(app, entries)

    await _run_node(app, run_id)

    async with app.state.session_factory() as session:
        events = list(
            await session.scalars(
                sa.select(RunEvent).where(RunEvent.run_id == run_id).order_by(RunEvent.seq)
            )
        )
    event_pairs = {(event.type.value, event.tool_name) for event in events}
    assert ("tool_call", "query_crossref") in event_pairs
    assert ("tool_result", "query_crossref") in event_pairs
    assert ("tool_call", "query_openalex") in event_pairs
    assert ("tool_call", "query_doaj") in event_pairs
    results = [
        event
        for event in events
        if event.type.value == "tool_result" and event.tool_name == "query_doaj"
    ]
    assert results and results[0].payload["status"] == "done"
    assert results[0].payload["progress"]["queried"] == 1
    assert results[0].payload["progress"]["found"] == 1


async def test_verify_references_tanpa_pustaka_menandai_semua_skipped(app: Any) -> None:
    run_id = await _prepare_run(app, [], with_bibliography=False)

    checked, plan = await _run_node(app, run_id)

    assert checked == 0
    statuses = {step["action"]: step["status"] for step in plan}
    assert statuses == {action: "skipped" for action in QUERY_ACTIONS}
    reasons = {step["action"]: step.get("skip_reason") for step in plan}
    assert reasons == {action: NO_BIBLIOGRAPHY_REASON for action in QUERY_ACTIONS}
    assert await _references(app) == []


async def test_verify_references_tanpa_klien_menandai_skipped_dengan_alasan(app: Any) -> None:
    entry = _apa_entry(CASES["ref-01"])
    run_id = await _prepare_run(app, [entry])

    checked = await verify_references(
        app.state.session_factory,
        run_id,
        crossref=None,
        openalex=None,
        doaj=None,
        storage_root=str(app.state.settings.storage_root) or None,
    )

    async with app.state.session_factory() as session:
        run = await session.get(Run, run_id)
        assert run is not None
        plan = list(run.plan or [])
    assert checked == 0
    assert {step["action"]: step["status"] for step in plan} == {
        action: "skipped" for action in QUERY_ACTIONS
    }
    assert {step["action"]: step.get("skip_reason") for step in plan} == {
        action: CLIENTS_UNAVAILABLE_REASON for action in QUERY_ACTIONS
    }
    assert await _references(app) == []


async def _prepare_graph_run(app: Any, entries: list[str]) -> Any:
    dataset = app.state.dataset
    draft_path = Path(app.state.settings.storage_root) / dataset.draft_doc.storage_key
    draft_path.parent.mkdir(parents=True, exist_ok=True)
    draft_path.write_bytes(_draft_bytes(entries))
    async with app.state.session_factory() as session:
        run = await session.get(Run, dataset.run.id)
        project = await session.get(Project, dataset.project.id)
        assert run is not None and project is not None
        run.status = RunStatus.QUEUED
        run.plan = None
        run.ruleset_id = None
        run.base_document_id = dataset.draft_doc.id
        project.status = ProjectStatus.CHECKING
        project.citation_style = CitationStyle.AUTO
        await session.commit()
        return run.id


async def _invoke_graph(app: Any, run_id: Any) -> dict[str, Any]:
    http_client = mock_client(_handler)
    crossref = CrossrefClient(mailto="contoh@telisik.test", client=http_client)
    openalex = OpenAlexClient(mailto="contoh@telisik.test", client=http_client)
    doaj = DoajClient(client=http_client)
    graph = build_agent_graph(
        app.state.session_factory,
        storage_root=str(app.state.settings.storage_root) or None,
        crossref=crossref,
        openalex=openalex,
        doaj=doaj,
    )
    try:
        return await graph.ainvoke({"run_id": str(run_id)}, graph_config(run_id))
    finally:
        await http_client.aclose()


async def test_graf_verifikasi_referensi_crossref_saja_menghentikan_di_persetujuan(
    app: Any,
) -> None:
    run_id = await _prepare_graph_run(app, [_apa_entry(CASES["ref-01"])])

    result = await _invoke_graph(app, run_id)

    assert "__interrupt__" in result
    async with app.state.session_factory() as session:
        run = await session.get(Run, run_id)
    assert run is not None
    assert run.status == RunStatus.AWAITING_APPROVAL
    statuses = {step["action"]: step["status"] for step in (run.plan or [])}
    assert statuses["query_crossref"] == "done"
    assert statuses["query_openalex"] == "skipped"
    assert statuses["query_doaj"] == "skipped"
    assert statuses["final_approval"] == "running"
    rows = await _references(app)
    assert len(rows) == 1
    assert rows[0].status == ReferenceStatus.VERIFIED
    assert rows[0].verified_via is not None
    assert rows[0].verified_via.value == "crossref"


async def test_graf_verifikasi_referensi_rantai_penuh_menandai_semua_sumber(app: Any) -> None:
    entries = [
        _apa_entry(CASES["ref-14"]),
        _apa_entry(CASES["ref-09"]),
        _apa_entry(CASES["ref-19"]),
    ]
    run_id = await _prepare_graph_run(app, entries)

    result = await _invoke_graph(app, run_id)

    assert "__interrupt__" in result
    async with app.state.session_factory() as session:
        run = await session.get(Run, run_id)
    assert run is not None
    assert run.status == RunStatus.AWAITING_APPROVAL
    statuses = {step["action"]: step["status"] for step in (run.plan or [])}
    assert statuses["query_crossref"] == "done"
    assert statuses["query_openalex"] == "done"
    assert statuses["query_doaj"] == "done"
    rows = {row.doi: row for row in await _references(app)}
    assert rows["10.1234/ref.14"].status == ReferenceStatus.VERIFIED
    assert rows["10.1234/ref.14"].verified_via is not None
    assert rows["10.1234/ref.14"].verified_via.value == "doaj"
    assert rows["10.1234/ref.09"].status == ReferenceStatus.PROBLEM
    assert rows["10.1234/ref.19"].status == ReferenceStatus.REVIEW
    assert rows["10.1234/ref.19"].verified_via is None

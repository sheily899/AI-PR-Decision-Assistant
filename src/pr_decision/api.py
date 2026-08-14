"""Local-only FastAPI boundary for creating Review workbench requests."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from pydantic import BaseModel, ConfigDict, Field

from pr_decision.agents.code_semantics import CodeSemanticReconciler
from pr_decision.context_resolver import ContextResolver, InvalidContextStateError
from pr_decision.diff_parser import parse_unified_diff
from pr_decision.model_provider import create_provider
from pr_decision.models import ContextInput, DegradedContext, MappingResult, RequirementSource
from pr_decision.path_guard import PathGuard, PathPolicyError
from pr_decision.review_service import (
    ReviewArtifacts,
    ReviewNotFoundError,
    ReviewTaskService,
    ReviewTaskSnapshot,
)
from pr_decision.settings_store import (
    AgentTargetOverrides,
    InvalidModelSettingsError,
    ModelSettingsUpdate,
    ModelSettingsView,
    ModelTarget,
    ProviderCredentialUpdate,
)


def _to_camel_case(value: str) -> str:
    head, *tail = value.split("_")
    return head + "".join(part.title() for part in tail)


class ApiModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=_to_camel_case,
        extra="forbid",
        populate_by_name=True,
    )


class ReviewSourceInput(ApiModel):
    kind: Literal[
        "prd",
        "jira",
        "tapd",
        "feishu",
        "github_issue",
        "pr_description",
        "commit_message",
    ]
    title: str = ""
    body: str = ""
    acceptance_criteria: list[str] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)


class ReviewPreflightRequest(ApiModel):
    title: str = ""
    description: str = ""
    sources: list[ReviewSourceInput] = Field(default_factory=list)
    patch: str = ""
    repo_path: str | None = None
    execution_mode: Literal["local", "remote"] = "local"
    remote_model_consent: bool = False
    include_code_semantics: bool = False


class CodeSemanticsBenchmarkRequest(ApiModel):
    remote_model_consent: bool = False
    model: Literal["deepseek-v4-flash", "deepseek-v4-pro"] = "deepseek-v4-pro"


class CodeSemanticsBenchmarkResponse(ApiModel):
    case_id: str
    status: Literal["completed", "degraded"]
    constraint_count: int
    output_path: str


class RepositoryAvailability(ApiModel):
    status: Literal["available"]
    read_only: Literal[True] = True


class ApiErrorBody(ApiModel):
    code: str
    message: str
    details: list[str] = Field(default_factory=list)


class ApiErrorResponse(ApiModel):
    error: ApiErrorBody


class ReviewPreflightResponse(ApiModel):
    input_level: Literal["L0", "L1", "L2", "L3"]
    capabilities: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    safe_recommendations: list[str] = Field(default_factory=list)
    repository: RepositoryAvailability | None = None


class ReviewTaskResponse(ApiModel):
    review_id: str
    status: Literal[
        "waiting_input", "running", "complete", "conservative_degradation", "failed"
    ]
    input_level: Literal["L0", "L1", "L2", "L3"]
    session_id: str | None = None
    missing_information: list[str] = Field(default_factory=list)
    safe_recommendations: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    brief_available: bool = False


class ProviderCredentialUpdateInput(ApiModel):
    api_key: str | None = None
    clear_key: bool = False


class ModelTargetInput(ApiModel):
    provider: Literal["openai", "anthropic", "deepseek", "zhipu"]
    model: str = Field(min_length=1)


class AgentModelTargetsInput(ApiModel):
    requirement: ModelTargetInput | None = None
    mapping: ModelTargetInput | None = None
    risk: ModelTargetInput | None = None


class ModelSettingsRequest(ApiModel):
    default_target: ModelTargetInput
    agent_targets: AgentModelTargetsInput
    provider_credentials: dict[
        Literal["openai", "anthropic", "deepseek", "zhipu"], ProviderCredentialUpdateInput
    ] = Field(default_factory=dict)


class ProviderCredentialStatusView(ApiModel):
    configured: bool
    masked_key: str | None = None


class ProviderCatalogEntryView(ApiModel):
    label: str
    suggested_models: list[str] = Field(default_factory=list)


class AgentModelTargetsView(ApiModel):
    requirement: ModelTargetInput | None = None
    mapping: ModelTargetInput | None = None
    risk: ModelTargetInput | None = None


class ModelSettingsResponse(ApiModel):
    default_target: ModelTargetInput
    agent_targets: AgentModelTargetsView
    providers: dict[
        Literal["openai", "anthropic", "deepseek", "zhipu"], ProviderCredentialStatusView
    ]
    catalog: dict[
        Literal["openai", "anthropic", "deepseek", "zhipu"], ProviderCatalogEntryView
    ]


class ReviewEventResponse(ApiModel):
    sequence: int
    status: str
    phase: str
    message: str


class RequirementView(ApiModel):
    requirement_id: str
    statement: str
    confidence: float
    basis: str
    acceptance_criteria: list[str] = Field(default_factory=list)


class EvidenceView(ApiModel):
    evidence_id: str
    file_path: str
    line_start: int
    line_end: int
    source: str
    excerpt: str | None = None


class MappingView(ApiModel):
    claims: list[ClaimView] = Field(default_factory=list)
    evidence: list[EvidenceView] = Field(default_factory=list)
    coverage_status: str | None = None
    omitted_files: list[str] = Field(default_factory=list)


class ClaimView(ApiModel):
    value: str
    confidence: float
    basis: str
    evidence_ids: list[str] = Field(default_factory=list)


class FocusView(ApiModel):
    focus_id: str
    statement: str
    confidence: float
    basis: str
    evidence_ids: list[str] = Field(default_factory=list)
    reviewer_question: str
    counter_evidence: list[str] = Field(default_factory=list)
    review_status: str
    attention_priority: str
    security_severity: str


class CodeDerivedConstraintView(ApiModel):
    constraint_id: str
    statement: str
    confidence: float
    evidence_ids: list[str] = Field(default_factory=list)
    rationale: str


class TraceView(ApiModel):
    sequence: int
    action: str | None = None
    tool_name: str | None = None
    reason: str | None = None
    schema_valid: bool
    repair_retry: bool
    policy_result: str
    tool_result_summary: str | None = None


class ReviewDetailResponse(ReviewTaskResponse):
    events: list[ReviewEventResponse] = Field(default_factory=list)
    requirements: list[RequirementView] = Field(default_factory=list)
    mapping: MappingView = Field(default_factory=MappingView)
    focus: list[FocusView] = Field(default_factory=list)
    code_derived_constraints: list[CodeDerivedConstraintView] = Field(default_factory=list)
    trace: list[TraceView] = Field(default_factory=list)


class ReviewApiError(Exception):
    def __init__(
        self,
        *,
        code: str,
        message: str,
        details: list[str] | None = None,
        status_code: int = 422,
    ) -> None:
        self.code = code
        self.message = message
        self.details = details or []
        self.status_code = status_code


app = FastAPI(title="ReviewLens Local Review API", version="0.1.0")
app.state.review_service = ReviewTaskService()


@app.exception_handler(ReviewApiError)
async def handle_review_api_error(_: Request, error: ReviewApiError) -> JSONResponse:
    return _error_response(error.code, error.message, error.details, error.status_code)


@app.exception_handler(RequestValidationError)
async def handle_request_validation_error(
    _: Request, error: RequestValidationError
) -> JSONResponse:
    details = [
        f"{'.'.join(str(part) for part in item['loc'])}: {item['msg']}"
        for item in error.errors()
    ]
    return _error_response("VALIDATION_ERROR", "Request data is invalid.", details)


@app.get(
    "/api/settings/models",
    response_model=ModelSettingsResponse,
)
def get_model_settings() -> ModelSettingsResponse:
    return _model_settings_response(_review_service().model_settings())


@app.put(
    "/api/settings/models",
    response_model=ModelSettingsResponse,
    responses={422: {"model": ApiErrorResponse}},
)
def update_model_settings(request: ModelSettingsRequest) -> ModelSettingsResponse:
    try:
        view = _review_service().update_model_settings(_to_model_settings_update(request))
    except InvalidModelSettingsError as error:
        raise ReviewApiError(
            code="MODEL_SETTINGS_INVALID",
            message="The model settings are incomplete or inconsistent.",
            details=[str(error)],
        ) from error
    return _model_settings_response(view)


@app.post(
    "/api/reviews/preflight",
    response_model=ReviewPreflightResponse,
    responses={422: {"model": ApiErrorResponse}},
)
def preflight_review(request: ReviewPreflightRequest) -> ReviewPreflightResponse:
    return _preflight(request)


@app.post(
    "/api/reviews",
    response_model=ReviewTaskResponse,
    status_code=202,
    responses={422: {"model": ApiErrorResponse}},
)
def create_review(request: ReviewPreflightRequest) -> ReviewTaskResponse:
    context = _resolve_context_after_consent(request)
    snapshot = _review_service().create(request, context)
    return _task_response(snapshot)


@app.post(
    "/api/experiments/code-semantics/{case_id}",
    response_model=CodeSemanticsBenchmarkResponse,
    responses={422: {"model": ApiErrorResponse}, 404: {"model": ApiErrorResponse}},
)
def run_code_semantics_benchmark(
    case_id: str, request: CodeSemanticsBenchmarkRequest
) -> CodeSemanticsBenchmarkResponse:
    if not request.remote_model_consent:
        raise ReviewApiError(
            code="REMOTE_MODEL_CONSENT_REQUIRED",
            message="Explicit consent is required before sending claimed Diff hunks to a remote model.",
        )
    if not case_id.startswith("case-") or not case_id[5:].isdigit():
        raise ReviewApiError(code="BENCHMARK_CASE_INVALID", message="The benchmark case ID is invalid.")
    root = Path(__file__).resolve().parents[2]
    case_path = root / "datasets" / "showcase" / f"{case_id}.json"
    mapping_path = (
        root
        / "storage"
        / "evaluation"
        / "sessions-pro-toolloop-final-l3"
        / case_id
        / "requirement_diff"
        / "mapping.json"
    )
    if not case_path.is_file() or not mapping_path.is_file():
        raise ReviewApiError(
            code="BENCHMARK_CASE_NOT_AVAILABLE",
            message="The fixed benchmark case or its Requirement+Diff mapping is unavailable.",
            status_code=404,
        )
    case = json.loads(case_path.read_text(encoding="utf-8"))
    mapping = MappingResult.model_validate_json(mapping_path.read_text(encoding="utf-8"))
    result = CodeSemanticReconciler(
        provider=create_provider(
            target=ModelTarget(provider="deepseek", model=request.model),
            api_key=_review_service()._settings_store.load().provider_credentials["deepseek"],
        )
    ).run(
        mapping=mapping, patch=case["input"]["patch"]
    )
    output_dir = root / "storage" / "experiments" / "code-semantics-n11" / case_id
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "code-derived-constraints.json").write_text(
        result.model_dump_json(indent=2), encoding="utf-8"
    )
    return CodeSemanticsBenchmarkResponse(
        case_id=case_id,
        status=result.status,
        constraint_count=len(result.constraints),
        output_path=str(output_dir),
    )


@app.get(
    "/api/reviews/{review_id}",
    response_model=ReviewTaskResponse,
    responses={404: {"model": ApiErrorResponse}},
)
def get_review(review_id: str) -> ReviewTaskResponse:
    try:
        return _task_response(_review_service().get(review_id))
    except ReviewNotFoundError as error:
        raise ReviewApiError(
            code="REVIEW_NOT_FOUND",
            message="The requested local Review task does not exist.",
            status_code=404,
        ) from error


@app.get(
    "/api/reviews/{review_id}/detail",
    response_model=ReviewDetailResponse,
    responses={404: {"model": ApiErrorResponse}},
)
def get_review_detail(review_id: str) -> ReviewDetailResponse:
    try:
        snapshot = _review_service().get(review_id)
        artifacts = _review_service().artifacts(review_id)
        events = _review_service().events(review_id)
    except ReviewNotFoundError as error:
        raise ReviewApiError(
            code="REVIEW_NOT_FOUND",
            message="The requested local Review task does not exist.",
            status_code=404,
        ) from error
    return _detail_response(snapshot, artifacts, events)


@app.get("/api/reviews/{review_id}/events", responses={404: {"model": ApiErrorResponse}})
def review_events(review_id: str) -> StreamingResponse:
    try:
        _review_service().events(review_id)
    except ReviewNotFoundError as error:
        raise ReviewApiError(
            code="REVIEW_NOT_FOUND",
            message="The requested local Review task does not exist.",
            status_code=404,
        ) from error

    def stream():
        next_sequence = 0
        while True:
            events, terminal = _review_service().wait_for_events(review_id, next_sequence)
            for event in events:
                next_sequence = event.sequence
                yield f"event: status\ndata: {event.model_dump_json()}\n\n"
            if terminal:
                return
            yield ": keep-alive\n\n"

    return StreamingResponse(stream(), media_type="text/event-stream")


@app.get("/api/reviews/{review_id}/brief", responses={404: {"model": ApiErrorResponse}})
def download_brief(review_id: str) -> FileResponse:
    try:
        brief_path = _review_service().brief_path(review_id)
    except ReviewNotFoundError as error:
        raise ReviewApiError(
            code="REVIEW_NOT_FOUND",
            message="The requested local Review task does not exist.",
            status_code=404,
        ) from error
    except FileNotFoundError as error:
        raise ReviewApiError(
            code="BRIEF_NOT_AVAILABLE",
            message="A Brief is available only after a completed local analysis.",
            status_code=409,
        ) from error
    return FileResponse(brief_path, media_type="text/markdown", filename="brief.md")


def _preflight(request: ReviewPreflightRequest) -> ReviewPreflightResponse:
    context = _resolve_context_after_consent(request)
    repository = _validate_repository_path(request.repo_path)
    if isinstance(context, DegradedContext):
        return ReviewPreflightResponse(
            input_level="L0",
            missing_information=context.missing_information,
            safe_recommendations=context.safe_recommendations,
            repository=repository,
        )

    return ReviewPreflightResponse(
        input_level=context.input_level,
        capabilities=context.capabilities,
        repository=repository,
    )


def _resolve_context_after_consent(request: ReviewPreflightRequest):
    if request.execution_mode == "remote" and not request.remote_model_consent:
        raise ReviewApiError(
            code="REMOTE_MODEL_CONSENT_REQUIRED",
            message="Explicit consent is required before sending review data to a remote model.",
        )

    _validate_repository_path(request.repo_path)
    return _resolve_context(request)


def _validate_repository_path(repo_path: str | None) -> RepositoryAvailability | None:
    if repo_path is None:
        return None
    try:
        PathGuard(Path(repo_path))
    except (OSError, PathPolicyError) as error:
        raise ReviewApiError(
            code="REPOSITORY_PATH_INVALID",
            message="The local repository path is unavailable or violates the read-only boundary.",
            details=[str(error)],
        ) from error
    return RepositoryAvailability(status="available")


def _resolve_context(request: ReviewPreflightRequest):
    try:
        return ContextResolver().resolve(
            ContextInput(
                patch=request.patch,
                sources=_build_sources(request),
                conflicts=[],
            )
        )
    except InvalidContextStateError as error:
        raise ReviewApiError(
            code="CONTEXT_INVALID",
            message="The review context could not be prepared.",
            details=[str(error)],
        ) from error


def _build_sources(request: ReviewPreflightRequest) -> list[RequirementSource]:
    sources: list[RequirementSource] = []
    if request.title.strip():
        sources.append(
            RequirementSource(
                source_id="UI-PR-TITLE",
                kind="pr_title",
                title=request.title.strip(),
                body=request.title.strip(),
            )
        )
    if request.description.strip():
        sources.append(
            RequirementSource(
                source_id="UI-PR-DESCRIPTION",
                kind="pr_description",
                body=request.description.strip(),
            )
        )
    sources.extend(
        RequirementSource(
            source_id=f"UI-SOURCE-{index}",
            kind=source.kind,
            title=source.title.strip(),
            body=source.body.strip(),
            acceptance_criteria=source.acceptance_criteria,
            constraints=source.constraints,
        )
        for index, source in enumerate(request.sources, start=1)
    )
    return sources


def _review_service() -> ReviewTaskService:
    return app.state.review_service


def _to_model_settings_update(request: ModelSettingsRequest) -> ModelSettingsUpdate:
    return ModelSettingsUpdate(
        default_target=ModelTarget.model_validate(request.default_target.model_dump()),
        agent_targets=AgentTargetOverrides.model_validate(request.agent_targets.model_dump()),
        provider_credentials={
            provider: ProviderCredentialUpdate.model_validate(update.model_dump())
            for provider, update in request.provider_credentials.items()
        },
    )


def _model_settings_response(view: ModelSettingsView) -> ModelSettingsResponse:
    return ModelSettingsResponse.model_validate(view.model_dump(mode="json"))


def _task_response(snapshot: ReviewTaskSnapshot) -> ReviewTaskResponse:
    response = snapshot.model_dump()
    response["limitations"] = [
        _reviewer_limitation(item) for item in snapshot.limitations
    ]
    return ReviewTaskResponse.model_validate(response)


def _reviewer_limitation(value: str) -> str:
    """Translate internal quality-gate reasons at the browser boundary only."""
    return {
        "confidence_below_0.60": "候选结论的置信度不足，因此未列入重点确认项。",
        "counter_evidence_failed": "存在需要进一步核实的反向证据，因此未列入重点确认项。",
    }.get(value, value)


def _detail_response(
    snapshot: ReviewTaskSnapshot,
    artifacts: ReviewArtifacts | None,
    events: list,
) -> ReviewDetailResponse:
    base = _task_response(snapshot).model_dump()
    if artifacts is None:
        return ReviewDetailResponse(
            **base,
            events=[ReviewEventResponse.model_validate(event.model_dump()) for event in events],
        )
    return ReviewDetailResponse(
        **base,
        events=[ReviewEventResponse.model_validate(event.model_dump()) for event in events],
        requirements=[
            RequirementView(
                requirement_id=point.requirement_id,
                statement=point.statement.value,
                confidence=point.statement.confidence,
                basis=point.statement.basis,
                acceptance_criteria=[
                    f"前提：{item.given}；当：{item.when}；则：{item.then}。"
                    for item in point.acceptance_criteria
                ],
            )
            for point in artifacts.requirement.points
        ],
        mapping=MappingView(
            claims=[ClaimView.model_validate(claim.model_dump()) for claim in artifacts.mapping.claims],
            evidence=[_evidence_view(item, artifacts.patch) for item in artifacts.mapping.evidence],
            coverage_status=artifacts.mapping.coverage_status,
            omitted_files=artifacts.mapping.omitted_files,
        ),
        focus=[
            FocusView(
                focus_id=item.focus_id,
                statement=item.claim.value,
                confidence=item.claim.confidence,
                basis=item.claim.basis,
                evidence_ids=item.claim.evidence_ids,
                reviewer_question=item.reviewer_question,
                counter_evidence=item.counter_evidence,
                review_status=item.review_status,
                attention_priority=item.attention_priority,
                security_severity=item.security_severity,
            )
            for item in artifacts.risk.top_review_focus
        ],
        code_derived_constraints=(
            [
                CodeDerivedConstraintView(
                    constraint_id=item.constraint_id,
                    statement=item.statement.value,
                    confidence=item.statement.confidence,
                    evidence_ids=item.statement.evidence_ids,
                    rationale=item.rationale,
                )
                for item in artifacts.code_semantics.constraints
            ]
            if artifacts.code_semantics is not None and artifacts.code_semantics.status == "completed"
            else []
        ),
        trace=[
            TraceView(
                sequence=item.sequence,
                action=item.action,
                tool_name=item.tool_name,
                reason=item.reason,
                schema_valid=item.schema_valid,
                repair_retry=item.repair_retry,
                policy_result=item.policy_result,
                tool_result_summary=item.tool_result_summary,
            )
            for item in artifacts.trace
        ],
    )


def _evidence_view(item, patch: str) -> EvidenceView:
    excerpt = None
    if item.source == "diff":
        for hunk in parse_unified_diff(patch):
            hunk_end = hunk.new_start + max(hunk.new_count - 1, 0)
            if hunk.file_path == item.file_path and hunk.new_start <= item.line_end and hunk_end >= item.line_start:
                excerpt = hunk.excerpt
                break
    return EvidenceView(
        evidence_id=item.evidence_id,
        file_path=item.file_path,
        line_start=item.line_start,
        line_end=item.line_end,
        source=item.source,
        excerpt=excerpt,
    )


def _error_response(
    code: str, message: str, details: list[str], status_code: int = 422
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=ApiErrorResponse(
            error=ApiErrorBody(code=code, message=message, details=details)
        ).model_dump(mode="json", by_alias=True),
    )

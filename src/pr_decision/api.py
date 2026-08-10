"""Local-only FastAPI boundary for creating Review workbench requests."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from pydantic import BaseModel, ConfigDict, Field

from pr_decision.context_resolver import ContextResolver, InvalidContextStateError
from pr_decision.models import ContextInput, DegradedContext, RequirementSource
from pr_decision.path_guard import PathGuard, PathPolicyError
from pr_decision.review_service import (
    ReviewNotFoundError,
    ReviewTaskService,
    ReviewTaskSnapshot,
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


def _task_response(snapshot: ReviewTaskSnapshot) -> ReviewTaskResponse:
    return ReviewTaskResponse.model_validate(snapshot.model_dump())


def _error_response(
    code: str, message: str, details: list[str], status_code: int = 422
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=ApiErrorResponse(
            error=ApiErrorBody(code=code, message=message, details=details)
        ).model_dump(mode="json", by_alias=True),
    )

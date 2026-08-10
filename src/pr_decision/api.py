"""Local-only FastAPI boundary for creating Review workbench requests."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from pr_decision.context_resolver import ContextResolver, InvalidContextStateError
from pr_decision.models import ContextInput, DegradedContext, RequirementSource
from pr_decision.path_guard import PathGuard, PathPolicyError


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


class ReviewApiError(Exception):
    def __init__(self, *, code: str, message: str, details: list[str] | None = None) -> None:
        self.code = code
        self.message = message
        self.details = details or []


app = FastAPI(title="ReviewLens Local Review API", version="0.1.0")


@app.exception_handler(ReviewApiError)
async def handle_review_api_error(_: Request, error: ReviewApiError) -> JSONResponse:
    return _error_response(error.code, error.message, error.details)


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
    if request.execution_mode == "remote" and not request.remote_model_consent:
        raise ReviewApiError(
            code="REMOTE_MODEL_CONSENT_REQUIRED",
            message="Explicit consent is required before sending review data to a remote model.",
        )

    repository = _validate_repository_path(request.repo_path)
    context = _resolve_context(request)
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


def _error_response(code: str, message: str, details: list[str]) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content=ApiErrorResponse(
            error=ApiErrorBody(code=code, message=message, details=details)
        ).model_dump(mode="json", by_alias=True),
    )

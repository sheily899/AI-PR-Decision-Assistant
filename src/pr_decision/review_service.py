"""Local task orchestration for the Review workbench API.

This adapter runs the existing validated Agent pipeline and persists the same
Session artifacts as the evaluation runner.  It never executes reviewed code.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from threading import Condition, RLock, Thread
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field

from pr_decision.agents.change_mapper import ChangeMapper
from pr_decision.agents.code_semantics import CodeSemanticReconciler, CodeSemanticResult
from pr_decision.agents.requirement import RequirementInterpreter
from pr_decision.agents.risk import RiskSynthesizer
from pr_decision.brief_renderer import render_risk_brief
from pr_decision.model_provider import (
    ModelProvider,
    ProviderBundle,
    normalize_provider_bundle,
    provider_bundle_from_settings,
)
from pr_decision.models import (
    DegradedContext,
    MappingResult,
    RequirementSet,
    RequirementSource,
    ResolvedContext,
    RiskAssessment,
)
from pr_decision.session_store import (
    SessionStore,
    combine_tool_loop_metrics,
    renumber_trace_events,
)
from pr_decision.settings_store import (
    InvalidModelSettingsError,
    LocalSettingsStore,
    ModelSettingsUpdate,
    ModelSettingsView,
    apply_settings_update,
    settings_view,
)
from pr_decision.tool_trace import TraceEvent

TaskStatus = Literal[
    "waiting_input", "running", "complete", "conservative_degradation", "failed"
]
TERMINAL_STATUSES = {"waiting_input", "complete", "conservative_degradation", "failed"}
ProviderFactory = Callable[[Any], ModelProvider | ProviderBundle]


class ReviewEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sequence: int = Field(ge=1)
    status: TaskStatus
    phase: str
    message: str


class ReviewTaskSnapshot(BaseModel):
    model_config = ConfigDict(extra="forbid")

    review_id: str
    status: TaskStatus
    input_level: Literal["L0", "L1", "L2", "L3"]
    session_id: str | None = None
    missing_information: list[str] = Field(default_factory=list)
    safe_recommendations: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    brief_available: bool = False


class ReviewArtifacts(BaseModel):
    """Validated, read-only artifacts for a completed local Review."""

    model_config = ConfigDict(extra="forbid")

    requirement: RequirementSet
    mapping: MappingResult
    risk: RiskAssessment
    code_semantics: CodeSemanticResult | None = None
    patch: str
    trace: list[TraceEvent] = Field(default_factory=list)


class ReviewNotFoundError(KeyError):
    """Raised when a task identifier is not known to the local process."""


class ReviewTaskService:
    """In-memory task state backed by auditable file-based Sessions."""

    def __init__(
        self,
        *,
        sessions_root: Path = Path("storage/sessions"),
        settings_path: Path = Path("storage/local-settings/model-settings.json"),
        provider_factory: ProviderFactory | None = None,
        run_in_background: bool = True,
    ) -> None:
        self._sessions_root = sessions_root
        self._settings_store = LocalSettingsStore(settings_path)
        self._provider_factory = provider_factory or self._default_provider_factory
        self._run_in_background = run_in_background
        self._lock = RLock()
        self._event_changed = Condition(self._lock)
        self._tasks: dict[str, ReviewTaskSnapshot] = {}
        self._events: dict[str, list[ReviewEvent]] = {}
        self._brief_paths: dict[str, Path] = {}

    def model_settings(self) -> ModelSettingsView:
        return settings_view(self._settings_store.load())

    def update_model_settings(self, update: ModelSettingsUpdate) -> ModelSettingsView:
        current = self._settings_store.load()
        updated = apply_settings_update(current, update)
        self._settings_store.save(updated)
        return settings_view(updated)

    def create(self, request: Any, context: ResolvedContext | DegradedContext) -> ReviewTaskSnapshot:
        review_id = str(uuid4())
        if isinstance(context, DegradedContext):
            snapshot = ReviewTaskSnapshot(
                review_id=review_id,
                status="waiting_input",
                input_level="L0",
                missing_information=context.missing_information,
                safe_recommendations=context.safe_recommendations,
            )
            self._register(snapshot, "context_resolution", "More input is required before analysis.")
            return snapshot

        snapshot = ReviewTaskSnapshot(
            review_id=review_id,
            status="running",
            input_level=context.input_level,
        )
        self._register(snapshot, "queued", "Review analysis is queued locally.")
        if self._run_in_background:
            Thread(target=self._execute, args=(review_id, request, context), daemon=True).start()
        else:
            self._execute(review_id, request, context)
        return self.get(review_id)

    def get(self, review_id: str) -> ReviewTaskSnapshot:
        with self._lock:
            try:
                return self._tasks[review_id].model_copy(deep=True)
            except KeyError as error:
                raise ReviewNotFoundError(review_id) from error

    def events(self, review_id: str) -> list[ReviewEvent]:
        with self._lock:
            if review_id not in self._tasks:
                raise ReviewNotFoundError(review_id)
            return [event.model_copy(deep=True) for event in self._events[review_id]]

    def wait_for_events(
        self, review_id: str, after_sequence: int
    ) -> tuple[list[ReviewEvent], bool]:
        """Return new events, waiting briefly while a local task is still running."""
        with self._event_changed:
            if review_id not in self._tasks:
                raise ReviewNotFoundError(review_id)
            if len(self._events[review_id]) <= after_sequence and (
                self._tasks[review_id].status not in TERMINAL_STATUSES
            ):
                self._event_changed.wait(timeout=1.0)
            events = self._events[review_id][after_sequence:]
            terminal = self._tasks[review_id].status in TERMINAL_STATUSES
            return [event.model_copy(deep=True) for event in events], terminal

    def brief_path(self, review_id: str) -> Path:
        with self._lock:
            if review_id not in self._tasks:
                raise ReviewNotFoundError(review_id)
            try:
                return self._brief_paths[review_id]
            except KeyError as error:
                raise FileNotFoundError(review_id) from error

    def artifacts(self, review_id: str) -> ReviewArtifacts | None:
        """Load only this task's persisted, schema-validated result artifacts."""
        with self._lock:
            try:
                snapshot = self._tasks[review_id]
            except KeyError as error:
                raise ReviewNotFoundError(review_id) from error
            if snapshot.session_id is None:
                return None
            output_dir = self._sessions_root / snapshot.session_id

        try:
            requirement = RequirementSet.model_validate_json(
                (output_dir / "requirement.json").read_text(encoding="utf-8")
            )
            mapping = MappingResult.model_validate_json(
                (output_dir / "mapping.json").read_text(encoding="utf-8")
            )
            risk = RiskAssessment.model_validate_json(
                (output_dir / "risk.json").read_text(encoding="utf-8")
            )
            code_semantics_path = output_dir / "code-semantics.json"
            code_semantics = (
                CodeSemanticResult.model_validate_json(code_semantics_path.read_text(encoding="utf-8"))
                if code_semantics_path.is_file()
                else None
            )
            patch = (output_dir / "input" / "change.patch").read_text(encoding="utf-8")
            trace_path = output_dir / "tool-trace.jsonl"
            trace = [
                TraceEvent.model_validate(json.loads(line))
                for line in trace_path.read_text(encoding="utf-8").splitlines()
                if line.strip()
            ]
        except (OSError, ValueError) as error:
            raise FileNotFoundError(review_id) from error
        return ReviewArtifacts(
            requirement=requirement,
            mapping=mapping,
            risk=risk,
            code_semantics=code_semantics,
            patch=patch,
            trace=trace,
        )

    def _register(self, snapshot: ReviewTaskSnapshot, phase: str, message: str) -> None:
        with self._lock:
            self._tasks[snapshot.review_id] = snapshot
            self._events[snapshot.review_id] = []
            self._append_event(snapshot.review_id, snapshot.status, phase, message)

    def _execute(self, review_id: str, request: Any, context: ResolvedContext) -> None:
        try:
            provider_bundle = normalize_provider_bundle(self._provider_factory(request))
            requirement_text, requirement_level, source_evidence_id = _requirement_input(context)
            self._update(review_id, "running", "requirement_interpretation", "Interpreting requirements.")
            requirement = RequirementInterpreter(provider=provider_bundle.requirement).run(
                input_level=requirement_level,
                requirement_text=requirement_text,
                source_evidence_id=source_evidence_id,
            )
            if requirement.requirement_set is None:
                self._degrade(review_id, requirement.limitations)
                return

            self._update(review_id, "running", "change_mapping", "Mapping requirements to the Diff.")
            repo_root = Path(request.repo_path) if request.repo_path else None
            mapping = ChangeMapper(provider=provider_bundle.mapping, repo_root=repo_root).run(
                requirements=requirement.requirement_set,
                patch=request.patch,
                input_level=context.input_level,
                max_tokens=8_000,
            )
            if mapping.mapping is None:
                self._degrade(review_id, mapping.limitations)
                return

            self._update(review_id, "running", "risk_synthesis", "Synthesizing review focus.")
            risk = RiskSynthesizer(provider=provider_bundle.risk).run(
                requirements=requirement.requirement_set,
                mapping=mapping.mapping,
            )
            if risk.risk_assessment is None:
                self._degrade(review_id, risk.limitations)
                return

            code_semantics = None
            if getattr(request, "include_code_semantics", False):
                self._update(
                    review_id,
                    "running",
                    "code_semantic_reconciliation",
                    "Deriving code behavior constraints.",
                )
                code_semantics = CodeSemanticReconciler(provider=provider_bundle.requirement).run(
                    mapping=mapping.mapping,
                    patch=request.patch,
                )

            output_dir = self._sessions_root / review_id
            brief = render_risk_brief(
                requirement.requirement_set,
                mapping.mapping,
                risk.risk_assessment,
            )
            SessionStore(output_dir).persist(
                session_id=review_id,
                input_level=context.input_level,
                requirement_text=requirement_text,
                patch=request.patch,
                requirement=requirement.requirement_set,
                mapping=mapping.mapping,
                risk=risk.risk_assessment,
                brief=brief,
                tool_trace=renumber_trace_events([*requirement.trace, *mapping.trace, *risk.trace]),
                metrics=combine_tool_loop_metrics(
                    [requirement.metrics, mapping.metrics, risk.metrics]
                ),
                additional_artifacts=(
                    {"code-semantics.json": code_semantics.model_dump_json(indent=2)}
                    if code_semantics is not None
                    else None
                ),
            )
            with self._lock:
                self._brief_paths[review_id] = output_dir / "brief.md"
            limitations = [*mapping.limitations, *(item.reason for item in risk.risk_assessment.limitations)]
            if limitations:
                self._update(
                    review_id,
                    "complete",
                    "complete",
                    "Analysis completed and retained reviewer-facing limitation notes.",
                    limitations,
                    brief_available=True,
                    session_id=review_id,
                )
            else:
                self._update(
                    review_id,
                    "complete",
                    "complete",
                    "Analysis completed and artifacts were saved locally.",
                    brief_available=True,
                    session_id=review_id,
                )
        except Exception:  # noqa: BLE001 - never expose provider or filesystem internals to the API
            self._update(
                review_id,
                "failed",
                "failed",
                "Analysis could not complete. The original input was retained locally.",
                ["The local analysis runtime was unavailable or returned an invalid response."],
            )

    def _default_provider_factory(self, request: Any) -> ProviderBundle:
        if request.execution_mode != "remote" or not request.remote_model_consent:
            raise RuntimeError("No local model provider is configured.")
        try:
            return provider_bundle_from_settings(self._settings_store.load())
        except InvalidModelSettingsError as error:
            raise RuntimeError(str(error)) from error

    def _degrade(self, review_id: str, limitations: list[str]) -> None:
        self._update(
            review_id,
            "conservative_degradation",
            "degraded",
            "Analysis stopped conservatively and retained the original input.",
            limitations,
        )

    def _update(
        self,
        review_id: str,
        status: TaskStatus,
        phase: str,
        message: str,
        limitations: list[str] | None = None,
        *,
        brief_available: bool = False,
        session_id: str | None = None,
    ) -> None:
        with self._lock:
            current = self._tasks[review_id]
            self._tasks[review_id] = current.model_copy(
                update={
                    "status": status,
                    "limitations": limitations if limitations is not None else current.limitations,
                    "brief_available": brief_available or current.brief_available,
                    "session_id": session_id if session_id is not None else current.session_id,
                }
            )
            self._append_event(review_id, status, phase, message)

    def _append_event(self, review_id: str, status: TaskStatus, phase: str, message: str) -> None:
        events = self._events[review_id]
        events.append(
            ReviewEvent(sequence=len(events) + 1, status=status, phase=phase, message=message)
        )
        self._event_changed.notify_all()


def _requirement_input(context: ResolvedContext) -> tuple[str, Literal["L1", "L2"], str]:
    if context.input_level == "L3":
        return (
            "No authored requirement was supplied. Infer only cautious change intent from the Diff.",
            "L2",
            "EV-DIFF-ONLY-INPUT",
        )
    text = _format_sources(context.sources)
    return text, context.input_level, "EV-REQ-INPUT"


def _format_sources(sources: list[RequirementSource]) -> str:
    parts: list[str] = []
    for source in sources:
        lines = [f"Source: {source.kind}"]
        if source.title:
            lines.append(f"Title: {source.title}")
        if source.body:
            lines.append(f"Body: {source.body}")
        if source.acceptance_criteria:
            lines.append("Acceptance criteria: " + "; ".join(source.acceptance_criteria))
        if source.constraints:
            lines.append("Constraints: " + "; ".join(source.constraints))
        parts.append("\n".join(lines))
    return "\n\n".join(parts)

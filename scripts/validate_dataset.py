"""Backward-compatible CLI wrapper for the installable dataset validator."""

from pr_decision.evaluation.dataset import (
    DatasetValidationError,
    DatasetValidationReport,
    ShowcaseCase,
    load_validated_cases,
    main,
    validate_manifest,
)

__all__ = [
    "DatasetValidationError",
    "DatasetValidationReport",
    "ShowcaseCase",
    "load_validated_cases",
    "validate_manifest",
]


if __name__ == "__main__":
    raise SystemExit(main())

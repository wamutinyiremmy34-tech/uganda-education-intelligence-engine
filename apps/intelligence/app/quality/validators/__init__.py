"""Quality gate: pass/fail verdicts (with reasons) over a QualityScore."""

from __future__ import annotations

from app.quality.validators.gate import BaseQualityGate, QualityGate, QualityGateResult

__all__ = ["BaseQualityGate", "QualityGate", "QualityGateResult"]

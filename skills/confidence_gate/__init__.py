"""Route to escalation when confidence falls below threshold."""

from dataclasses import dataclass


@dataclass
class ConfidenceDecision:
    """Outcome of the confidence gate."""

    escalate: bool
    confidence: float
    threshold: float
    reason: str


class ConfidenceGate:
    """Escalate instead of guessing when confidence is below 0.75."""

    def __init__(self, threshold: float = 0.75):
        self.threshold = threshold

    def evaluate(self, confidence: float) -> ConfidenceDecision:
        """Return escalate=True when confidence is under the configured threshold."""
        if confidence < self.threshold:
            return ConfidenceDecision(
                escalate=True,
                confidence=confidence,
                threshold=self.threshold,
                reason=f"Confidence {confidence:.2f} below threshold {self.threshold:.2f}",
            )
        return ConfidenceDecision(
            escalate=False,
            confidence=confidence,
            threshold=self.threshold,
            reason="Confidence acceptable",
        )

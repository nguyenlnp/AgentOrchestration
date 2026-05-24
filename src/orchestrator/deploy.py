"""Deployment promotion guardrails."""

from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass(frozen=True)
class DeployCredential:
    """Scoped identity used for one deployment environment."""

    identity: str
    environment: str
    scopes: frozenset[str]


@dataclass(frozen=True)
class PromotionApproval:
    """Approval record required before sensitive credentials are issued."""

    environment: str
    approver: str
    approved_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class DeploymentCredentialBroker:
    """Issues environment-specific deployment credentials after policy checks."""

    def __init__(self, credentials: dict[str, DeployCredential] | None = None):
        self._credentials = credentials or {}
        self.deployment_logs: list[dict[str, str]] = []

    def register_credential(self, credential: DeployCredential) -> None:
        if credential.environment in self._credentials:
            raise ValueError(f"credential already registered for {credential.environment}")
        self._credentials[credential.environment] = credential

    def issue_for_promotion(
        self,
        *,
        source_environment: str,
        target_environment: str,
        approval: PromotionApproval | None = None,
    ) -> DeployCredential:
        credential = self._credentials.get(target_environment)
        if credential is None:
            raise ValueError(f"no deploy credential registered for {target_environment}")
        if credential.environment != target_environment:
            raise ValueError("credential environment does not match promotion target")
        if f"deploy:{target_environment}" not in credential.scopes:
            raise PermissionError("deploy credential lacks target environment scope")
        if target_environment == "production":
            self._require_production_approval(approval)

        self.deployment_logs.append(
            {
                "source_environment": source_environment,
                "target_environment": target_environment,
                "identity": credential.identity,
            }
        )
        return credential

    @staticmethod
    def _require_production_approval(approval: PromotionApproval | None) -> None:
        if approval is None or approval.environment != "production" or not approval.approver:
            raise PermissionError("production deploy credentials require approval")


def can_modify_environment(credential: DeployCredential, environment: str) -> bool:
    return credential.environment == environment and f"deploy:{environment}" in credential.scopes

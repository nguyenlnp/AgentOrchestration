"""Tests for environment-scoped deploy credentials."""

import importlib.util
from pathlib import Path

import pytest

_DEPLOY_SPEC = importlib.util.spec_from_file_location(
    "deploy", Path(__file__).resolve().parents[1] / "src" / "orchestrator" / "deploy.py"
)
deploy = importlib.util.module_from_spec(_DEPLOY_SPEC)
_DEPLOY_SPEC.loader.exec_module(deploy)

DeployCredential = deploy.DeployCredential
DeploymentCredentialBroker = deploy.DeploymentCredentialBroker
PromotionApproval = deploy.PromotionApproval
can_modify_environment = deploy.can_modify_environment


def test_staging_credentials_cannot_modify_production_resources():
    credential = DeployCredential(
        identity="deploy-staging",
        environment="staging",
        scopes=frozenset({"deploy:staging"}),
    )

    assert can_modify_environment(credential, "staging") is True
    assert can_modify_environment(credential, "production") is False


def test_production_credentials_require_environment_approval():
    broker = DeploymentCredentialBroker(
        {
            "production": DeployCredential(
                identity="deploy-production",
                environment="production",
                scopes=frozenset({"deploy:production"}),
            )
        }
    )

    with pytest.raises(PermissionError, match="require approval"):
        broker.issue_for_promotion(
            source_environment="staging",
            target_environment="production",
        )

    credential = broker.issue_for_promotion(
        source_environment="staging",
        target_environment="production",
        approval=PromotionApproval(environment="production", approver="release-manager"),
    )

    assert credential.identity == "deploy-production"


def test_deployment_logs_identify_environment_specific_identity():
    broker = DeploymentCredentialBroker(
        {
            "staging": DeployCredential(
                identity="deploy-staging",
                environment="staging",
                scopes=frozenset({"deploy:staging"}),
            )
        }
    )

    broker.issue_for_promotion(
        source_environment="dev",
        target_environment="staging",
    )

    assert broker.deployment_logs == [
        {
            "source_environment": "dev",
            "target_environment": "staging",
            "identity": "deploy-staging",
        }
    ]


def test_cross_environment_credential_registration_is_rejected():
    broker = DeploymentCredentialBroker(
        {
            "production": DeployCredential(
                identity="deploy-shared",
                environment="staging",
                scopes=frozenset({"deploy:staging", "deploy:production"}),
            )
        }
    )

    with pytest.raises(ValueError, match="does not match"):
        broker.issue_for_promotion(
            source_environment="staging",
            target_environment="production",
            approval=PromotionApproval(environment="production", approver="release-manager"),
        )

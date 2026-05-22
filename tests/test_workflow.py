from src.orchestrator.workflow import StepStatus, WorkflowManager, WorkflowStep


def test_workflow_rejects_unresolved_template_variables():
    manager = WorkflowManager()
    workflow = manager.create_workflow("deploy", parameters={"image": "api:latest"})
    workflow.add_step(
        WorkflowStep(
            "dispatch",
            lambda target: target,
            parameters={"target": "{{ missing_cluster }}"},
        )
    )

    assert manager.execute_workflow(workflow.id) is False
    assert workflow.status is StepStatus.FAILED
    assert workflow.steps[0].status is StepStatus.FAILED
    assert workflow.steps[0].error is not None
    assert "missing_cluster" in workflow.steps[0].error


def test_workflow_renders_runtime_parameters_before_dispatch():
    manager = WorkflowManager()
    workflow = manager.create_workflow("deploy", parameters={"cluster": "prod"})
    observed = {}

    def handler(target):
        observed["target"] = target
        return "ok"

    workflow.add_step(
        WorkflowStep(
            "dispatch",
            handler,
            parameters={"target": "cluster={{ cluster }}"},
        )
    )

    assert manager.execute_workflow(workflow.id) is True
    assert workflow.status is StepStatus.COMPLETED
    assert observed == {"target": "cluster=prod"}

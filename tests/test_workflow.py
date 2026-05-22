from src.orchestrator.workflow import StepStatus, WorkflowManager, WorkflowStep


def test_failed_workflow_compensates_completed_steps_and_blocks_downstream():
    manager = WorkflowManager()
    workflow = manager.create_workflow("rollback")
    events = []

    def create_resource():
        events.append("create")
        return "resource-1"

    def compensate_resource(result):
        events.append(f"compensate:{result}")

    def fail_step():
        events.append("fail")
        raise RuntimeError("boom")

    first = WorkflowStep("create", create_resource, compensation=compensate_resource)
    failing = WorkflowStep("fail", fail_step)
    downstream = WorkflowStep("downstream", lambda: events.append("downstream"))
    workflow.add_step(first).add_step(failing).add_step(downstream)

    assert manager.execute_workflow(workflow.id) is False

    assert workflow.status is StepStatus.FAILED
    assert first.status is StepStatus.SKIPPED
    assert first.compensated is True
    assert failing.status is StepStatus.FAILED
    assert downstream.status is StepStatus.PENDING
    assert events == ["create", "fail", "compensate:resource-1"]


def test_missing_compensation_marks_completed_step_blocked():
    manager = WorkflowManager()
    workflow = manager.create_workflow("missing compensation")
    completed = WorkflowStep("create", lambda: "resource-1")
    failing = WorkflowStep("fail", lambda: (_ for _ in ()).throw(RuntimeError("boom")))
    workflow.add_step(completed).add_step(failing)

    assert manager.execute_workflow(workflow.id) is False

    assert completed.status is StepStatus.SKIPPED
    assert completed.compensated is False
    assert completed.error == "blocked after partial rollback: missing compensation"

"""
Pydantic models — these define the shape of requests and responses.
Think of them like schemas: they validate incoming JSON automatically.
"""

from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    """What the user sends TO the API."""

    error_message: str = Field(
        ...,
        min_length=1,
        description="The Kubernetes error message to diagnose",
        json_schema_extra={
            "example": "CrashLoopBackOff: back-off 5m0s restarting failed container"
        },
    )
    namespace: str = Field(
        default="default",
        description="Kubernetes namespace where the error occurred",
    )


class DiagnosisResponse(BaseModel):
    """What the API sends BACK to the user."""

    diagnosis: str = Field(
        ..., description="Plain-English explanation of what went wrong"
    )
    severity: str = Field(
        ..., description="One of: critical, warning, info"
    )
    suggested_commands: list[str] = Field(
        default_factory=list,
        description="kubectl commands to investigate or fix the issue",
    )
    runbook_steps: list[str] = Field(
        default_factory=list,
        description="Step-by-step actions to resolve the issue",
    )
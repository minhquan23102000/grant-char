"""
Pydantic models for .gantt JSON schema validation.

This module defines the data contracts for parsing and validating
.gantt JSON files according to the specified schema format.
"""

from datetime import date, datetime
from enum import Enum
from typing import Any, Optional

from loguru import logger
from pydantic import BaseModel, Field


class TaskStatus(str, Enum):
    """Enumeration of possible task statuses."""

    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    BLOCKED = "blocked"
    CANCELLED = "cancelled"


class TaskPriority(str, Enum):
    """Enumeration of task priority levels."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class TaskType(str, Enum):
    """Enumeration of hierarchical task types."""

    PROGRAM = "program"
    PROJECT = "project"
    TASK = "task"


class TimeUnit(str, Enum):
    """Enumeration of timeline unit types."""

    DAY = "day"
    WEEK = "week"
    HALF_SPRINT = "half_sprint"


class Resource(BaseModel):
    """Model representing a project resource."""

    id: str = Field(..., description="Unique identifier for the resource")
    name: str = Field(..., description="Human-readable name of the resource")
    role: Optional[str] = Field(None, description="Role or job title of the resource")
    email: Optional[str] = Field(None, description="Contact email for the resource")


class Task(BaseModel):
    """Model representing a project task with scheduling and dependency information."""

    id: str = Field(..., description="Unique identifier for the task")
    name: str = Field(..., description="Human-readable name of the task")
    description: Optional[str] = Field(
        None, description="Detailed description of the task"
    )
    start_date: date = Field(..., description="Planned start date for the task")
    end_date: date = Field(..., description="Planned end date for the task")
    status: TaskStatus = Field(
        default=TaskStatus.NOT_STARTED, description="Current status of the task"
    )
    priority: TaskPriority = Field(
        default=TaskPriority.MEDIUM, description="Priority level of the task"
    )
    progress_percent: int = Field(
        default=0, ge=0, le=100, description="Completion percentage (0-100)"
    )
    assigned_resources: list[str] = Field(
        default_factory=list, description="List of resource IDs assigned to this task"
    )
    dependencies: list[str] = Field(
        default_factory=list,
        description="List of task IDs that must be completed before this task can start",
    )


class HierarchicalTask(BaseModel):
    """Model representing a hierarchical task with parent-child relationships."""

    id: str = Field(..., description="Unique identifier for the task")
    name: str = Field(..., description="Human-readable name of the task")
    description: str | None = Field(
        None, description="Detailed description of the task"
    )
    type: TaskType = Field(..., description="Type of task (program, project, task)")
    start_date: date = Field(..., description="Planned start date for the task")
    end_date: date = Field(..., description="Planned end date for the task")
    status: TaskStatus = Field(
        default=TaskStatus.NOT_STARTED, description="Current status of the task"
    )
    priority: TaskPriority = Field(
        default=TaskPriority.MEDIUM, description="Priority level of the task"
    )
    progress_percent: int = Field(
        default=0, ge=0, le=100, description="Completion percentage (0-100)"
    )
    assigned_resources: list[str] = Field(
        default_factory=list, description="List of resource IDs assigned to this task"
    )
    dependencies: list[str] = Field(
        default_factory=list,
        description="List of task IDs that must be completed before this task can start",
    )
    subtasks: list["HierarchicalTask"] = Field(
        default_factory=list, description="List of child tasks"
    )
    parent_id: str | None = Field(
        None, description="ID of parent task for reference tracking"
    )
    level: int = Field(
        default=0, description="Hierarchy depth (0=program, 1=project, 2=task)"
    )
    color: str | None = Field(
        None, description="Optional color code for visual representation"
    )


class TimelineConfig(BaseModel):
    """Model representing timeline display configuration."""

    unit: TimeUnit = Field(
        default=TimeUnit.HALF_SPRINT, description="Timeline unit for display"
    )
    sprint_length_weeks: int = Field(default=2, description="Sprint length in weeks")
    start_date: date = Field(..., description="Timeline start date")
    end_date: date = Field(..., description="Timeline end date")


class ProjectMetadata(BaseModel):
    """Model representing project-level metadata and configuration."""

    name: str = Field(..., description="Project name")
    description: Optional[str] = Field(None, description="Project description")
    start_date: date = Field(..., description="Project start date")
    end_date: Optional[date] = Field(None, description="Project end date (optional)")
    created_by: Optional[str] = Field(None, description="Name of project creator")
    created_at: Optional[datetime] = Field(
        default_factory=datetime.now, description="Project creation timestamp"
    )


class GanttData(BaseModel):
    """Root model representing the complete .gantt file data structure."""

    metadata: ProjectMetadata = Field(
        ..., description="Project metadata and general information"
    )
    resources: list[Resource] = Field(
        default_factory=list, description="List of available project resources"
    )
    tasks: list[HierarchicalTask] = Field(
        ..., description="List of project tasks (supports hierarchy)"
    )
    timeline_config: TimelineConfig | None = Field(
        None, description="Optional timeline display configuration"
    )


# Export all models for easy importing
__all__ = [
    "TaskStatus",
    "TaskPriority",
    "TaskType",
    "TimeUnit",
    "Resource",
    "Task",
    "HierarchicalTask",
    "TimelineConfig",
    "ProjectMetadata",
    "GanttData",
]

"""
Contract definitions for the Gantt Chart CLI tool.

This package defines the data contracts and schemas used across
all bounded contexts for inter-context communication.
"""

from .gantt_schema import (
    GanttData,
    ProjectMetadata,
    Task,
    HierarchicalTask,
    Resource,
    TaskStatus,
    TaskPriority,
)

__all__ = [
    "GanttData",
    "ProjectMetadata", 
    "Task",
    "HierarchicalTask",
    "Resource",
    "TaskStatus",
    "TaskPriority",
]

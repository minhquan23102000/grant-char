"""
Core domain entities for data processing.

This module contains the business entities and rules for task dependencies, 
scheduling, and resource management within the DataProcessing bounded context.
"""

from datetime import date, timedelta
from typing import Optional
from dataclasses import dataclass, field

from loguru import logger


@dataclass
class Timeline:
    """
    Value object representing a time period with start and end dates.
    
    Provides utility methods for timeline calculations and validations.
    """
    
    start_date: date
    end_date: date
    
    def __post_init__(self) -> None:
        """Validate timeline consistency after initialization."""
        if self.end_date < self.start_date:
            raise ValueError("End date cannot be before start date")
        logger.debug(f"Created timeline: {self.start_date} to {self.end_date}")
    
    @property
    def duration_days(self) -> int:
        """Calculate the duration of the timeline in days."""
        return (self.end_date - self.start_date).days + 1
    
    def overlaps_with(self, other: 'Timeline') -> bool:
        """
        Check if this timeline overlaps with another timeline.
        
        Args:
            other: Another timeline to check for overlap
            
        Returns:
            True if the timelines overlap, False otherwise
        """
        return (
            self.start_date <= other.end_date and 
            other.start_date <= self.end_date
        )
    
    def contains_date(self, target_date: date) -> bool:
        """
        Check if a specific date falls within this timeline.
        
        Args:
            target_date: Date to check
            
        Returns:
            True if the date is within the timeline, False otherwise
        """
        return self.start_date <= target_date <= self.end_date
    
    def extend_to_include(self, target_date: date) -> 'Timeline':
        """
        Create a new timeline extended to include the target date.
        
        Args:
            target_date: Date that must be included in the new timeline
            
        Returns:
            New Timeline object extended as necessary
        """
        new_start = min(self.start_date, target_date)
        new_end = max(self.end_date, target_date)
        return Timeline(start_date=new_start, end_date=new_end)


@dataclass
class ProcessedTask:
    """
    Domain entity representing a processed task with calculated scheduling information.
    
    This extends the contract Task model with computed fields and business logic
    specific to the DataProcessing context.
    """
    
    id: str
    name: str
    description: Optional[str]
    timeline: Timeline
    status: str
    priority: str
    progress_percent: int
    assigned_resources: list[str] = field(default_factory=list)
    dependencies: list[str] = field(default_factory=list)
    
    # Computed fields for scheduling
    effective_start_date: Optional[date] = None
    effective_end_date: Optional[date] = None
    is_critical_path: bool = False
    slack_days: int = 0
    
    def __post_init__(self) -> None:
        """Initialize computed fields after object creation."""
        if self.effective_start_date is None:
            self.effective_start_date = self.timeline.start_date
        if self.effective_end_date is None:
            self.effective_end_date = self.timeline.end_date
            
        logger.debug(f"Created processed task: {self.id} ({self.timeline.duration_days} days)")
    
    @property
    def duration_days(self) -> int:
        """Get the task duration in days."""
        return self.timeline.duration_days
    
    @property
    def is_completed(self) -> bool:
        """Check if the task is completed."""
        return self.progress_percent >= 100 or self.status.lower() == "completed"
    
    @property
    def is_blocked(self) -> bool:
        """Check if the task is currently blocked."""
        return self.status.lower() == "blocked"
    
    @property
    def is_overdue(self) -> bool:
        """
        Check if the task is overdue based on current date.
        
        A task is overdue if its effective end date has passed
        and it's not completed.
        """
        if self.is_completed:
            return False
        
        current_date = date.today()
        return (
            self.effective_end_date is not None and
            current_date > self.effective_end_date
        )
    
    def calculate_slack(self, project_end_date: date) -> int:
        """
        Calculate the slack (float) days for this task.
        
        Args:
            project_end_date: The overall project end date
            
        Returns:
            Number of days this task can be delayed without affecting the project
        """
        if self.effective_end_date is None:
            return 0
        
        slack = (project_end_date - self.effective_end_date).days
        self.slack_days = max(0, slack)
        return self.slack_days
    
    def update_effective_dates(self, start_date: date, end_date: date) -> None:
        """
        Update the effective start and end dates based on dependency analysis.
        
        Args:
            start_date: New effective start date
            end_date: New effective end date
        """
        if end_date < start_date:
            raise ValueError("Effective end date cannot be before start date")
        
        self.effective_start_date = start_date
        self.effective_end_date = end_date
        
        logger.debug(
            f"Updated effective dates for task {self.id}: "
            f"{start_date} to {end_date}"
        )
    
    def can_start_on(self, target_date: date, completed_dependencies: set[str]) -> bool:
        """
        Check if the task can start on a given date.
        
        Args:
            target_date: The proposed start date
            completed_dependencies: Set of completed dependency task IDs
            
        Returns:
            True if the task can start on the target date, False otherwise
        """
        # Check if all dependencies are completed
        if not set(self.dependencies).issubset(completed_dependencies):
            return False
        
        # Check if the target date is not before the planned start
        if target_date < self.timeline.start_date:
            return False
        
        # Check if the task is not blocked
        if self.is_blocked:
            return False
        
        return True


@dataclass
class ProcessedResource:
    """
    Domain entity representing a processed resource with workload information.
    
    Extends the contract Resource model with computed fields for resource management.
    """
    
    id: str
    name: str
    role: Optional[str] = None
    email: Optional[str] = None
    
    # Computed fields for resource management
    assigned_tasks: list[str] = field(default_factory=list)
    workload_days: int = 0
    utilization_percent: float = 0.0
    
    def __post_init__(self) -> None:
        """Initialize computed fields after object creation."""
        logger.debug(f"Created processed resource: {self.id} ({self.name})")
    
    @property
    def is_overallocated(self) -> bool:
        """Check if the resource is over-allocated (>100% utilization)."""
        return self.utilization_percent > 100.0
    
    @property
    def available_capacity_percent(self) -> float:
        """Calculate the available capacity as a percentage."""
        return max(0.0, 100.0 - self.utilization_percent)
    
    def calculate_workload(self, task_durations: dict[str, int]) -> None:
        """
        Calculate the total workload for this resource.
        
        Args:
            task_durations: Dictionary mapping task IDs to their durations in days
        """
        self.workload_days = sum(
            task_durations.get(task_id, 0) 
            for task_id in self.assigned_tasks
        )
        
        logger.debug(f"Resource {self.id} workload: {self.workload_days} days")
    
    def calculate_utilization(self, project_duration_days: int) -> None:
        """
        Calculate resource utilization as a percentage of project duration.
        
        Args:
            project_duration_days: Total project duration in days
        """
        if project_duration_days <= 0:
            self.utilization_percent = 0.0
        else:
            self.utilization_percent = (self.workload_days / project_duration_days) * 100.0
        
        logger.debug(
            f"Resource {self.id} utilization: {self.utilization_percent:.1f}%"
        )
    
    def assign_task(self, task_id: str) -> None:
        """
        Assign a task to this resource.
        
        Args:
            task_id: ID of the task to assign
        """
        if task_id not in self.assigned_tasks:
            self.assigned_tasks.append(task_id)
            logger.debug(f"Assigned task {task_id} to resource {self.id}")
    
    def unassign_task(self, task_id: str) -> None:
        """
        Unassign a task from this resource.
        
        Args:
            task_id: ID of the task to unassign
        """
        if task_id in self.assigned_tasks:
            self.assigned_tasks.remove(task_id)
            logger.debug(f"Unassigned task {task_id} from resource {self.id}")


# Export all domain entities
__all__ = [
    "Timeline",
    "ProcessedTask", 
    "ProcessedResource",
]

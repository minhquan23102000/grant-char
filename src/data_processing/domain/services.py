"""
Domain services for data processing business logic.

This module contains the core business services for transforming raw Gantt data
into processed entities with calculated dependencies and resource allocations.
"""

from datetime import date, timedelta
from typing import Optional
from collections import defaultdict, deque

from loguru import logger

from ...contracts import GanttData, Task, Resource, HierarchicalTask
from ..adapters.hierarchical_flattener import flatten_hierarchical_tasks, convert_hierarchical_to_flat_tasks
from .entities import ProcessedTask, ProcessedResource, Timeline


class TaskDependencyResolver:
    """
    Service for resolving task dependencies and calculating effective start dates.
    
    Uses topological sorting to determine the correct task execution order
    and calculates critical path analysis.
    """
    
    def __init__(self) -> None:
        """Initialize the dependency resolver."""
        self._dependency_graph: dict[str, list[str]] = {}
        self._task_lookup: dict[str, ProcessedTask] = {}
    
    def resolve_dependencies(self, tasks: list[ProcessedTask]) -> list[ProcessedTask]:
        """
        Resolve task dependencies and calculate effective dates.
        
        Args:
            tasks: List of processed tasks to analyze
            
        Returns:
            List of tasks with updated effective dates based on dependencies
            
        Raises:
            ValueError: If circular dependencies are detected
        """
        logger.info(f"Resolving dependencies for {len(tasks)} tasks")
        
        self._build_dependency_graph(tasks)
        execution_order = self._topological_sort()
        self._calculate_effective_dates(execution_order)
        
        logger.info("Successfully resolved all task dependencies")
        return [self._task_lookup[task_id] for task_id in execution_order]
    
    def find_critical_path(self, tasks: list[ProcessedTask], project_end_date: date) -> list[str]:
        """
        Identify the critical path through the project.
        
        Args:
            tasks: List of processed tasks
            project_end_date: Overall project end date
            
        Returns:
            List of task IDs on the critical path
        """
        logger.info("Calculating critical path")
        
        critical_path = []
        
        # Calculate slack for each task
        for task in tasks:
            task.calculate_slack(project_end_date)
            if task.slack_days == 0:
                task.is_critical_path = True
                critical_path.append(task.id)
        
        logger.info(f"Critical path contains {len(critical_path)} tasks")
        return critical_path
    
    def _build_dependency_graph(self, tasks: list[ProcessedTask]) -> None:
        """Build internal dependency graph and task lookup."""
        self._dependency_graph = {}
        self._task_lookup = {task.id: task for task in tasks}
        
        for task in tasks:
            self._dependency_graph[task.id] = task.dependencies.copy()
    
    def _topological_sort(self) -> list[str]:
        """
        Perform topological sort to determine task execution order.
        
        Returns:
            List of task IDs in execution order
            
        Raises:
            ValueError: If circular dependencies are detected
        """
        # Calculate in-degrees
        in_degree = defaultdict(int)
        for task_id in self._dependency_graph:
            in_degree[task_id] = 0
        
        for task_id, deps in self._dependency_graph.items():
            for dep in deps:
                in_degree[task_id] += 1
        
        # Initialize queue with tasks that have no dependencies
        queue = deque([
            task_id for task_id, degree in in_degree.items() 
            if degree == 0
        ])
        
        execution_order = []
        
        while queue:
            current_task = queue.popleft()
            execution_order.append(current_task)
            
            # Remove this task from dependency lists and update in-degrees
            for task_id, deps in self._dependency_graph.items():
                if current_task in deps:
                    in_degree[task_id] -= 1
                    if in_degree[task_id] == 0:
                        queue.append(task_id)
        
        # Check for circular dependencies
        if len(execution_order) != len(self._dependency_graph):
            raise ValueError("Circular dependencies detected in task graph")
        
        logger.debug(f"Task execution order: {execution_order}")
        return execution_order
    
    def _calculate_effective_dates(self, execution_order: list[str]) -> None:
        """
        Calculate effective start and end dates based on dependency order.
        
        Args:
            execution_order: List of task IDs in execution order
        """
        # Track when each task actually completes
        completion_dates: dict[str, date] = {}
        
        for task_id in execution_order:
            task = self._task_lookup[task_id]
            
            # Find the latest completion date of all dependencies
            earliest_start = task.timeline.start_date
            
            for dep_id in task.dependencies:
                if dep_id in completion_dates:
                    # Task can start the day after dependency completes
                    dep_end = completion_dates[dep_id] + timedelta(days=1)
                    earliest_start = max(earliest_start, dep_end)
            
            # Calculate new effective dates
            duration = task.timeline.duration_days
            effective_end = earliest_start + timedelta(days=duration - 1)
            
            task.update_effective_dates(earliest_start, effective_end)
            completion_dates[task_id] = effective_end
            
            logger.debug(
                f"Task {task_id} effective dates: {earliest_start} to {effective_end}"
            )


class ResourceAllocationService:
    """
    Service for managing resource allocation and workload calculations.
    
    Handles resource assignment validation and utilization analysis.
    """
    
    def calculate_resource_allocations(
        self,
        resources: list[Resource],
        tasks: list[ProcessedTask],
        project_timeline: Timeline
    ) -> list[ProcessedResource]:
        """
        Calculate resource allocations and utilization metrics.
        
        Args:
            resources: List of project resources
            tasks: List of processed tasks
            project_timeline: Overall project timeline
            
        Returns:
            List of processed resources with allocation data
        """
        logger.info(f"Calculating allocations for {len(resources)} resources")
        
        processed_resources = []
        
        for resource in resources:
            processed_resource = ProcessedResource(
                id=resource.id,
                name=resource.name,
                role=resource.role,
                email=resource.email
            )
            
            # Find all tasks assigned to this resource
            assigned_tasks = [
                task for task in tasks 
                if resource.id in task.assigned_resources
            ]
            
            processed_resource.assigned_tasks = [task.id for task in assigned_tasks]
            
            # Calculate workload and utilization
            task_durations = {task.id: task.duration_days for task in assigned_tasks}
            processed_resource.calculate_workload(task_durations)
            processed_resource.calculate_utilization(project_timeline.duration_days)
            
            processed_resources.append(processed_resource)
            
            logger.debug(
                f"Resource {resource.id}: {len(assigned_tasks)} tasks, "
                f"{processed_resource.utilization_percent:.1f}% utilization"
            )
        
        return processed_resources
    
    def validate_resource_assignments(
        self, 
        tasks: list[ProcessedTask], 
        available_resources: set[str]
    ) -> list[str]:
        """
        Validate that all resource assignments reference existing resources.
        
        Args:
            tasks: List of tasks to validate
            available_resources: Set of available resource IDs
            
        Returns:
            List of validation error messages (empty if all valid)
        """
        errors = []
        
        for task in tasks:
            for resource_id in task.assigned_resources:
                if resource_id not in available_resources:
                    errors.append(
                        f"Task '{task.id}' references unknown resource '{resource_id}'"
                    )
        
        if errors:
            logger.warning(f"Found {len(errors)} resource assignment errors")
        else:
            logger.info("All resource assignments are valid")
        
        return errors
    
    def find_overallocated_resources(
        self, 
        resources: list[ProcessedResource]
    ) -> list[ProcessedResource]:
        """
        Identify resources that are over-allocated.
        
        Args:
            resources: List of processed resources to check
            
        Returns:
            List of over-allocated resources
        """
        overallocated = [r for r in resources if r.is_overallocated]
        
        if overallocated:
            logger.warning(f"Found {len(overallocated)} over-allocated resources")
            for resource in overallocated:
                logger.warning(
                    f"Resource {resource.id} is {resource.utilization_percent:.1f}% utilized"
                )
        
        return overallocated


class GanttDataProcessor:
    """
    Main service for transforming raw Gantt data into processed domain entities.
    
    Orchestrates the entire data processing workflow including dependency resolution,
    resource allocation, and timeline calculations.
    """
    
    def __init__(self) -> None:
        """Initialize the data processor with its sub-services."""
        self.dependency_resolver = TaskDependencyResolver()
        self.resource_service = ResourceAllocationService()
    
    def process_gantt_data(self, gantt_data: GanttData) -> tuple[
        list[ProcessedTask], 
        list[ProcessedResource], 
        Timeline
    ]:
        """
        Process raw Gantt data into domain entities.
        
        Args:
            gantt_data: Validated Gantt data from contracts
            
        Returns:
            Tuple of (processed_tasks, processed_resources, project_timeline)
            
        Raises:
            ValueError: If data processing fails due to invalid data
        """
        logger.info(f"Processing Gantt data for project '{gantt_data.metadata.name}'")
        
        # Create project timeline
        project_end_date = gantt_data.metadata.end_date or self._calculate_project_end_date(gantt_data.tasks)
        project_timeline = Timeline(
            start_date=gantt_data.metadata.start_date,
            end_date=project_end_date
        )
        
        # Handle hierarchical vs flat tasks
        if gantt_data.tasks and hasattr(gantt_data.tasks[0], 'subtasks'):
            # Hierarchical tasks - flatten while preserving hierarchy metadata
            flattened_hierarchical = flatten_hierarchical_tasks(gantt_data.tasks)
            processed_tasks = self._convert_hierarchical_tasks_to_processed(flattened_hierarchical)
        else:
            # Flat tasks - convert normally 
            flat_tasks = convert_hierarchical_to_flat_tasks(gantt_data.tasks)
            processed_tasks = self._convert_tasks_to_processed(flat_tasks)
        
        # Resolve dependencies and calculate effective dates
        processed_tasks = self.dependency_resolver.resolve_dependencies(processed_tasks)
        
        # Calculate critical path
        critical_path = self.dependency_resolver.find_critical_path(
            processed_tasks, project_end_date
        )
        
        # Process resources and calculate allocations
        processed_resources = self.resource_service.calculate_resource_allocations(
            gantt_data.resources, processed_tasks, project_timeline
        )
        
        # Validate resource assignments
        available_resource_ids = {r.id for r in gantt_data.resources}
        validation_errors = self.resource_service.validate_resource_assignments(
            processed_tasks, available_resource_ids
        )
        
        if validation_errors:
            raise ValueError(f"Resource validation failed: {'; '.join(validation_errors)}")
        
        # Check for over-allocated resources
        overallocated = self.resource_service.find_overallocated_resources(processed_resources)
        if overallocated:
            logger.warning("Some resources are over-allocated - consider rebalancing")
        
        logger.info(
            f"Successfully processed project: {len(processed_tasks)} tasks, "
            f"{len(processed_resources)} resources, {len(critical_path)} critical path tasks"
        )
        
        return processed_tasks, processed_resources, project_timeline
    
    def _convert_tasks_to_processed(self, tasks: list[Task]) -> list[ProcessedTask]:
        """Convert contract Task objects to ProcessedTask entities."""
        processed_tasks = []
        
        for task in tasks:
            timeline = Timeline(
                start_date=task.start_date,
                end_date=task.end_date
            )
            
            processed_task = ProcessedTask(
                id=task.id,
                name=task.name,
                description=task.description,
                timeline=timeline,
                status=task.status.value,
                priority=task.priority.value,
                progress_percent=task.progress_percent,
                assigned_resources=task.assigned_resources.copy(),
                dependencies=task.dependencies.copy()
            )
            
            processed_tasks.append(processed_task)
        
        return processed_tasks
    
    def _convert_hierarchical_tasks_to_processed(self, hierarchical_tasks: list[HierarchicalTask]) -> list[ProcessedTask]:
        """Convert hierarchical Task objects to ProcessedTask entities while preserving hierarchy."""
        processed_tasks = []
        
        for htask in hierarchical_tasks:
            timeline = Timeline(
                start_date=htask.start_date,
                end_date=htask.end_date
            )
            
            processed_task = ProcessedTask(
                id=htask.id,
                name=htask.name,
                description=htask.description,
                timeline=timeline,
                status=htask.status.value,
                priority=htask.priority.value,
                progress_percent=htask.progress_percent,
                assigned_resources=htask.assigned_resources.copy(),
                dependencies=htask.dependencies.copy()
            )
            
            # Add hierarchy metadata to the processed task
            if hasattr(processed_task, '__dict__'):
                processed_task.__dict__['hierarchy_level'] = htask.level
                processed_task.__dict__['parent_id'] = htask.parent_id
                processed_task.__dict__['task_type'] = htask.type.value
            
            processed_tasks.append(processed_task)
        
        return processed_tasks
    
    def _calculate_project_end_date(self, tasks: list[Task]) -> date:
        """Calculate project end date from task end dates if not provided."""
        if not tasks:
            return date.today()
        
        return max(task.end_date for task in tasks)


# Export all services
__all__ = [
    "TaskDependencyResolver",
    "ResourceAllocationService", 
    "GanttDataProcessor",
]

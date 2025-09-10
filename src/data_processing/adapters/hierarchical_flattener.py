"""
Utility for flattening hierarchical task structures.

This module provides functionality to convert a hierarchical task structure
into a flat list while preserving parent-child relationships.
"""

from typing import List, Optional

from loguru import logger
from ...contracts.gantt_schema import HierarchicalTask, Task


def flatten_hierarchical_tasks(
    hierarchical_tasks: List[HierarchicalTask],
    include_subtasks: bool = True
) -> List[HierarchicalTask]:
    """
    Flatten a hierarchical task structure into a single list.
    
    Args:
        hierarchical_tasks: List of top-level hierarchical tasks
        include_subtasks: Whether to include subtasks in the flattened list
        
    Returns:
        Flat list of all tasks
        
    Example:
        >>> flat_tasks = flatten_hierarchical_tasks(gantt_data.tasks)
        >>> print(f"Flattened {len(flat_tasks)} total tasks")
    """
    logger.debug(f"Flattening hierarchical structure with {len(hierarchical_tasks)} top-level tasks")
    
    if not include_subtasks:
        return hierarchical_tasks.copy()
    
    flat_tasks: List[HierarchicalTask] = []
    
    def _flatten_recursive(tasks: List[HierarchicalTask]) -> None:
        for task in tasks:
            # Add the current task to the flat list
            flat_tasks.append(task)
            
            # Recursively process subtasks if any
            if task.subtasks:
                _flatten_recursive(task.subtasks)
    
    # Start the recursive flattening
    _flatten_recursive(hierarchical_tasks)
    
    logger.info(f"Flattened hierarchical structure: {len(flat_tasks)} total tasks")
    return flat_tasks


def convert_hierarchical_to_flat_tasks(
    hierarchical_tasks: List[HierarchicalTask]
) -> List[Task]:
    """
    Convert hierarchical tasks to regular Task objects for backward compatibility.
    
    Args:
        hierarchical_tasks: List of hierarchical tasks
        
    Returns:
        List of regular Task objects
        
    Example:
        >>> flat_tasks = convert_hierarchical_to_flat_tasks(gantt_data.tasks)
        >>> print(f"Converted {len(flat_tasks)} tasks to flat format")
    """
    logger.debug("Converting hierarchical tasks to flat Task objects")
    
    # First flatten the hierarchy
    flattened = flatten_hierarchical_tasks(hierarchical_tasks)
    
    # Convert each HierarchicalTask to a Task
    flat_tasks = []
    for htask in flattened:
        task = Task(
            id=htask.id,
            name=htask.name,
            description=htask.description,
            start_date=htask.start_date,
            end_date=htask.end_date,
            status=htask.status,
            priority=htask.priority,
            progress_percent=htask.progress_percent,
            assigned_resources=htask.assigned_resources,
            dependencies=htask.dependencies
        )
        flat_tasks.append(task)
    
    logger.info(f"Converted {len(flat_tasks)} hierarchical tasks to flat format")
    return flat_tasks


# Export all functions
__all__ = [
    "flatten_hierarchical_tasks",
    "convert_hierarchical_to_flat_tasks",
]

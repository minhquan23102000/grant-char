"""
Hierarchical JSON parser adapter for .gantt files with nested task structures.

This module provides the HierarchicalJsonParser class for parsing JSON-formatted
.gantt files that contain hierarchical task structures while maintaining 
backward compatibility with flat task lists.
"""

from datetime import date
from typing import Any
from pathlib import Path

from loguru import logger
from pydantic import ValidationError

from ...contracts.gantt_schema import (
    GanttData, HierarchicalTask, ProjectMetadata, 
    Resource, TimelineConfig, TaskType, Task
)
from ..ports.data_parser import DataParserPort, ParseError
from .hierarchical_flattener import flatten_hierarchical_tasks, convert_hierarchical_to_flat_tasks


class HierarchicalJsonParser(DataParserPort):
    """
    Concrete adapter for parsing hierarchical JSON-formatted .gantt files.
    
    Extends the base JsonGanttParser to handle hierarchical task structures
    with parent-child relationships while maintaining full backward compatibility
    with flat task lists.
    """
    
    SUPPORTED_EXTENSIONS = ['.json', '.gantt']
    
    def __init__(self):
        """Initialize the hierarchical parser."""
        self._gantt_data = None
    
    def parse_file(self, file_path: Path) -> GanttData:
        """
        Parse a hierarchical JSON file and return validated Gantt data.
        
        Args:
            file_path: Path to the JSON file to parse
            
        Returns:
            Validated GanttData object with hierarchical task structure
            
        Raises:
            FileNotFoundError: If the file doesn't exist
            ValueError: If the file contains invalid data
            ParseError: If JSON parsing fails
            
        Example:
            >>> parser = HierarchicalJsonParser()
            >>> gantt_data = parser.parse_file(Path("hierarchical_project.gantt"))
            >>> print(f"Parsed {len(gantt_data.tasks)} top-level tasks")
        """
        logger.info(f"Parsing hierarchical Gantt file: {file_path}")
        
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        if not self.validate_format(file_path):
            raise ParseError(
                f"Unsupported file extension: {file_path.suffix}. "
                f"Supported extensions: {', '.join(self.SUPPORTED_EXTENSIONS)}"
            )
        
        try:
            file_content = file_path.read_text(encoding='utf-8')
            return self.parse_string(file_content)
            
        except UnicodeDecodeError as e:
            raise ParseError(f"Failed to decode file as UTF-8: {e}")
        except PermissionError:
            raise ParseError(f"Permission denied reading file: {file_path}")
        except OSError as e:
            raise ParseError(f"OS error reading file: {e}")
    
    def parse_string(self, data_string: str) -> GanttData:
        """
        Parse a hierarchical JSON string and return validated Gantt data.
        
        Args:
            data_string: String containing hierarchical JSON data to parse
            
        Returns:
            Validated GanttData object
            
        Raises:
            ValueError: If the string contains invalid data
            ParseError: If JSON parsing fails
            
        Example:
            >>> parser = HierarchicalJsonParser()
            >>> json_str = '{"metadata": {...}, "tasks": [...]}'
            >>> gantt_data = parser.parse_string(json_str)
        """
        logger.debug("Parsing hierarchical JSON string data")
        
        if not data_string.strip():
            raise ParseError("Input data string is empty")
        
        try:
            import json
            raw_data = json.loads(data_string)
            
            # Validate basic structure
            self._validate_basic_structure(raw_data)
            
            # Parse hierarchical data
            gantt_data = self.parse_hierarchical_data(raw_data)
            
            logger.info(
                f"Successfully parsed hierarchical Gantt data: "
                f"{len(gantt_data.tasks)} top-level tasks"
            )
            
            return gantt_data
            
        except json.JSONDecodeError as e:
            raise ParseError(
                f"Invalid JSON format: {e.msg}",
                line_number=e.lineno,
                column=e.colno
            )
        except ValidationError as e:
            self._handle_validation_error(e)
        except Exception as e:
            raise ParseError(f"Unexpected error during parsing: {e}")
    
    def parse_hierarchical_data(self, data: dict) -> GanttData:
        """
        Parse hierarchical JSON data maintaining parent-child relationships.
        
        Args:
            data: Dictionary containing parsed JSON data
            
        Returns:
            GanttData object with hierarchical task structure
            
        Raises:
            ValidationError: If data validation fails
            
        Example:
            >>> parser = HierarchicalJsonParser()
            >>> raw_data = {"metadata": {...}, "tasks": [...]}
            >>> gantt_data = parser.parse_hierarchical_data(raw_data)
        """
        logger.debug("Processing hierarchical data structure")
        
        try:
            # Parse metadata
            metadata_dict = data.get('metadata', {})
            metadata = ProjectMetadata(**metadata_dict)
            
            # Parse resources
            resources_data = data.get('resources', [])
            resources = [Resource(**resource_data) for resource_data in resources_data]
            
            # Parse timeline config if present
            timeline_config = None
            if 'timeline_config' in data:
                timeline_config = TimelineConfig(**data['timeline_config'])
            
            # Parse hierarchical tasks
            tasks_data = data.get('tasks', [])
            hierarchical_tasks = self.flatten_with_hierarchy(tasks_data)
            
            # Create GanttData object
            gantt_data = GanttData(
                metadata=metadata,
                resources=resources,
                tasks=hierarchical_tasks,
                timeline_config=timeline_config
            )
            
            # Store for later flattening
            self._gantt_data = gantt_data
            
            # Count all tasks at all levels
            flattened = flatten_hierarchical_tasks(hierarchical_tasks)
            all_task_count = len(flattened)
            
            logger.info(f"Parsed hierarchical structure with {len(hierarchical_tasks)} top-level tasks")
            logger.info(f"Total tasks in hierarchy: {all_task_count}")
            
            return gantt_data
            
        except ValidationError:
            raise  # Re-raise validation errors
        except Exception as e:
            raise ParseError(f"Failed to parse hierarchical data: {e}")
    
    def flatten_with_hierarchy(
        self, 
        tasks: list[dict], 
        parent_id: str | None = None, 
        level: int = 0
    ) -> list[HierarchicalTask]:
        """
        Recursively process hierarchical tasks while maintaining structure.
        
        Args:
            tasks: List of task dictionaries (may contain subtasks)
            parent_id: ID of parent task (None for top-level tasks)
            level: Current hierarchy level (0-indexed)
            
        Returns:
            List of HierarchicalTask objects with processed subtasks
            
        Example:
            >>> parser = HierarchicalJsonParser()
            >>> tasks_data = [{"id": "task1", "subtasks": [...]}]
            >>> processed = parser.flatten_with_hierarchy(tasks_data)
        """
        processed_tasks: list[HierarchicalTask] = []
        
        for task_data in tasks:
            try:
                # Extract subtasks before creating main task
                subtasks_data = task_data.pop('subtasks', [])
                
                # Set parent relationship
                if parent_id is not None:
                    task_data['parent_id'] = parent_id
                
                # Set hierarchy level
                task_data['level'] = level
                
                # Ensure task type is set (default to 'task' for backward compatibility)
                if 'type' not in task_data:
                    task_data['type'] = TaskType.TASK.value
                
                # Calculate dates from children if needed
                if subtasks_data and 'start_date' not in task_data:
                    start_date, end_date = self.calculate_parent_dates(subtasks_data)
                    task_data['start_date'] = start_date.isoformat()
                    task_data['end_date'] = end_date.isoformat()
                
                # Create the main task
                task = HierarchicalTask(**task_data)
                
                # Recursively process subtasks
                if subtasks_data:
                    task.subtasks = self.flatten_with_hierarchy(
                        subtasks_data, 
                        parent_id=task.id, 
                        level=level + 1
                    )
                    
                    logger.debug(
                        f"Processed task {task.id} with {len(task.subtasks)} subtasks "
                        f"at level {level}"
                    )
                
                processed_tasks.append(task)
                
            except ValidationError as e:
                logger.error(f"Failed to create task from data: {task_data}")
                raise  # Re-raise ValidationError for proper error handling
            except Exception as e:
                logger.error(f"Unexpected error processing task: {e}")
                raise ParseError(f"Task processing error: {e}")
        
        logger.debug(f"Processed {len(processed_tasks)} tasks at level {level}")
        return processed_tasks
    
    def calculate_parent_dates(self, subtasks_data: list[dict]) -> tuple[date, date]:
        """
        Calculate parent task dates from child task ranges.
        
        Args:
            subtasks_data: List of subtask dictionaries
            
        Returns:
            Tuple of (earliest_start_date, latest_end_date)
            
        Raises:
            ValueError: If no valid dates found in subtasks
            
        Example:
            >>> parser = HierarchicalJsonParser()
            >>> subtasks = [
            ...     {"start_date": "2024-01-01", "end_date": "2024-01-10"},
            ...     {"start_date": "2024-01-05", "end_date": "2024-01-15"}
            ... ]
            >>> start, end = parser.calculate_parent_dates(subtasks)
            >>> print(start, end)  # 2024-01-01 2024-01-15
        """
        if not subtasks_data:
            raise ValueError("Cannot calculate parent dates from empty subtasks list")
        
        start_dates = []
        end_dates = []
        
        for subtask in subtasks_data:
            try:
                if 'start_date' in subtask:
                    if isinstance(subtask['start_date'], str):
                        start_date = date.fromisoformat(subtask['start_date'])
                    else:
                        start_date = subtask['start_date']
                    start_dates.append(start_date)
                
                if 'end_date' in subtask:
                    if isinstance(subtask['end_date'], str):
                        end_date = date.fromisoformat(subtask['end_date'])
                    else:
                        end_date = subtask['end_date']
                    end_dates.append(end_date)
                    
            except (ValueError, TypeError) as e:
                logger.warning(f"Invalid date in subtask {subtask.get('id', 'unknown')}: {e}")
                continue
        
        if not start_dates or not end_dates:
            raise ValueError("No valid dates found in subtasks")
        
        earliest_start = min(start_dates)
        latest_end = max(end_dates)
        
        logger.debug(f"Calculated parent dates: {earliest_start} to {latest_end}")
        return earliest_start, latest_end
    
    def validate_format(self, file_path: Path) -> bool:
        """
        Check if a file extension is supported by this parser.
        
        Args:
            file_path: Path to the file to validate
            
        Returns:
            True if the file format is supported, False otherwise
        """
        return file_path.suffix.lower() in self.SUPPORTED_EXTENSIONS
    
    def get_supported_extensions(self) -> list[str]:
        """
        Get the list of file extensions supported by this parser.
        
        Returns:
            List of supported file extensions
        """
        return self.SUPPORTED_EXTENSIONS.copy()
    
    def _validate_basic_structure(self, raw_data: Any) -> None:
        """
        Perform basic structure validation before Pydantic processing.
        
        Args:
            raw_data: Raw parsed JSON data
            
        Raises:
            ParseError: If basic structure is invalid
        """
        if not isinstance(raw_data, dict):
            raise ParseError("Root element must be a JSON object")
        
        required_keys = ['metadata', 'tasks']
        for key in required_keys:
            if key not in raw_data:
                raise ParseError(f"Missing required field: '{key}'")
        
        # Validate metadata structure
        metadata = raw_data.get('metadata')
        if not isinstance(metadata, dict):
            raise ParseError("'metadata' must be an object")
    
    def get_flattened_tasks(self) -> list[HierarchicalTask]:
        """
        Get a flattened list of all tasks including subtasks.
        
        Returns:
            Flat list of all hierarchical tasks
            
        Raises:
            ValueError: If no data has been parsed yet
        """
        if not self._gantt_data:
            raise ValueError("No data has been parsed yet. Call parse_file() or parse_string() first.")
        
        return flatten_hierarchical_tasks(self._gantt_data.tasks)
    
    def get_flat_task_objects(self) -> list[Task]:
        """
        Get a flattened list of all tasks converted to basic Task objects.
        
        Returns:
            Flat list of standard Task objects
            
        Raises:
            ValueError: If no data has been parsed yet
        """
        if not self._gantt_data:
            raise ValueError("No data has been parsed yet. Call parse_file() or parse_string() first.")
            
        return convert_hierarchical_to_flat_tasks(self._gantt_data.tasks)
        
        metadata_required = ['name', 'start_date']
        for key in metadata_required:
            if key not in metadata:
                raise ParseError(f"Missing required metadata field: '{key}'")
        
        # Validate tasks structure
        tasks = raw_data.get('tasks')
        if not isinstance(tasks, list):
            raise ParseError("'tasks' must be an array")
        
        if not tasks:
            raise ParseError("At least one task must be defined")
    
    def _handle_validation_error(self, validation_error: ValidationError) -> None:
        """
        Convert Pydantic validation error to ParseError with clear messages.
        
        Args:
            validation_error: Pydantic ValidationError to convert
            
        Raises:
            ParseError: With detailed validation error information
        """
        error_details = []
        
        for error in validation_error.errors():
            location = " -> ".join(str(loc) for loc in error['loc'])
            message = error['msg']
            error_details.append(f"Field '{location}': {message}")
        
        full_message = "Data validation failed:\\n" + "\\n".join(error_details)
        
        logger.error(f"Validation errors: {error_details}")
        raise ParseError(full_message)


# Export the hierarchical parser implementation
__all__ = [
    "HierarchicalJsonParser",
]

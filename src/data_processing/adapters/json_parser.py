"""
JSON parser adapter for .gantt files.

This module provides concrete implementation of the DataParserPort
for parsing JSON-formatted .gantt files with comprehensive error handling.
"""

import json
from pathlib import Path
from typing import Any

from loguru import logger
from pydantic import ValidationError

from ...contracts import GanttData
from ..ports.data_parser import DataParserPort, ParseError


class JsonGanttParser(DataParserPort):
    """
    Concrete adapter for parsing JSON-formatted .gantt files.
    
    Implements the DataParserPort interface to provide JSON parsing
    capabilities with detailed error reporting and validation.
    """
    
    SUPPORTED_EXTENSIONS = ['.json', '.gantt']
    
    def parse_file(self, file_path: Path) -> GanttData:
        """
        Parse a JSON file and return validated Gantt data.
        
        Args:
            file_path: Path to the JSON file to parse
            
        Returns:
            Validated GanttData object
            
        Raises:
            FileNotFoundError: If the file doesn't exist
            ValueError: If the file contains invalid data
            ParseError: If JSON parsing fails
        """
        logger.info(f"Parsing Gantt file: {file_path}")
        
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
        Parse a JSON string and return validated Gantt data.
        
        Args:
            data_string: String containing JSON data to parse
            
        Returns:
            Validated GanttData object
            
        Raises:
            ValueError: If the string contains invalid data
            ParseError: If JSON parsing fails
        """
        logger.debug("Parsing JSON string data")
        
        if not data_string.strip():
            raise ParseError("Input data string is empty")
        
        try:
            # Parse JSON
            raw_data = json.loads(data_string)
            
            # Validate structure
            self._validate_basic_structure(raw_data)
            
            # Create and validate Pydantic model
            gantt_data = GanttData(**raw_data)
            
            logger.info(
                f"Successfully parsed Gantt data: "
                f"{len(gantt_data.tasks)} tasks, {len(gantt_data.resources)} resources"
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
        
        # Validate each task has required fields
        for i, task in enumerate(tasks):
            if not isinstance(task, dict):
                raise ParseError(f"Task at index {i} must be an object")
            
            task_required = ['id', 'name', 'start_date', 'end_date']
            for key in task_required:
                if key not in task:
                    raise ParseError(f"Task at index {i} missing required field: '{key}'")
    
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
        
        full_message = "Data validation failed:\n" + "\n".join(error_details)
        
        logger.error(f"Validation errors: {error_details}")
        raise ParseError(full_message)


class GanttFileValidator:
    """
    Utility class for validating .gantt file contents without full parsing.
    
    Provides lightweight validation to check file structure and completeness
    before attempting full parsing and processing.
    """
    
    def __init__(self, parser: JsonGanttParser | None = None):
        """
        Initialize validator with optional parser.
        
        Args:
            parser: Optional parser instance (creates new one if None)
        """
        self.parser = parser or JsonGanttParser()
    
    def is_valid_gantt_file(self, file_path: Path) -> tuple[bool, list[str]]:
        """
        Check if a file is a valid .gantt file.
        
        Args:
            file_path: Path to the file to validate
            
        Returns:
            Tuple of (is_valid, list_of_error_messages)
        """
        errors = []
        
        try:
            # Check file exists and format
            if not file_path.exists():
                errors.append(f"File not found: {file_path}")
                return False, errors
            
            if not self.parser.validate_format(file_path):
                errors.append(
                    f"Unsupported file extension: {file_path.suffix}. "
                    f"Expected: {', '.join(self.parser.get_supported_extensions())}"
                )
                return False, errors
            
            # Attempt to parse
            self.parser.parse_file(file_path)
            return True, []
            
        except ParseError as e:
            errors.append(str(e))
            return False, errors
        except Exception as e:
            errors.append(f"Unexpected validation error: {e}")
            return False, errors
    
    def get_file_summary(self, file_path: Path) -> dict[str, Any] | None:
        """
        Get a summary of file contents without full validation.
        
        Args:
            file_path: Path to the file to summarize
            
        Returns:
            Dictionary with file summary or None if parsing fails
        """
        try:
            gantt_data = self.parser.parse_file(file_path)
            
            return {
                'project_name': gantt_data.metadata.name,
                'project_start': gantt_data.metadata.start_date.isoformat(),
                'project_end': gantt_data.metadata.end_date.isoformat() if gantt_data.metadata.end_date else None,
                'task_count': len(gantt_data.tasks),
                'resource_count': len(gantt_data.resources),
                'has_dependencies': any(task.dependencies for task in gantt_data.tasks),
            }
            
        except Exception as e:
            logger.warning(f"Failed to generate file summary: {e}")
            return None


# Export the concrete implementations
__all__ = [
    "JsonGanttParser",
    "GanttFileValidator",
]

"""
Port definitions for data parsing operations.

This module defines the abstract interfaces for data parsing within
the DataProcessing bounded context, following hexagonal architecture.
"""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

from ...contracts import GanttData


class DataParserPort(ABC):
    """
    Abstract port for parsing external data sources.
    
    This interface defines the contract that concrete parser
    adapters must implement to integrate with the domain layer.
    """
    
    @abstractmethod
    def parse_file(self, file_path: Path) -> GanttData:
        """
        Parse a file and return validated Gantt data.
        
        Args:
            file_path: Path to the file to parse
            
        Returns:
            Validated GanttData object
            
        Raises:
            FileNotFoundError: If the file doesn't exist
            ValueError: If the file contains invalid data
            ParseError: If parsing fails due to format issues
        """
        pass
    
    @abstractmethod
    def parse_string(self, data_string: str) -> GanttData:
        """
        Parse a string and return validated Gantt data.
        
        Args:
            data_string: String containing the data to parse
            
        Returns:
            Validated GanttData object
            
        Raises:
            ValueError: If the string contains invalid data
            ParseError: If parsing fails due to format issues
        """
        pass
    
    @abstractmethod 
    def validate_format(self, file_path: Path) -> bool:
        """
        Check if a file can be parsed by this parser.
        
        Args:
            file_path: Path to the file to validate
            
        Returns:
            True if the file format is supported, False otherwise
        """
        pass
    
    @abstractmethod
    def get_supported_extensions(self) -> list[str]:
        """
        Get the list of file extensions supported by this parser.
        
        Returns:
            List of supported file extensions (e.g., ['.json', '.gantt'])
        """
        pass


class ParseError(Exception):
    """
    Custom exception for data parsing errors.
    
    Raised when parsing fails due to format issues or invalid structure.
    """
    
    def __init__(self, message: str, line_number: int | None = None, column: int | None = None):
        """
        Initialize parse error with location information.
        
        Args:
            message: Error message describing the issue
            line_number: Optional line number where error occurred
            column: Optional column number where error occurred
        """
        super().__init__(message)
        self.line_number = line_number
        self.column = column
    
    def __str__(self) -> str:
        """Return formatted error message with location if available."""
        base_msg = super().__str__()
        
        if self.line_number is not None:
            if self.column is not None:
                return f"{base_msg} (line {self.line_number}, column {self.column})"
            else:
                return f"{base_msg} (line {self.line_number})"
        
        return base_msg


# Export the port interface and exception
__all__ = [
    "DataParserPort",
    "ParseError",
]

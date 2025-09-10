"""
DataProcessing bounded context.

This context handles JSON parsing, validation, and data transformation
for Gantt chart data following hexagonal architecture principles.
"""

from .domain.entities import ProcessedTask, ProcessedResource, Timeline
from .domain.services import GanttDataProcessor, TaskDependencyResolver, ResourceAllocationService
from .ports.data_parser import DataParserPort, ParseError
from .adapters.json_parser import JsonGanttParser, GanttFileValidator

__all__ = [
    # Domain entities
    "ProcessedTask",
    "ProcessedResource", 
    "Timeline",
    
    # Domain services
    "GanttDataProcessor",
    "TaskDependencyResolver",
    "ResourceAllocationService",
    
    # Ports
    "DataParserPort",
    "ParseError",
    
    # Adapters
    "JsonGanttParser",
    "GanttFileValidator",
]

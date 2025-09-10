"""
DataProcessing bounded context.

This context handles JSON parsing, validation, and data transformation
for Gantt chart data following hexagonal architecture principles.
"""

from .adapters.json_parser import GanttFileValidator, JsonGanttParser
from .domain.entities import ProcessedResource, ProcessedTask, Timeline
from .domain.services import (
    GanttDataProcessor,
    ResourceAllocationService,
    TaskDependencyResolver,
)
from .ports.data_parser import DataParserPort, ParseError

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

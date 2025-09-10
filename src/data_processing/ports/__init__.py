"""
Ports for DataProcessing context.

Defines abstract interfaces for external integrations.
"""

from .data_parser import DataParserPort, ParseError

__all__ = [
    "DataParserPort",
    "ParseError",
]

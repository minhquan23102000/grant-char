# Task Specification 001: Implement Gantt Chart CLI Tool

## Goal
Build a CLI Python tool that generates Excel-formatted Gantt charts from JSON data following the specified .gantt schema format.

## Affected Contexts
- **CLI**: Command-line interface implementation
- **DataProcessing**: JSON parsing and validation
- **ChartGeneration**: Visual chart creation logic
- **FileExport**: Excel file generation

## Linked ADR
This work implements the decision recorded in `../adr/001-initial-architecture-gantt-chart-cli.md`

## Implementation Plan

### Phase 1: Project Foundation and Data Processing Context

#### New Files to Create:
1. **src/contracts/gantt_schema.py**
   - Pydantic models for .gantt JSON schema validation
   - Task, Resource, and GanttData models with complete type annotations
   
2. **src/data_processing/domain/entities.py**
   - Core domain entities (Task, Resource, Timeline)
   - Business rules for task dependencies and scheduling
   
3. **src/data_processing/domain/services.py**
   - GanttDataProcessor service for transforming raw data
   - Task dependency resolution logic
   
4. **src/data_processing/ports/data_parser.py**
   - Abstract base class for data parsing operations
   
5. **src/data_processing/adapters/json_parser.py**
   - Concrete implementation for JSON file parsing
   - Error handling and validation logic
   
6. **tests/data_processing/test_entities.py**
   - Unit tests for domain entities
   - Edge cases for task dependencies and date validation
   
7. **tests/data_processing/test_services.py**
   - Unit tests for data processing services
   - Integration tests for end-to-end data transformation

#### Existing Files to Modify:
- **pyproject.toml**: Add dependencies (pydantic, click, openpyxl, loguru, pytest)

### Phase 2: Chart Generation Context

#### New Files to Create:
8. **src/chart_generation/domain/chart_layout.py**
   - Chart layout calculation and positioning logic
   - Timeline rendering and task bar positioning
   
9. **src/chart_generation/domain/visual_elements.py**
   - Visual chart element definitions (bars, labels, grid lines)
   - Color scheme management
   
10. **src/chart_generation/ports/chart_renderer.py**
    - Abstract interface for chart rendering operations
    
11. **src/chart_generation/adapters/excel_renderer.py**
    - Excel-specific chart rendering implementation
    - Cell formatting and styling logic
    
12. **tests/chart_generation/test_chart_layout.py**
    - Unit tests for layout calculations
    - Visual positioning edge cases
    
13. **tests/chart_generation/test_visual_elements.py**
    - Unit tests for chart element generation

### Phase 3: File Export Context

#### New Files to Create:
14. **src/file_export/domain/export_formats.py**
    - Export format specifications and templates
    - Excel workbook structure definitions
    
15. **src/file_export/ports/file_writer.py**
    - Abstract interface for file writing operations
    
16. **src/file_export/adapters/excel_writer.py**
    - Excel file creation and writing implementation
    - Workbook formatting and chart embedding
    
17. **tests/file_export/test_excel_writer.py**
    - Unit tests for Excel file generation
    - Output validation tests

### Phase 4: CLI Context

#### New Files to Create:
18. **src/cli/domain/command_handlers.py**
    - Business logic for CLI command processing
    - Input validation and error handling
    
19. **src/cli/ports/user_interface.py**
    - Abstract interface for user interaction
    
20. **src/cli/adapters/click_interface.py**
    - Click-based CLI implementation
    - Command definition and argument parsing
    
21. **tests/cli/test_command_handlers.py**
    - Unit tests for command processing logic
    
22. **tests/cli/test_cli_integration.py**
    - End-to-end CLI testing with sample data files

#### Existing Files to Modify:
- **main.py**: Update to use new CLI interface

### Phase 5: Integration and Documentation

#### New Files to Create:
23. **src/contracts/__init__.py**: Contract definitions and exports
24. **tests/integration/test_full_workflow.py**: Complete workflow integration tests
25. **tests/fixtures/sample_gantt_data.json**: Test data files
26. **docs/user_guide.md**: User documentation and examples

## Testing Strategy

### Unit Tests
- All domain entities and services must have comprehensive unit tests
- Mock external dependencies (file I/O, CLI libraries)
- Test edge cases: invalid dates, circular dependencies, empty data sets
- Achieve >90% code coverage for domain logic

### Integration Tests
- Test contract boundaries between contexts
- Validate data flow from JSON input to Excel output
- Test CLI argument parsing and error handling
- Verify Excel file format correctness

### End-to-End Tests
- Complete workflow tests using sample .gantt files
- CLI execution tests with various input scenarios
- Output validation against expected Excel format

## Rule Compliance Check

✅ **Hexagonal Architecture**: Each context implements domain/ports/adapters pattern
✅ **Data Validation**: All external data validated through Pydantic models  
✅ **Type Annotations**: All functions have complete type hints
✅ **Structured Logging**: Loguru integration for observability
✅ **Test Coverage**: Comprehensive testing strategy defined
✅ **Clear Contracts**: Inter-context communication through defined interfaces
✅ **Modern Python**: Python 3.11+ features and syntax

## Success Criteria
1. CLI tool successfully parses valid .gantt JSON files
2. Generated Excel files contain properly formatted Gantt charts
3. All tests pass with >90% coverage
4. Tool handles error cases gracefully with clear user feedback
5. Documentation provides clear usage examples and troubleshooting guide

## Estimated Implementation Time
- Phase 1 (Data Processing): 2-3 days
- Phase 2 (Chart Generation): 3-4 days  
- Phase 3 (File Export): 2-3 days
- Phase 4 (CLI): 1-2 days
- Phase 5 (Integration): 1-2 days
- **Total**: 9-14 days

# Task Specification: Implement Hierarchical Gantt Chart Support

## Goal
Implement hierarchical Gantt chart support with project grouping, resource assignment visibility, dependency relationships, and half-sprint timeline grouping to create cleaner, more understandable project visualizations.

## Affected Contexts
- **DataProcessing** (`src/data_processing`) - Hierarchical data parsing and half-sprint calculations
- **ChartGeneration** (`src/chart_generation`) - New layout algorithms for hierarchy and dependencies  
- **FileExport** (`src/file_export`) - Excel grouping, indentation, and advanced formatting

## Linked ADR
This work implements the decision recorded in `../adr/002-hierarchical-gantt-chart-support.md`

## Implementation Plan

### Phase 1: DataProcessing Context Enhancements

#### 1.1 Enhanced Schema Support (`src/contracts/gantt_schema.py`)
```python
class HierarchicalTask(BaseModel):
    id: str
    name: str
    description: str | None = None
    type: TaskType  # program, project, task
    start_date: date
    end_date: date
    status: TaskStatus = TaskStatus.NOT_STARTED
    priority: Priority = Priority.MEDIUM
    progress_percent: int = Field(ge=0, le=100, default=0)
    assigned_resources: list[str] = []
    dependencies: list[str] = []
    subtasks: list['HierarchicalTask'] = []  # Recursive structure
    parent_id: str | None = None  # For reference tracking
    level: int = 0  # Hierarchy depth (0=program, 1=project, 2=task)
    color: str | None = None

class TimelineConfig(BaseModel):
    unit: TimeUnit = TimeUnit.HALF_SPRINT  # New enum value
    sprint_length_weeks: int = 2
    start_date: date
    end_date: date
    
class GanttData(BaseModel):
    metadata: ProjectMetadata
    resources: list[Resource]
    tasks: list[HierarchicalTask]  # Changed from flat list
    timeline_config: TimelineConfig | None = None
```

#### 1.2 New Parser (`src/data_processing/adapters/hierarchical_json_parser.py`)
```python
class HierarchicalJsonParser(DataParser):
    """Parser for hierarchical JSON data structures."""
    
    def parse_hierarchical_data(self, data: dict) -> GanttData:
        """Parse hierarchical JSON maintaining parent-child relationships."""
        
    def flatten_with_hierarchy(self, tasks: list[dict], parent_id: str = None, level: int = 0) -> list[HierarchicalTask]:
        """Recursively process hierarchical tasks while maintaining structure."""
        
    def calculate_parent_dates(self, task: HierarchicalTask) -> tuple[date, date]:
        """Calculate parent task dates from child task ranges."""
```

#### 1.3 Half-Sprint Calculator (`src/data_processing/domain/timeline_calculator.py`)
```python
class TimelineCalculator:
    """Calculate half-sprint based timeline groupings."""
    
    def __init__(self, sprint_length_weeks: int = 2):
        self.sprint_length_weeks = sprint_length_weeks
        self.half_sprint_days = sprint_length_weeks * 7 // 2
        
    def date_to_half_sprint(self, date: date, project_start: date) -> tuple[int, str]:
        """Convert date to half-sprint number and label."""
        
    def generate_timeline_headers(self, start_date: date, end_date: date) -> list[TimelineHeader]:
        """Generate half-sprint timeline headers."""
        
    def calculate_task_position(self, task_start: date, task_end: date, timeline_start: date) -> tuple[int, int]:
        """Calculate task bar position in half-sprint units."""
```

#### 1.4 Enhanced Services (`src/data_processing/domain/services.py`)
```python
class HierarchicalGanttProcessor:
    """Process hierarchical Gantt data with dependency resolution."""
    
    def process_hierarchical_gantt_data(self, data: GanttData) -> ProcessedGanttData:
        """Process hierarchical tasks maintaining structure."""
        
    def resolve_hierarchical_dependencies(self, tasks: list[HierarchicalTask]) -> None:
        """Resolve dependencies within hierarchical structure."""
        
    def calculate_progress_rollup(self, task: HierarchicalTask) -> int:
        """Calculate parent progress from child tasks."""
        
    def validate_hierarchy_integrity(self, tasks: list[HierarchicalTask]) -> None:
        """Validate hierarchy structure and references."""
```

### Phase 2: ChartGeneration Context Enhancements

#### 2.1 Hierarchical Layout Engine (`src/chart_generation/domain/hierarchical_layout.py`)
```python
class HierarchicalLayout:
    """Layout calculator for hierarchical Gantt charts."""
    
    def calculate_hierarchical_layout(self, tasks: list[ProcessedHierarchicalTask], 
                                    timeline: TimelineCalculator) -> HierarchicalChartLayout:
        """Calculate layout positions for hierarchical tasks."""
        
    def calculate_group_positions(self, tasks: list[ProcessedHierarchicalTask]) -> dict[str, GroupLayout]:
        """Calculate grouping and indentation for task hierarchy."""
        
    def calculate_dependency_lines(self, tasks: list[ProcessedHierarchicalTask]) -> list[DependencyLine]:
        """Calculate dependency arrow positions."""
```

#### 2.2 Enhanced Visual Elements (`src/chart_generation/domain/visual_elements.py`)
```python
class HierarchicalVisualElements:
    """Visual elements for hierarchical charts."""
    
    @dataclass
    class GroupLayout:
        group_id: str
        level: int
        start_row: int
        end_row: int
        is_collapsible: bool
        indent_pixels: int
        
    @dataclass  
    class DependencyLine:
        from_task_id: str
        to_task_id: str
        start_point: Point
        end_point: Point
        line_style: LineStyle
        
    @dataclass
    class TaskBarWithHierarchy(TaskBar):
        level: int
        has_children: bool
        parent_id: str | None
        indent_level: int
```

### Phase 3: FileExport Context Enhancements

#### 3.1 Hierarchical Excel Writer (`src/file_export/hierarchical_excel_writer.py`)
```python
class HierarchicalExcelGanttWriter:
    """Excel writer with hierarchical grouping support."""
    
    def write_hierarchical_gantt_chart(self, 
                                     hierarchical_data: ProcessedGanttData,
                                     output_path: Path,
                                     project_name: str) -> None:
        """Write hierarchical Gantt chart to Excel."""
        
    def create_grouped_task_rows(self, worksheet, tasks: list[ProcessedHierarchicalTask]) -> None:
        """Create Excel row groups with expand/collapse."""
        
    def write_half_sprint_timeline(self, worksheet, timeline: TimelineCalculator) -> None:
        """Write half-sprint based timeline headers."""
        
    def format_hierarchy_indentation(self, worksheet, tasks: list[ProcessedHierarchicalTask]) -> None:
        """Apply indentation formatting based on hierarchy level."""
        
    def add_resource_assignment_column(self, worksheet, tasks: list[ProcessedHierarchicalTask]) -> None:
        """Add dedicated resource assignment column."""
```

#### 3.2 Excel Formatting Enhancements (`src/file_export/excel_formatting.py`)
```python
class HierarchicalExcelFormatter:
    """Enhanced Excel formatting for hierarchical charts."""
    
    def apply_hierarchy_styling(self, worksheet, tasks: list[ProcessedHierarchicalTask]) -> None:
        """Apply visual hierarchy through fonts, colors, and indentation."""
        
    def create_collapsible_groups(self, worksheet, group_layouts: list[GroupLayout]) -> None:
        """Create Excel outline groups for collapsible sections."""
        
    def format_half_sprint_headers(self, worksheet, timeline_headers: list[TimelineHeader]) -> None:
        """Format half-sprint timeline headers."""
```

### Phase 4: CLI Integration

#### 4.1 Enhanced CLI Options (`src/cli/gantt_cli.py`)
```python
@click.option(
    '--hierarchy/--no-hierarchy',
    default=True,
    help='Enable hierarchical grouping (default: enabled)'
)
@click.option(
    '--timeline-unit',
    type=click.Choice(['day', 'week', 'half-sprint']),
    default='half-sprint',
    help='Timeline unit for chart display'
)
@click.option(
    '--sprint-length',
    type=int,
    default=2,
    help='Sprint length in weeks (default: 2)'
)
```

## Testing Strategy

### 4.1 Unit Tests
- `test_hierarchical_json_parser.py` - Test hierarchical parsing logic
- `test_timeline_calculator.py` - Test half-sprint calculations
- `test_hierarchical_layout.py` - Test layout algorithms
- `test_hierarchical_excel_writer.py` - Test Excel grouping features

### 4.2 Integration Tests  
- `test_hierarchical_end_to_end.py` - Full pipeline test with sample hierarchical data
- `test_backward_compatibility.py` - Ensure flat data still works
- `test_mixed_hierarchy.py` - Test partial hierarchy (some tasks with subtasks)

### 4.3 Test Data
- `hierarchical_sample.gantt` - Complex 3-level hierarchy
- `mixed_hierarchy.gantt` - Mix of flat and hierarchical tasks
- `large_hierarchy.gantt` - Performance test with 100+ tasks

## Rule Compliance Check

✅ **Hexagonal Architecture**: New parsers are adapters, timeline calculator is domain logic
✅ **No Direct Dependencies**: Adapters communicate through domain ports  
✅ **Pydantic Validation**: All new data structures use Pydantic models
✅ **Inter-Context Contracts**: Changes made to contracts schema
✅ **Type Annotations**: All functions have complete type hints
✅ **Python 3.11+ Features**: Using modern union syntax (`str | None`)
✅ **Comprehensive Tests**: Unit and integration tests planned
✅ **Structured Logging**: All new components use Loguru
✅ **Clear Docstrings**: All public interfaces documented

## Migration Strategy

### Backward Compatibility
- Existing flat `.gantt` files continue to work unchanged
- Default behavior treats flat tasks as single project hierarchy
- CLI flag `--no-hierarchy` provides fallback to current behavior

### Schema Evolution
```python
# Automatic detection and conversion
def detect_schema_type(data: dict) -> str:
    """Detect if data is hierarchical or flat structure."""
    
def convert_flat_to_hierarchical(flat_tasks: list[dict]) -> list[dict]:
    """Convert flat task list to single-project hierarchy."""
```

## Acceptance Criteria

1. ✅ **Hierarchical Display**: Tasks grouped by program/project/phase with proper indentation
2. ✅ **Collapsible Groups**: Excel groups allow expanding/collapsing project sections  
3. ✅ **Half-Sprint Timeline**: Timeline shows weeks instead of individual days
4. ✅ **Resource Visibility**: Dedicated column clearly shows resource assignments
5. ✅ **Progress Roll-up**: Parent tasks show calculated progress from children
6. ✅ **Dependency Visual**: Dependencies clearly indicated (arrows or lines)
7. ✅ **Backward Compatible**: Existing flat data files work without modification
8. ✅ **Performance**: Hierarchical processing completes within 2x flat processing time
9. ✅ **Professional Output**: Excel file maintains professional formatting standards

## Estimated Effort
- **Phase 1 (DataProcessing)**: 3-4 days
- **Phase 2 (ChartGeneration)**: 2-3 days  
- **Phase 3 (FileExport)**: 4-5 days
- **Phase 4 (CLI Integration)**: 1 day
- **Testing & Documentation**: 2-3 days
- **Total**: 12-16 days

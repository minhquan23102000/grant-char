# Task Specification 005: Fix Hierarchical Excel Writer Bugs - Comprehensive Resolution

## Goal
Fix critical bugs in the hierarchical Excel Gantt chart writer where Project and Phase columns (A & B) are blank, custom colors from grant data are not being applied, and implement auto-fit functionality for better presentation.

## Affected Contexts
- **FileExport** (`src/file_export/`): Primary context - hierarchical Excel writer implementation
- **ChartGeneration** (`src/chart_generation/`): Secondary context - color scheme and visual elements
- **DataProcessing** (`src/data_processing/`): Secondary context - task hierarchy and data structure

## Problem Analysis

### Current Issues Identified
1. **Blank Project/Phase Columns**: Columns A (Project) and B (Phase) contain `None` values instead of proper hierarchy labels
2. **Ignored Custom Colors**: All timeline bars use hardcoded color `#1C3A6E` instead of the custom colors specified in grant data (e.g., `#E74C3C` for Vector DB project, `#F39C12` for Matching project)
3. **No Auto-Fit**: Column widths are hardcoded and don't adjust to content length
4. **Incomplete Hierarchy Display**: Only leaf tasks are shown, missing visual representation of project and program structure

### Root Cause Analysis
1. **`_write_project_phase_labels()` method bug**: The method attempts to populate Project/Phase columns but the logic fails to properly map hierarchy ancestors
2. **Color override in `_write_timeline_bars()`**: Hardcoded color logic overrides the custom colors from task data
3. **Missing auto-fit implementation**: No column width calculation based on content
4. **Hierarchy flattening**: Only level 2+ tasks are rendered, losing project/program context

## Implementation Plan

### Phase 1: Fix Project/Phase Column Population (Priority: Critical)

#### 1.1 Fix Hierarchy Ancestor Mapping
**File**: `src/file_export/hierarchical_excel_writer.py`
**Method**: `_write_project_phase_labels()`

```python
def _write_project_phase_labels(
    self,
    worksheet: Worksheet,
    leaf_tasks: List[ProcessedTask],
    all_tasks: List[ProcessedTask],
    start_row: int,
) -> None:
    """Write Project (A) and Phase (B) labels on every leaf task row."""
    if not leaf_tasks:
        return

    # Create efficient lookup maps
    by_id: dict[str, ProcessedTask] = {t.id: t for t in all_tasks}
    
    def find_ancestor_by_level(task: ProcessedTask, target_level: int) -> Optional[ProcessedTask]:
        """Recursively find ancestor task at specific hierarchy level."""
        current = task
        while current is not None:
            current_level = getattr(current, "hierarchy_level", 0)
            if current_level == target_level:
                return current
            elif current_level < target_level:
                # Went too far up, no ancestor at target level
                return None
            
            # Move up the hierarchy
            parent_id = getattr(current, "parent_task_id", None)
            current = by_id.get(parent_id) if parent_id else None
            
        return None

    for i, leaf_task in enumerate(leaf_tasks):
        row = start_row + i
        
        # Find Program (level 0) and Project (level 1) ancestors
        program = find_ancestor_by_level(leaf_task, 0)  # Program
        project = find_ancestor_by_level(leaf_task, 1)  # Project
        
        # Populate columns A and B
        worksheet.cell(row=row, column=1, value=program.name if program else "")
        worksheet.cell(row=row, column=2, value=project.name if project else "")
        
        # Log for debugging
        logger.debug(f"Task '{leaf_task.name}' -> Program: '{program.name if program else 'None'}', Project: '{project.name if project else 'None'}'")
```

### Phase 2: Implement Custom Color Support (Priority: Critical)

#### 2.1 Extract and Use Task Colors
**File**: `src/file_export/hierarchical_excel_writer.py`
**Method**: `_write_timeline_bars()`

```python
def _write_timeline_bars(
    self,
    worksheet: Worksheet,
    tasks: List[ProcessedTask],
    project_timeline: Timeline,
) -> None:
    """Write timeline bars for tasks with custom colors from grant data."""
    start_row = 5
    start_col = self._timeline_start_column  # Column J

    for i, task in enumerate(tasks):
        row = start_row + i
        
        # Calculate task bar position and length
        start_day = (task.timeline.start_date - project_timeline.start_date).days
        duration = task.duration_days
        
        # Determine color priority: custom color > status color > hierarchy color
        fill_color = self._get_task_color(task)
        
        # Fill cells for task duration
        for day in range(duration):
            col_num = start_col + start_day + day
            if col_num <= worksheet.max_column + 100:  # Reasonable limit
                col_letter = get_column_letter(col_num)
                cell = worksheet[f"{col_letter}{row}"]
                
                cell.fill = PatternFill(
                    start_color=fill_color, 
                    end_color=fill_color, 
                    fill_type="solid"
                )
                
                # Add border for better visibility
                cell.border = Border(
                    left=Side(border_style="thin"),
                    right=Side(border_style="thin"),
                    top=Side(border_style="thin"),
                    bottom=Side(border_style="thin"),
                )

        # Add progress overlay if task has progress
        if task.progress_percent > 0:
            progress_days = int(duration * task.progress_percent / 100)
            progress_color = self._get_progress_color(fill_color)
            
            for day in range(progress_days):
                col_num = start_col + start_day + day
                if col_num <= worksheet.max_column + 100:
                    col_letter = get_column_letter(col_num)
                    cell = worksheet[f"{col_letter}{row}"]
                    cell.fill = PatternFill(
                        start_color=progress_color,
                        end_color=progress_color,
                        fill_type="solid"
                    )

def _get_task_color(self, task: ProcessedTask) -> str:
    """Get color for task with priority: custom > status > hierarchy."""
    # Priority 1: Custom color from grant data
    if hasattr(task, 'color') and task.color:
        return task.color.lstrip('#')
    
    # Priority 2: Status-based colors
    if hasattr(task, 'is_critical_path') and task.is_critical_path:
        return "E74C3C"  # Red for critical path
    elif hasattr(task, 'is_overdue') and task.is_overdue:
        return "F39C12"  # Orange for overdue
    elif hasattr(task, 'is_completed') and task.is_completed:
        return "27AE60"  # Green for completed
    elif task.status.lower() == 'completed':
        return "27AE60"  # Green for completed
    elif task.status.lower() == 'in_progress':
        return "3498DB"  # Blue for in progress
    elif task.status.lower() == 'not_started':
        return "95A5A6"  # Gray for not started
    
    # Priority 3: Hierarchy-based colors (fallback)
    hierarchy_level = getattr(task, 'hierarchy_level', 0)
    if hierarchy_level == 0:  # Program
        return "2E4F99"  # Dark blue
    elif hierarchy_level == 1:  # Project
        return "4A90E2"  # Medium blue
    else:  # Task (level 2+)
        return "87CEEB"  # Light blue

def _get_progress_color(self, base_color: str) -> str:
    """Get darker shade for progress indication."""
    # Convert hex to RGB and darken by 30%
    try:
        r = int(base_color[0:2], 16)
        g = int(base_color[2:4], 16)
        b = int(base_color[4:6], 16)
        
        # Darken by 30%
        r = int(r * 0.7)
        g = int(g * 0.7)
        b = int(b * 0.7)
        
        return f"{r:02X}{g:02X}{b:02X}"
    except (ValueError, IndexError):
        return "1C3A6E"  # Fallback dark blue
```

### Phase 3: Implement Auto-Fit Functionality (Priority: High)

#### 3.1 Add Auto-Fit Column Widths
**File**: `src/file_export/hierarchical_excel_writer.py`
**Method**: `_apply_hierarchical_formatting()`

```python
def _apply_auto_fit_column_widths(self, worksheet: Worksheet) -> None:
    """Apply auto-fit column widths based on content length."""
    
    # Define minimum and maximum column widths
    MIN_WIDTH = 8
    MAX_WIDTH = 50
    
    # Column-specific settings
    column_configs = {
        'A': {'min': 20, 'max': 40, 'name': 'Project'},      # Project names can be long
        'B': {'min': 15, 'max': 35, 'name': 'Phase'},        # Phase names
        'C': {'min': 25, 'max': 50, 'name': 'Task Name'},    # Task names (longest)
        'D': {'min': 12, 'max': 15, 'name': 'Start Date'},   # Date columns
        'E': {'min': 12, 'max': 15, 'name': 'End Date'},     # Date columns
        'F': {'min': 10, 'max': 15, 'name': 'Duration'},     # Duration
        'G': {'min': 10, 'max': 12, 'name': 'Progress'},     # Progress %
        'H': {'min': 12, 'max': 18, 'name': 'Status'},       # Status
        'I': {'min': 15, 'max': 30, 'name': 'Resources'},    # Resource names
    }
    
    for col_letter, config in column_configs.items():
        col_num = ord(col_letter) - ord('A') + 1
        max_length = 0
        
        # Check all rows for content length
        for row in range(1, worksheet.max_row + 1):
            cell_value = worksheet.cell(row=row, column=col_num).value
            if cell_value is not None:
                # Convert to string and measure length
                if isinstance(cell_value, datetime):
                    length = len(cell_value.strftime("%Y-%m-%d"))
                else:
                    length = len(str(cell_value))
                max_length = max(max_length, length)
        
        # Calculate optimal width (approximate character width in Excel)
        optimal_width = max_length * 1.2  # Excel character width factor
        
        # Apply min/max constraints
        final_width = max(config['min'], min(optimal_width, config['max']))
        
        worksheet.column_dimensions[col_letter].width = final_width
        
        logger.debug(f"Column {col_letter} ({config['name']}): max_content={max_length}, width={final_width}")

def _apply_hierarchical_formatting(
    self, worksheet: Worksheet, layout: HierarchicalLayout
) -> None:
    """Apply overall hierarchical formatting with auto-fit columns."""
    
    # Apply auto-fit column widths
    self._apply_auto_fit_column_widths(worksheet)
    
    # Set row heights for better readability
    start_row = 5
    for i, task_layout in enumerate(layout.task_layouts):
        row_num = start_row + i
        worksheet.row_dimensions[row_num].height = 25  # Slightly taller for better readability
    
    # Freeze panes to keep headers visible
    worksheet.freeze_panes = "A5"
    
    # Auto-fit timeline columns (J onwards) to be narrower for better overview
    timeline_col_width = 3.5  # Compact timeline cells
    for col_num in range(10, worksheet.max_column + 1):  # J onwards
        col_letter = get_column_letter(col_num)
        worksheet.column_dimensions[col_letter].width = timeline_col_width
    
    logger.info("Applied hierarchical formatting with auto-fit columns")
```

### Phase 4: Enhanced Data Processing (Priority: Medium)

#### 4.1 Ensure Color Data Preservation
**File**: `src/data_processing/domain/entities.py`

Verify that `ProcessedTask` preserves color information:

```python
@dataclass
class ProcessedTask:
    """Processed task with calculated timeline and hierarchy information."""
    
    id: str
    name: str
    timeline: Timeline
    duration_days: int
    status: str
    progress_percent: int
    assigned_resources: List[str]
    parent_task_id: Optional[str] = None
    dependencies: List[str] = field(default_factory=list)
    hierarchy_level: int = 0
    color: Optional[str] = None  # Ensure color is preserved
    priority: Optional[str] = None
    task_type: Optional[str] = None
    
    # Computed properties for enhanced functionality
    @property
    def is_completed(self) -> bool:
        return self.status.lower() in ['completed', 'done', 'finished']
    
    @property
    def is_in_progress(self) -> bool:
        return self.status.lower() in ['in_progress', 'active', 'started']
    
    @property
    def is_not_started(self) -> bool:
        return self.status.lower() in ['not_started', 'pending', 'planned']
```

### Phase 5: Testing Strategy

#### 5.1 Unit Tests
**File**: `tests/file_export/test_hierarchical_excel_writer_comprehensive.py`

```python
def test_project_phase_labels_population():
    """Test that Project and Phase columns are properly populated."""
    # Test with mock hierarchical data
    # Verify ancestor mapping works correctly
    # Check edge cases (orphaned tasks, missing parents)

def test_custom_color_application():
    """Test that custom colors from grant data are applied."""
    # Test with tasks having custom colors
    # Verify color priority logic (custom > status > hierarchy)
    # Check color format conversion (hex handling)

def test_auto_fit_functionality():
    """Test auto-fit column width calculation."""
    # Test with various content lengths
    # Verify min/max width constraints
    # Check timeline column sizing

def test_comprehensive_integration():
    """End-to-end test with example.gantt data."""
    # Use actual example.gantt file
    # Verify all fixes work together
    # Check output Excel structure
```

#### 5.2 Integration Test Enhancement
**File**: `tests/integration/test_hierarchical_gantt_comprehensive.py`

```python
def test_fix_project_phase_blank_columns():
    """Integration test to verify Project/Phase columns are populated."""
    
def test_fix_custom_colors_from_grant_data():
    """Integration test to verify custom colors are applied from grant data."""
    
def test_auto_fit_columns_integration():
    """Integration test to verify auto-fit functionality works end-to-end."""
```

## Expected Outcomes

### Before Fix
- Project column (A): All `None` values
- Phase column (B): All `None` values  
- Timeline colors: All hardcoded `#1C3A6E`
- Column widths: Hardcoded, not optimized for content

### After Fix
- Project column (A): Proper program names ("Match V4 Platform Enhancement", "AI-Driven Software Development Innovation")
- Phase column (B): Proper project names ("Project 1.1: Vector DB Migration", "Project 1.2: High-Throughput Matching", etc.)
- Timeline colors: Custom colors from grant data (`#E74C3C`, `#F39C12`, `#8E44AD`, etc.)
- Column widths: Auto-fitted to content with reasonable min/max bounds
- Enhanced visual hierarchy with proper color coding and spacing

## Rule Compliance Check

✅ **Hexagonal Architecture**: Changes maintain separation between domain logic and infrastructure adapters  
✅ **Type Annotations**: All new methods include complete type hints  
✅ **Structured Logging**: Enhanced logging for debugging hierarchy and color mapping  
✅ **Pydantic Validation**: Color format validation can be added to ensure data integrity  
✅ **Test Coverage**: Comprehensive unit and integration tests for all fixes  

## Success Criteria

1. **Project/Phase columns populated**: No more `None` values in columns A and B
2. **Custom colors applied**: Timeline bars use colors from grant data (`#E74C3C`, `#F39C12`, etc.)
3. **Auto-fit working**: Column widths automatically adjust to content with sensible bounds
4. **Visual hierarchy enhanced**: Clear distinction between programs, projects, and tasks
5. **Backward compatibility**: Existing functionality remains unchanged
6. **Performance maintained**: No significant impact on generation speed

## Implementation Priority

1. **Phase 1** (Critical): Fix Project/Phase column population
2. **Phase 2** (Critical): Implement custom color support  
3. **Phase 3** (High): Add auto-fit functionality
4. **Phase 4** (Medium): Enhance data processing
5. **Phase 5** (Medium): Comprehensive testing

This specification addresses all identified issues comprehensively while maintaining the existing architecture and adding valuable enhancements for better user experience.

# Task Specification: Fix HierarchicalExcelWriter Bugs

## Goal
Fix critical bugs in the HierarchicalExcelWriter that prevent proper hierarchical Gantt chart generation with timeline colors, data population, and proper grouping structure.

## Affected Contexts
- **FileExport** (`src/file_export`) - Primary context containing the buggy HierarchicalExcelWriter
- **ChartGeneration** (`src/chart_generation`) - Layout calculator needs hierarchy-aware sorting

## Root Cause Analysis

### Issue 1: Missing Timeline Colors and Gantt Bars
**Root Cause**: The `HierarchicalExcelGanttWriter._write_hierarchical_task_rows()` method only writes task names but doesn't call the parent class's timeline rendering logic.

**Evidence**: 
- Line 124-125 in `hierarchical_excel_writer.py` contains a comment "This is a simplified version - in full implementation would integrate with timeline bars"
- The method never calls `_write_timeline_header()` or timeline bar drawing logic
- No timeline scale calculation is performed

### Issue 2: Missing Assigned Resources Column
**Root Cause**: The header setup doesn't include the "Assigned Resources" column, and task data writing doesn't populate resource information.

**Evidence**:
- Headers only show columns A-F (Task Name, Start Date, End Date, Duration, Progress, Status)
- Column G for Assigned Resources is missing entirely
- Task writing logic doesn't extract or format `assigned_resources` from ProcessedTask objects

### Issue 3: Empty Data Columns (Start Date, End Date, etc.)
**Root Cause**: The `_write_hierarchical_task_rows()` method only writes the task name (column A) but doesn't populate other data columns.

**Evidence**:
- Lines 122 only writes `task_name` to column A
- No code exists to populate columns B-F with task data
- The parent class's `_write_task_rows()` method contains the data population logic but is never called

### Issue 4: Incorrect Task Sorting (Timeline-based instead of Hierarchical)
**Root Cause**: Tasks are processed in flattened order returned by the dependency resolver, which sorts by timeline dates rather than hierarchical structure.

**Evidence**:
- The `HierarchicalLayoutCalculator` receives tasks in timeline-sorted order from the dependency resolution process
- No hierarchy-aware sorting is performed before creating the layout
- The layout preserves the input order rather than reorganizing by Project > Phase > Task structure

### Issue 5: Missing Cell Merging for Project/Phase Grouping
**Root Cause**: No implementation exists to create merged cells for project and phase headers, and no proper column structure for hierarchical display.

**Evidence**:
- Current implementation creates a flat table structure
- No merged cells are created for project or phase groupings
- No logic exists to calculate span ranges for parent items

## Implementation Plan

### Step 1: Fix Column Structure and Headers
```python
# New header structure:
# Column A: Project (merged across project span)
# Column B: Phase (merged across phase span)  
# Column C: Task Name
# Column D: Start Date
# Column E: End Date
# Column F: Duration
# Column G: Progress
# Column H: Status
# Column I: Assigned Resources
# Column J+: Timeline starts here
```

### Step 2: Implement Hierarchy-Aware Task Sorting
Create new method `_sort_tasks_by_hierarchy()`:
- Group tasks by project (level 0)
- Within each project, group by phase (level 1)
- Within each phase, order tasks (level 2) by original sequence
- Maintain parent-child relationships

### Step 3: Implement Data Population
Override `_write_hierarchical_task_rows()` to:
- Write task data to all columns (C through I)
- Extract and format `assigned_resources` as comma-separated list
- Format dates, duration, progress, and status properly

### Step 4: Implement Timeline Rendering
- Call parent's `_write_timeline_header()` with correct column offset (J+)
- Implement timeline bar drawing in timeline columns
- Use hierarchical colors for different projects/phases
- Apply task-level colors within the hierarchy

### Step 5: Implement Cell Merging for Hierarchy
Create new method `_create_hierarchical_merged_cells()`:
- Calculate span ranges for each project and phase
- Create merged cells for Project column (A)
- Create merged cells for Phase column (B)
- Apply appropriate styling to merged cells

### Step 6: Fix Layout Calculator Integration
Update `HierarchicalLayoutCalculator` to:
- Accept pre-sorted hierarchical task list
- Preserve hierarchical order in layout
- Calculate proper grouping regions

## Detailed Changes Required

### File: `src/file_export/hierarchical_excel_writer.py`

#### Method: `_write_chart_headers()` - Override
```python
def _write_chart_headers(self, worksheet, project_name: str, timeline: Timeline) -> None:
    # ... existing title logic ...
    
    # New hierarchical column headers
    worksheet["A4"] = "Project"
    worksheet["B4"] = "Phase" 
    worksheet["C4"] = "Task Name"
    worksheet["D4"] = "Start Date"
    worksheet["E4"] = "End Date"
    worksheet["F4"] = "Duration"
    worksheet["G4"] = "Progress"
    worksheet["H4"] = "Status"
    worksheet["I4"] = "Assigned Resources"
    
    # Timeline headers start from column J
    self._timeline_start_column = 10
```

#### Method: `_write_hierarchical_task_rows()` - Complete Rewrite
```python
def _write_hierarchical_task_rows(self, worksheet, layout, project_timeline):
    # Sort tasks by hierarchy first
    sorted_tasks = self._sort_tasks_by_hierarchy(layout.tasks)
    
    # Write data for each task
    for i, task in enumerate(sorted_tasks):
        row = 5 + i
        
        # Task data columns C through I
        worksheet.cell(row=row, column=3, value=task.name)  # Task Name
        worksheet.cell(row=row, column=4, value=task.timeline.start_date)  # Start Date
        worksheet.cell(row=row, column=5, value=task.timeline.end_date)  # End Date
        worksheet.cell(row=row, column=6, value=f"{task.duration_days} days")  # Duration
        worksheet.cell(row=row, column=7, value=f"{task.progress_percent}%")  # Progress
        worksheet.cell(row=row, column=8, value=task.status.replace("_", " ").title())  # Status
        worksheet.cell(row=row, column=9, value=", ".join(task.assigned_resources))  # Resources
    
    # Draw timeline bars starting from column J
    self._write_timeline_bars(worksheet, sorted_tasks, project_timeline)
    
    # Create merged cells for Project and Phase columns
    self._create_hierarchical_merged_cells(worksheet, sorted_tasks)
```

#### New Method: `_sort_tasks_by_hierarchy()`
```python
def _sort_tasks_by_hierarchy(self, tasks: List[ProcessedTask]) -> List[ProcessedTask]:
    """Sort tasks by hierarchical structure: Project > Phase > Task"""
    # Group by hierarchy levels
    programs = [t for t in tasks if t.hierarchy_level == 0]  # Programs
    projects = [t for t in tasks if t.hierarchy_level == 1]  # Projects  
    phases = [t for t in tasks if t.hierarchy_level == 2]    # Tasks/Phases
    
    sorted_tasks = []
    
    for program in programs:
        sorted_tasks.append(program)
        
        # Find projects under this program
        program_projects = [p for p in projects if p.parent_task_id == program.id]
        
        for project in program_projects:
            sorted_tasks.append(project)
            
            # Find phases/tasks under this project
            project_phases = [ph for ph in phases if ph.parent_task_id == project.id]
            sorted_tasks.extend(project_phases)
    
    return sorted_tasks
```

#### New Method: `_create_hierarchical_merged_cells()`
```python
def _create_hierarchical_merged_cells(self, worksheet, sorted_tasks):
    """Create merged cells for Project and Phase columns"""
    current_row = 5
    
    for task in sorted_tasks:
        if task.hierarchy_level == 0:  # Program
            # Calculate program span
            program_span = self._calculate_hierarchy_span(task, sorted_tasks)
            if program_span > 1:
                worksheet.merge_cells(f'A{current_row}:A{current_row + program_span - 1}')
            worksheet.cell(row=current_row, column=1, value=task.name)
            
        elif task.hierarchy_level == 1:  # Project
            # Calculate project span  
            project_span = self._calculate_hierarchy_span(task, sorted_tasks)
            if project_span > 1:
                worksheet.merge_cells(f'B{current_row}:B{current_row + project_span - 1}')
            worksheet.cell(row=current_row, column=2, value=task.name)
            
        current_row += 1
```

### Step 7: Timeline Integration
- Modify timeline start column to J (column 10)
- Integrate with parent class timeline rendering
- Apply hierarchical colors to timeline bars

## Testing Strategy

### Unit Tests
1. Test `_sort_tasks_by_hierarchy()` with sample hierarchical data
2. Test merged cell calculation logic
3. Test data population for all columns
4. Test timeline color assignment

### Integration Tests  
1. Test complete hierarchical chart generation
2. Verify Excel file structure matches requirements
3. Test with various hierarchy depths
4. Verify timeline colors appear correctly

### Visual Verification
1. Generate test chart and verify:
   - Project/Phase columns are merged correctly
   - All data columns are populated
   - Timeline colors appear
   - Tasks are sorted by hierarchy, not timeline

## Rule Compliance Check
- ✅ **Hexagonal Architecture**: Changes are isolated to FileExport context
- ✅ **Type Annotations**: All new methods will have complete type hints
- ✅ **Error Handling**: Proper exception handling for Excel operations
- ✅ **Logging**: Structured logging for debugging hierarchy operations
- ✅ **Testing**: Comprehensive test coverage for new functionality

## Success Criteria
1. Hierarchical Gantt chart displays proper Project > Phase > Task structure
2. All data columns (Start Date, End Date, Duration, Progress, Status, Assigned Resources) are populated
3. Timeline area shows colored Gantt bars for each task
4. Tasks are sorted by hierarchical structure, not timeline dates
5. Project and Phase columns use merged cells for grouping
6. Excel outline groups work correctly for collapsible hierarchy

## Estimated Effort
- **Development**: 8-12 hours
- **Testing**: 4-6 hours  
- **Documentation**: 2-3 hours
- **Total**: 14-21 hours

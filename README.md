# Gantt Chart CLI Tool

A professional command-line tool that generates Excel Gantt charts from JSON project data with **hierarchical project structure support** and **half-sprint timeline grouping**.

# Demo
<img width="1697" height="594" alt="Image" src="https://github.com/user-attachments/assets/673182aa-5c58-4df9-94c9-006425270714" />

## 🚀 Quick Start

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd grant-chart-generation
   ```

2. **Install dependencies**
   ```bash
   uv sync
   ```

3. **Generate your first chart**
   ```bash
   uv run gantt-cli generate tests/fixtures/sample_project.gantt
   ```

## 📊 How to Generate Charts

### Generate Charts From Text

Please use the `EXAMPLE.SYSTEM_PROMPT.md`, for AI to generate gantt data, then save it into repo folder for generation.

### Basic Usage

```bash
# Generate chart with default settings
uv run gantt-cli generate your_project.gantt

# Custom output file and color scheme
uv run gantt-cli generate project.gantt -o my_chart.xlsx -s professional

# With verbose logging
uv run gantt-cli generate project.gantt -v
```

### Command Options

| Option | Description | Default |
|--------|-------------|----------|
| `-o, --output PATH` | Output Excel file path | `input_filename.xlsx` |
| `-s, --scheme SCHEME` | Color scheme | `default` |
| `--hierarchy/--no-hierarchy` | Enable hierarchical grouping | `True` |
| `--timeline-unit UNIT` | Timeline unit (day/week/half-sprint) | `half-sprint` |
| `--sprint-length WEEKS` | Sprint length in weeks | `2` |
| `-v, --verbose` | Enable detailed logging | `False` |
| `--help` | Show help message | - |

### Hierarchical Project Support 🏗️

**NEW!** Generate charts with hierarchical project structure:

```bash
# Enable hierarchical grouping (default: enabled)
uv run gantt-cli generate project.gantt --hierarchy

# Use half-sprint timeline for better readability
uv run gantt-cli generate project.gantt --timeline-unit half-sprint

# Custom sprint length (default: 2 weeks)
uv run gantt-cli generate project.gantt --sprint-length 3

# Disable hierarchy for flat view
uv run gantt-cli generate project.gantt --no-hierarchy
```

#### Hierarchical Features:
- **3-Level Structure**: Program → Project → Task hierarchy
- **Collapsible Groups**: Excel groups allow expanding/collapsing sections
- **Progress Roll-up**: Parent tasks show calculated progress from children  
- **Half-Sprint Timeline**: Timeline shows weeks instead of daily granularity
- **Resource Visibility**: Dedicated column clearly shows resource assignments
- **Dependency Visualization**: Clear indication of task dependencies
- **Backward Compatible**: Existing flat task lists still work perfectly

### Available Color Schemes

- **`default`** - Professional blue-based colors
- **`professional`** - Muted business-appropriate colors  
- **`high_contrast`** - High contrast for better visibility
- **`colorblind_friendly`** - Optimized for colorblind users
- **`dark_mode`** - Dark theme with bright accents

### Validation

Validate your project file before generating:

```bash
uv run gantt-cli validate your_project.gantt
```

## 📋 Schema Format

Create a JSON file with `.gantt` extension. Supports both **flat** and **hierarchical** project structures:

### 🆕 Hierarchical Structure (Recommended)

```json
{
  "metadata": {
    "name": "Match V4 Platform Enhancement",
    "description": "Major platform upgrade project",
    "start_date": "2024-01-01",
    "end_date": "2024-06-30"
  },
  "resources": [
    {"id": "pm_1", "name": "Project Manager", "role": "PM"},
    {"id": "dev_1", "name": "Senior Developer", "role": "Developer"}
  ],
  "tasks": [
    {
      "id": "program_1",
      "name": "Platform Enhancement Program",
      "type": "program",
      "start_date": "2024-01-01",
      "end_date": "2024-06-30",
      "level": 0,
      "assigned_resources": ["pm_1"],
      "subtasks": [
        {
          "id": "project_1_1",
          "name": "Project 1.1: Vector DB Migration",
          "type": "project",
          "start_date": "2024-01-01",
          "end_date": "2024-03-31",
          "parent_id": "program_1",
          "level": 1,
          "subtasks": [
            {
              "id": "phase_1_1_1",
              "name": "Phase 1: Research & Benchmarking",
              "type": "task",
              "start_date": "2024-01-01",
              "end_date": "2024-01-31",
              "parent_id": "project_1_1",
              "level": 2,
              "assigned_resources": ["dev_1"],
              "status": "in_progress",
              "progress_percent": 75
            }
          ]
        }
      ]
    }
  ],
  "timeline_config": {
    "unit": "half_sprint",
    "sprint_length_weeks": 2,
    "start_date": "2024-01-01",
    "end_date": "2024-06-30"
  }
}
```

### 🔄 Flat Structure (Backward Compatible)

```json
{
  "metadata": {
    "name": "Website Development Project",
    "description": "Complete website redesign and development",
    "start_date": "2024-01-01",
    "end_date": "2024-01-31",
    "created_by": "Project Manager",
    "created_at": "2024-01-01T09:00:00"
  },
  "resources": [
    {
      "id": "dev_1",
      "name": "Alice Developer",
      "role": "Senior Frontend Developer",
      "email": "alice@company.com"
    },
    {
      "id": "designer_1",
      "name": "Bob Designer",
      "role": "UI/UX Designer",
      "email": "bob@company.com"
    }
  ],
  "tasks": [
    {
      "id": "design_phase",
      "name": "UI/UX Design",
      "description": "Create wireframes and visual designs",
      "start_date": "2024-01-01",
      "end_date": "2024-01-07",
      "status": "completed",
      "priority": "high",
      "progress_percent": 100,
      "assigned_resources": ["designer_1"],
      "dependencies": []
    },
    {
      "id": "frontend_dev",
      "name": "Frontend Development",
      "description": "Implement user interface",
      "start_date": "2024-01-08",
      "end_date": "2024-01-20",
      "status": "in_progress",
      "priority": "high",
      "progress_percent": 60,
      "assigned_resources": ["dev_1"],
      "dependencies": ["design_phase"]
    }
  ]
}
```

### Schema Reference

#### 🏢 Metadata (Required)

| Field | Type | Required | Description | Example |
|-------|------|----------|-------------|----------|
| `name` | string | ✅ | Project name | `"Website Development"` |
| `description` | string | ❌ | Project description | `"Complete redesign project"` |
| `start_date` | date | ✅ | Project start date (YYYY-MM-DD) | `"2024-01-01"` |
| `end_date` | date | ❌ | Project end date (YYYY-MM-DD) | `"2024-01-31"` |
| `created_by` | string | ❌ | Creator name | `"John Manager"` |
| `created_at` | datetime | ❌ | Creation timestamp | `"2024-01-01T09:00:00"` |

#### 👥 Resources (Optional)

| Field | Type | Required | Description | Example |
|-------|------|----------|-------------|----------|
| `id` | string | ✅ | Unique identifier | `"dev_1"` |
| `name` | string | ✅ | Display name | `"Alice Smith"` |
| `role` | string | ❌ | Job title/role | `"Senior Developer"` |
| `email` | string | ❌ | Contact email | `"alice@company.com"` |

#### 📝 Tasks (Required)

| Field | Type | Required | Description | Example |
|-------|------|----------|-------------|----------|
| `id` | string | ✅ | Unique identifier | `"task_1"` |
| `name` | string | ✅ | Task name | `"Frontend Development"` |
| `type` | enum | ❌ | Task type (program/project/task) | `"task"` |
| `description` | string | ❌ | Detailed description | `"Build user interface"` |
| `start_date` | date | ✅ | Start date (YYYY-MM-DD) | `"2024-01-08"` |
| `end_date` | date | ✅ | End date (YYYY-MM-DD) | `"2024-01-15"` |
| `status` | enum | ❌ | Current status | `"in_progress"` |
| `priority` | enum | ❌ | Priority level | `"high"` |
| `progress_percent` | integer | ❌ | Completion % (0-100) | `75` |
| `assigned_resources` | array | ❌ | List of resource IDs | `["dev_1", "qa_1"]` |
| `dependencies` | array | ❌ | List of prerequisite task IDs | `["design_phase"]` |
| `subtasks` | array | ❌ | **[NEW]** List of child tasks | `[{...}]` |
| `parent_id` | string | ❌ | **[NEW]** Parent task ID | `"project_1"` |
| `level` | integer | ❌ | **[NEW]** Hierarchy depth (0=program) | `1` |
| `color` | string | ❌ | **[NEW]** Custom color code | `"#FF5733"` |

#### 📊 Status Values

- `"not_started"` - Task hasn't begun
- `"in_progress"` - Currently being worked on
- `"completed"` - Task is finished
- `"blocked"` - Task is blocked/on hold
- `"cancelled"` - Task was cancelled

#### 🎯 Priority Values

- `"low"` - Low priority (green)
- `"medium"` - Medium priority (blue)
- `"high"` - High priority (orange)
- `"critical"` - Critical priority (red)

#### 🏗️ Task Types (Hierarchical)

- `"program"` - Top-level program (level 0)
- `"project"` - Mid-level project (level 1)
- `"task"` - Individual task (level 2)

#### ⏰ Timeline Configuration (Optional)

| Field | Type | Required | Description | Example |
|-------|------|----------|-------------|----------|
| `unit` | enum | ❌ | Timeline unit | `"half_sprint"` |
| `sprint_length_weeks` | integer | ❌ | Sprint length in weeks | `2` |
| `start_date` | date | ✅ | Timeline start date | `"2024-01-01"` |
| `end_date` | date | ✅ | Timeline end date | `"2024-06-30"` |

**Timeline Units:**
- `"day"` - Daily granularity (default classic view)
- `"week"` - Weekly granularity
- `"half_sprint"` - Half-sprint units (recommended for agile)

## 📈 Output Features

The generated Excel file includes:

### 🎨 Visual Elements
- **Hierarchical task grouping** with collapsible Excel groups
- **Indented task names** showing hierarchy levels  
- **Half-sprint timeline headers** for compact, readable charts
- **Colored task bars** based on status and priority
- **Progress indicators** showing completion percentage
- **Dependency lines** connecting related tasks
- **Critical path highlighting** in red
- **Professional formatting** with proper fonts and spacing

### 📋 Data Tables
- **Hierarchical task structure** with program/project/task levels
- **Resource assignment column** showing dedicated resource information
- **Task information** (name, dates, duration, progress, status)
- **Progress roll-up** from child tasks to parents
- **Half-sprint timeline** overview with compact headers
- **Excel grouping** for expand/collapse functionality
- **Freeze panes** to keep headers visible while scrolling

### 🔍 Smart Features
- **Hierarchical dependency resolution** - supports dependencies across hierarchy levels
- **Automatic parent date calculation** - parent dates computed from child ranges
- **Progress roll-up calculation** - parent progress calculated from child tasks
- **Half-sprint timeline grouping** - converts daily timeline to weekly groupings
- **Critical path calculation** - identifies the longest path through the project
- **Resource utilization tracking** - shows resource workload percentages
- **Backward compatibility** - flat task structures work seamlessly
- **Overdue task detection** - highlights tasks past their end date

## 🛠️ Examples

### Minimal Project File

```json
{
  "metadata": {
    "name": "Simple Project",
    "start_date": "2024-01-01"
  },
  "tasks": [
    {
      "id": "task1",
      "name": "First Task",
      "start_date": "2024-01-01",
      "end_date": "2024-01-05"
    },
    {
      "id": "task2",
      "name": "Second Task",
      "start_date": "2024-01-06",
      "end_date": "2024-01-10",
      "dependencies": ["task1"]
    }
  ]
}
```

### Hierarchical Enterprise Project

```json
{
  "metadata": {
    "name": "Enterprise Platform Migration",
    "start_date": "2024-01-01",
    "end_date": "2024-12-31"
  },
  "resources": [
    {"id": "pm", "name": "Program Manager", "role": "PM"},
    {"id": "arch", "name": "Solution Architect", "role": "Architect"},
    {"id": "dev_lead", "name": "Development Lead", "role": "Lead"}
  ],
  "tasks": [
    {
      "id": "migration_program",
      "name": "Platform Migration Program",
      "type": "program",
      "start_date": "2024-01-01",
      "end_date": "2024-12-31",
      "level": 0,
      "assigned_resources": ["pm"],
      "subtasks": [
        {
          "id": "planning_project",
          "name": "Project 1: Migration Planning",
          "type": "project",
          "start_date": "2024-01-01",
          "end_date": "2024-03-31",
          "parent_id": "migration_program",
          "level": 1,
          "subtasks": [
            {
              "id": "architecture_design",
              "name": "Task 1.1: Architecture Design",
              "type": "task",
              "start_date": "2024-01-01",
              "end_date": "2024-02-15",
              "parent_id": "planning_project",
              "level": 2,
              "assigned_resources": ["arch"],
              "status": "completed",
              "progress_percent": 100
            },
            {
              "id": "team_setup",
              "name": "Task 1.2: Team Setup",
              "type": "task",
              "start_date": "2024-02-16",
              "end_date": "2024-03-31",
              "parent_id": "planning_project",
              "level": 2,
              "assigned_resources": ["dev_lead"],
              "dependencies": ["architecture_design"],
              "status": "in_progress",
              "progress_percent": 60
            }
          ]
        }
      ]
    }
  ],
  "timeline_config": {
    "unit": "half_sprint",
    "sprint_length_weeks": 2,
    "start_date": "2024-01-01",
    "end_date": "2024-12-31"
  }
}
```

### Complex Project with Dependencies

```json
{
  "metadata": {
    "name": "Software Development Project",
    "start_date": "2024-01-01",
    "end_date": "2024-03-31"
  },
  "resources": [
    {"id": "pm", "name": "Project Manager", "role": "PM"},
    {"id": "dev1", "name": "Senior Developer", "role": "Lead Dev"},
    {"id": "dev2", "name": "Junior Developer", "role": "Developer"},
    {"id": "qa", "name": "QA Engineer", "role": "Testing"}
  ],
  "tasks": [
    {
      "id": "planning",
      "name": "Project Planning",
      "start_date": "2024-01-01",
      "end_date": "2024-01-07",
      "status": "completed",
      "priority": "critical",
      "progress_percent": 100,
      "assigned_resources": ["pm"]
    },
    {
      "id": "backend",
      "name": "Backend Development",
      "start_date": "2024-01-08",
      "end_date": "2024-02-15",
      "status": "in_progress",
      "priority": "high",
      "progress_percent": 45,
      "assigned_resources": ["dev1", "dev2"],
      "dependencies": ["planning"]
    },
    {
      "id": "frontend",
      "name": "Frontend Development",
      "start_date": "2024-01-15",
      "end_date": "2024-02-28",
      "status": "not_started",
      "priority": "high",
      "assigned_resources": ["dev2"],
      "dependencies": ["planning"]
    },
    {
      "id": "testing",
      "name": "Quality Assurance",
      "start_date": "2024-03-01",
      "end_date": "2024-03-20",
      "status": "not_started",
      "priority": "medium",
      "assigned_resources": ["qa"],
      "dependencies": ["backend", "frontend"]
    },
    {
      "id": "deployment",
      "name": "Production Deployment",
      "start_date": "2024-03-25",
      "end_date": "2024-03-31",
      "status": "not_started",
      "priority": "critical",
      "assigned_resources": ["dev1", "pm"],
      "dependencies": ["testing"]
    }
  ]
}
```

## ❗ Common Issues & Solutions

### Validation Errors

**❌ "Data validation failed"**
- Check that all required fields are present
- Verify date format is YYYY-MM-DD
- Ensure task and resource IDs are unique
- Validate that `end_date` is after `start_date`

**❌ "Circular dependencies detected"**
- Review task dependencies for loops (Task A → Task B → Task A)
- Use the validate command to identify problematic dependencies

**❌ "Resource validation failed"**
- Ensure all `assigned_resources` reference valid resource IDs
- Check that resource IDs exist in the `resources` array

### File Issues

**❌ "File not found"**
- Check file path is correct
- Ensure file has `.gantt` or `.json` extension
- Verify file exists in the specified location

**❌ "Invalid JSON format"**
- Use a JSON validator to check syntax
- Look for missing commas, brackets, or quotes
- Ensure proper string escaping

## 🏗️ Architecture

Built with **Hexagonal Architecture** and **Domain-Driven Design**:

- **DataProcessing**: Hierarchical JSON parsing, timeline calculation, dependency resolution
- **ChartGeneration**: Hierarchical layout algorithms, dependency visualization, half-sprint grouping
- **FileExport**: Excel generation with collapsible groups, indentation, and professional formatting
- **CLI**: User-friendly command-line interface with hierarchical options

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

---

**Need help?** Run `uv run gantt-cli --help` for command details or check the [User Guide](docs/user_guide.md) for more examples.

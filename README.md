# Gantt Chart CLI Tool

A professional command-line tool that generates Excel Gantt charts from JSON project data.

## 🚀 Quick Start

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd grant-chart-generation
   ```

2. **Install dependencies**
   ```bash
   pip install click loguru pydantic openpyxl
   ```

3. **Generate your first chart**
   ```bash
   python main.py generate tests/fixtures/sample_project.gantt
   ```

## 📊 How to Generate Charts

### Basic Usage

```bash
# Generate chart with default settings
python main.py generate your_project.gantt

# Custom output file and color scheme
python main.py generate project.gantt -o my_chart.xlsx -s professional

# With verbose logging
python main.py generate project.gantt -v
```

### Command Options

| Option | Description | Default |
|--------|-------------|----------|
| `-o, --output PATH` | Output Excel file path | `input_filename.xlsx` |
| `-s, --scheme SCHEME` | Color scheme | `default` |
| `-v, --verbose` | Enable detailed logging | `False` |
| `--help` | Show help message | - |

### Available Color Schemes

- **`default`** - Professional blue-based colors
- **`professional`** - Muted business-appropriate colors  
- **`high_contrast`** - High contrast for better visibility
- **`colorblind_friendly`** - Optimized for colorblind users
- **`dark_mode`** - Dark theme with bright accents

### Validation

Validate your project file before generating:

```bash
python main.py validate your_project.gantt
```

## 📋 Required Schema Format

Create a JSON file with `.gantt` extension following this structure:

### Complete Example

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
| `description` | string | ❌ | Detailed description | `"Build user interface"` |
| `start_date` | date | ✅ | Start date (YYYY-MM-DD) | `"2024-01-08"` |
| `end_date` | date | ✅ | End date (YYYY-MM-DD) | `"2024-01-15"` |
| `status` | enum | ❌ | Current status | `"in_progress"` |
| `priority` | enum | ❌ | Priority level | `"high"` |
| `progress_percent` | integer | ❌ | Completion % (0-100) | `75` |
| `assigned_resources` | array | ❌ | List of resource IDs | `["dev_1", "qa_1"]` |
| `dependencies` | array | ❌ | List of prerequisite task IDs | `["design_phase"]` |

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

## 📈 Output Features

The generated Excel file includes:

### 🎨 Visual Elements
- **Colored task bars** based on status and priority
- **Progress indicators** showing completion percentage
- **Timeline headers** with date labels
- **Critical path highlighting** in red
- **Professional formatting** with proper fonts and spacing

### 📋 Data Tables
- **Task information** (name, dates, duration, progress, status)
- **Resource assignments** clearly displayed
- **Project timeline** overview at the top
- **Freeze panes** to keep headers visible while scrolling

### 🔍 Smart Features
- **Automatic dependency resolution** - tasks are scheduled based on dependencies
- **Critical path calculation** - identifies the longest path through the project
- **Resource utilization tracking** - shows resource workload percentages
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

- **DataProcessing**: JSON parsing, validation, dependency resolution
- **ChartGeneration**: Layout calculation, visual elements, color schemes  
- **FileExport**: Excel generation with professional formatting
- **CLI**: User-friendly command-line interface

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

---

**Need help?** Run `python main.py --help` for command details or check the [User Guide](docs/user_guide.md) for more examples.

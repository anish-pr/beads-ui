# 📿 Beads UI

A beautiful web dashboard for the [beads](https://github.com/steveyegge/beads) issue tracker.

![Dashboard](https://img.shields.io/badge/dashboard-purple?style=for-the-badge)
![Python](https://img.shields.io/badge/python-3.8+-blue?style=for-the-badge)
![Flask](https://img.shields.io/badge/flask-2.0+-green?style=for-the-badge)

## Features

- 📊 **Dashboard Stats** - Total, open, in-progress, blocked, closed counts at a glance
- 🎯 **Epic Support** - View epics with progress bars and expandable child tasks
- 🔗 **Dependencies** - Visualize blocks/blocked-by relationships
- 📜 **Activity Timeline** - Track creates, updates, status changes
- 🔍 **Filtering** - Filter by status (open/in-progress/blocked/closed) and type (task/feature/bug/epic)
- 🌐 **JSON API** - Programmatic access to issues, epics, and dependencies

## Quick Start

### Option 1: Run from your beads project

```bash
# Install
pip install beads-ui

# Run from any directory with beads initialized
cd your-project
beads-ui
```

### Option 2: Specify database path

```bash
beads-ui --db /path/to/project/.beads/beads.db
```

### Option 3: Environment variable

```bash
export BEADS_DB=/path/to/.beads/beads.db
beads-ui
```

Then open http://localhost:5050

## Installation

```bash
pip install beads-ui
```

Or from source:

```bash
git clone https://github.com/anishpras/beads-ui
cd beads-ui
pip install -e .
```

## Usage

```bash
beads-ui [options]

Options:
  --db, -d PATH    Path to beads database (auto-detects by default)
  --port, -p PORT  Port to run on (default: 5050)
  --host HOST      Host to bind to (default: 0.0.0.0)
```

## Database Auto-Detection

Beads UI automatically finds your database by checking:
1. `BEADS_DB` environment variable
2. `.beads/beads.db` in current directory
3. `.beads/beads.db` in parent directories (up to 5 levels)
4. `~/.beads/beads.db` (global beads)

## API Endpoints

| Endpoint | Description |
|----------|-------------|
| `GET /` | Web dashboard |
| `GET /api/issues` | List issues (optional `?status=` and `?type=` filters) |
| `GET /api/epics` | List epics with children |
| `GET /api/dependencies` | List all dependencies |

## Claude/AI Agent Integration

Add this to your project's `AGENTS.md` or Claude skill:

```markdown
## Beads UI

To view the beads dashboard:
1. Run: `beads-ui --db /path/to/.beads/beads.db`
2. Open: http://localhost:5050

Or if in a beads project directory, just run: `beads-ui`
```

## Screenshots

### Issues View
- Filter by status and type
- See dependencies inline
- Click for details

### Epics View
- Progress bars showing completion
- Expandable child tasks
- Visual hierarchy

### Timeline
- Activity feed
- Status changes tracked
- Quick overview of recent work

## Requirements

- Python 3.8+
- Flask 2.0+
- A project with [beads](https://github.com/steveyegge/beads) initialized

## License

MIT

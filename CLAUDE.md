# Beads UI - Claude Integration

## What is Beads UI?

Beads UI is a web dashboard for viewing [beads](https://github.com/steveyegge/beads) issue tracker data. It provides a visual interface for:
- Viewing all issues with status/type filters
- Tracking epics with progress visualization
- Viewing dependency graphs
- Activity timeline

## Starting Beads UI

When the user wants to view the beads dashboard:

```bash
# If in a beads project directory (has .beads/beads.db)
python -m beads_ui

# Or with explicit database path
python -m beads_ui --db /path/to/project/.beads/beads.db

# Or install and run
pip install beads-ui
beads-ui
```

The dashboard runs at http://localhost:5050 by default.

## Auto-Setup for New Projects

If the user wants beads UI in their project:

1. Check if beads is initialized:
```bash
ls .beads/beads.db
```

2. If not initialized, suggest:
```bash
bd init
```

3. Start the UI:
```bash
# Quick start (auto-detects database)
pip install beads-ui && beads-ui

# Or run directly from source
python /path/to/beads-ui/beads_ui.py
```

## API Endpoints

The UI exposes JSON APIs:
- `GET /api/issues` - List all issues (supports `?status=` and `?type=` filters)
- `GET /api/epics` - List epics with their children
- `GET /api/dependencies` - List all dependency relationships

## Tips

- The UI auto-refreshes data on page load
- Click any issue card to see full details
- Epic cards expand to show child tasks
- Dependencies tab shows the full dependency graph
- Timeline shows recent activity across all issues

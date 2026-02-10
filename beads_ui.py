#!/usr/bin/env python3
"""
Beads UI - A web dashboard for the beads issue tracker.
https://github.com/steveyegge/beads
"""
import json
import os
import sqlite3
from datetime import datetime
from pathlib import Path
from flask import Flask, render_template_string, jsonify, request

app = Flask(__name__)
BEADS_DB = None

def find_beads_db():
    """Find the beads database, checking multiple locations."""
    if os.environ.get('BEADS_DB'):
        return Path(os.environ['BEADS_DB'])
    
    cwd_db = Path.cwd() / ".beads" / "beads.db"
    if cwd_db.exists():
        return cwd_db
    
    current = Path.cwd()
    for _ in range(5):
        db_path = current / ".beads" / "beads.db"
        if db_path.exists():
            return db_path
        if current.parent == current:
            break
        current = current.parent
    
    home_db = Path.home() / ".beads" / "beads.db"
    if home_db.exists():
        return home_db
    
    return None

def get_db():
    if not BEADS_DB:
        raise RuntimeError("No beads database found")
    conn = sqlite3.connect(str(BEADS_DB))
    conn.row_factory = sqlite3.Row
    return conn

def format_datetime(dt_str):
    if not dt_str:
        return ""
    try:
        dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
        return dt.strftime("%Y-%m-%d %H:%M")
    except:
        return dt_str

def format_relative_time(dt_str):
    if not dt_str:
        return ""
    try:
        dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
        now = datetime.now(dt.tzinfo) if dt.tzinfo else datetime.now()
        diff = now - dt
        if diff.days > 30:
            return dt.strftime("%b %d")
        elif diff.days > 0:
            return f"{diff.days}d ago"
        elif diff.seconds > 3600:
            return f"{diff.seconds // 3600}h ago"
        elif diff.seconds > 60:
            return f"{diff.seconds // 60}m ago"
        else:
            return "just now"
    except:
        return dt_str

HTML_TEMPLATE = '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Beads Dashboard</title>
    <style>
        :root{--bg:#fafafa;--bg-secondary:#fff;--bg-tertiary:#f3f4f6;--border:#e1e4e8;--text:#24292e;--text-muted:#586069;--accent:#7c3aed;--green:#22c55e;--green-light:#dcfce7;--yellow:#eab308;--yellow-light:#fef9c3;--red:#ef4444;--red-light:#fee2e2;--blue:#3b82f6;--blue-light:#dbeafe;--purple:#7c3aed;--purple-light:#ede9fe;--orange:#f97316;--orange-light:#ffedd5}
        *{box-sizing:border-box;margin:0;padding:0}
        body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;background:var(--bg);color:var(--text);line-height:1.5;padding:20px}
        .container{max-width:1400px;margin:0 auto}
        h1{font-size:1.8rem;margin-bottom:20px;display:flex;align-items:center;gap:10px}
        .stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:12px;margin-bottom:25px}
        .stat-card{background:var(--bg-secondary);border:1px solid var(--border);border-radius:10px;padding:16px;text-align:center;transition:transform .2s}
        .stat-card:hover{transform:translateY(-2px);box-shadow:0 4px 12px rgba(0,0,0,.1)}
        .stat-card .number{font-size:2rem;font-weight:700}
        .stat-card .label{color:var(--text-muted);font-size:.85rem}
        .stat-card.total .number{color:var(--accent)}.stat-card.open .number{color:var(--blue)}.stat-card.in-progress .number{color:var(--yellow)}.stat-card.closed .number{color:var(--green)}.stat-card.blocked .number{color:var(--red)}.stat-card.epics .number{color:var(--purple)}
        .tabs{display:flex;gap:8px;margin-bottom:20px;border-bottom:2px solid var(--border)}
        .tab{background:none;border:none;color:var(--text-muted);padding:10px 18px;cursor:pointer;font-size:.95rem;font-weight:500;border-bottom:2px solid transparent;margin-bottom:-2px}
        .tab:hover{color:var(--text)}.tab.active{color:var(--accent);border-bottom-color:var(--accent)}
        .filters{display:flex;gap:8px;margin-bottom:20px;flex-wrap:wrap}
        .filter-group{display:flex;gap:6px;align-items:center}
        .filter-label{font-size:.85rem;color:var(--text-muted)}
        .filter-btn{background:var(--bg-secondary);border:1px solid var(--border);color:var(--text);padding:6px 14px;border-radius:20px;cursor:pointer;font-size:.85rem}
        .filter-btn:hover{border-color:var(--accent);color:var(--accent)}.filter-btn.active{background:var(--accent);border-color:var(--accent);color:#fff}
        .issue-list{display:flex;flex-direction:column;gap:10px}
        .epic-card{background:var(--bg-secondary);border:2px solid var(--purple);border-radius:12px;overflow:hidden}
        .epic-header{background:var(--purple-light);padding:15px;cursor:pointer}
        .epic-title-row{display:flex;align-items:center;gap:10px}
        .epic-children{padding:0 10px 10px}
        .epic-children .issue-card{margin-left:20px;border-left:3px solid var(--purple-light)}
        .epic-progress{display:flex;align-items:center;gap:10px;margin-top:10px}
        .progress-bar{flex:1;height:6px;background:var(--border);border-radius:3px;overflow:hidden}
        .progress-fill{height:100%;background:var(--green)}
        .progress-text{font-size:.8rem;color:var(--text-muted)}
        .issue-card{background:var(--bg-secondary);border:1px solid var(--border);border-radius:10px;padding:14px;cursor:pointer;transition:all .2s}
        .issue-card:hover{border-color:var(--accent);box-shadow:0 2px 8px rgba(124,58,237,.1)}
        .issue-card.blocked{border-left:4px solid var(--red)}
        .issue-header{display:flex;align-items:center;gap:10px;margin-bottom:8px}
        .issue-id{font-family:monospace;background:var(--bg-tertiary);padding:3px 8px;border-radius:5px;font-size:.8rem;color:var(--accent);font-weight:500}
        .issue-title{font-weight:500;flex:1}
        .issue-meta{display:flex;gap:10px;font-size:.8rem;color:var(--text-muted);flex-wrap:wrap}
        .issue-deps{display:flex;gap:6px;margin-top:8px;flex-wrap:wrap}
        .dep-badge{font-size:.75rem;padding:2px 8px;border-radius:4px}
        .dep-badge.blocks{background:var(--orange-light);color:var(--orange)}.dep-badge.blocked-by{background:var(--red-light);color:var(--red)}.dep-badge.parent{background:var(--purple-light);color:var(--purple)}
        .status{padding:3px 10px;border-radius:12px;font-size:.8rem;font-weight:500}
        .status.open{background:var(--blue-light);color:var(--blue)}.status.in_progress{background:var(--yellow-light);color:#a16207}.status.closed{background:var(--green-light);color:#15803d}.status.blocked{background:var(--red-light);color:var(--red)}
        .priority{padding:2px 8px;border-radius:4px;font-size:.75rem;font-weight:600}
        .priority.p0{background:var(--red);color:#fff}.priority.p1{background:var(--orange);color:#fff}.priority.p2{background:var(--blue);color:#fff}.priority.p3{background:var(--text-muted);color:#fff}
        .type{padding:2px 8px;border-radius:4px;font-size:.75rem;font-weight:500}
        .type.epic{background:var(--purple-light);color:var(--purple)}.type.feature{background:var(--green-light);color:#15803d}.type.bug{background:var(--red-light);color:var(--red)}.type.task{background:var(--blue-light);color:var(--blue)}
        .timeline{position:relative;padding-left:30px}
        .timeline::before{content:'';position:absolute;left:10px;top:0;bottom:0;width:2px;background:var(--border)}
        .event{position:relative;background:var(--bg-secondary);border:1px solid var(--border);border-radius:10px;padding:14px;margin-bottom:12px}
        .event::before{content:'';position:absolute;left:-24px;top:18px;width:10px;height:10px;background:var(--accent);border-radius:50%;border:2px solid var(--bg)}
        .event.created::before{background:var(--blue)}.event.closed::before{background:var(--green)}.event.status_changed::before{background:var(--yellow)}
        .event-header{display:flex;justify-content:space-between;margin-bottom:6px}
        .event-type{font-weight:500;text-transform:capitalize;display:flex;align-items:center;gap:8px}
        .event-time{color:var(--text-muted);font-size:.85rem}
        .event-issue{font-family:monospace;color:var(--accent);font-size:.85rem;background:var(--bg-tertiary);padding:2px 6px;border-radius:4px}
        .event-detail{color:var(--text-muted);font-size:.9rem;margin-top:6px}
        .graph-section{background:var(--bg-secondary);border:1px solid var(--border);border-radius:12px;padding:20px;margin-bottom:20px}
        .graph-title{font-size:1rem;font-weight:600;margin-bottom:15px}
        .dep-list{display:flex;flex-direction:column;gap:8px}
        .dep-item{display:flex;align-items:center;gap:10px;padding:10px;background:var(--bg-tertiary);border-radius:8px}
        .dep-arrow{color:var(--text-muted);font-size:1.2rem}
        .modal{display:none;position:fixed;top:0;left:0;right:0;bottom:0;background:rgba(0,0,0,.5);z-index:1000;padding:20px;overflow-y:auto}
        .modal.active{display:flex;justify-content:center;align-items:flex-start}
        .modal-content{background:var(--bg-secondary);border-radius:16px;max-width:800px;width:100%;margin-top:40px;max-height:calc(100vh - 80px);overflow-y:auto;box-shadow:0 20px 40px rgba(0,0,0,.2)}
        .modal-header{padding:20px;border-bottom:1px solid var(--border);display:flex;justify-content:space-between;position:sticky;top:0;background:var(--bg-secondary);border-radius:16px 16px 0 0}
        .modal-close{background:var(--bg-tertiary);border:none;color:var(--text-muted);width:32px;height:32px;border-radius:8px;font-size:1.2rem;cursor:pointer}
        .modal-body{padding:20px}
        .detail-section{margin-bottom:20px}
        .detail-section h3{font-size:.85rem;color:var(--text-muted);margin-bottom:8px;text-transform:uppercase}
        .detail-section p{white-space:pre-wrap;line-height:1.6}
        .content-section{display:none}.content-section.active{display:block}
        .empty-state{text-align:center;padding:60px 20px;color:var(--text-muted)}
        .empty-state-icon{font-size:3rem;margin-bottom:15px}
        .db-info{font-size:.8rem;color:var(--text-muted);margin-bottom:20px;padding:8px 12px;background:var(--bg-tertiary);border-radius:6px;font-family:monospace}
    </style>
</head>
<body>
    <div class="container">
        <h1><span>📿</span> Beads Dashboard</h1>
        <div class="db-info">📁 {{ db_path }}</div>
        <div class="stats">
            <div class="stat-card total"><div class="number">{{ stats.total }}</div><div class="label">Total</div></div>
            <div class="stat-card epics"><div class="number">{{ stats.epics }}</div><div class="label">Epics</div></div>
            <div class="stat-card open"><div class="number">{{ stats.open }}</div><div class="label">Open</div></div>
            <div class="stat-card in-progress"><div class="number">{{ stats.in_progress }}</div><div class="label">In Progress</div></div>
            <div class="stat-card blocked"><div class="number">{{ stats.blocked }}</div><div class="label">Blocked</div></div>
            <div class="stat-card closed"><div class="number">{{ stats.closed }}</div><div class="label">Closed</div></div>
        </div>
        <div class="tabs">
            <button class="tab active" data-tab="issues">📋 Issues</button>
            <button class="tab" data-tab="epics">🎯 Epics</button>
            <button class="tab" data-tab="deps">🔗 Dependencies</button>
            <button class="tab" data-tab="timeline">📜 Timeline</button>
        </div>
        <div id="issues" class="content-section active">
            <div class="filters">
                <div class="filter-group"><span class="filter-label">Status:</span>
                    <button class="filter-btn active" data-filter="all">All</button>
                    <button class="filter-btn" data-filter="open">Open</button>
                    <button class="filter-btn" data-filter="in_progress">In Progress</button>
                    <button class="filter-btn" data-filter="blocked">Blocked</button>
                    <button class="filter-btn" data-filter="closed">Closed</button>
                </div>
                <div class="filter-group"><span class="filter-label">Type:</span>
                    <button class="type-btn filter-btn active" data-type="all">All</button>
                    <button class="type-btn filter-btn" data-type="task">Task</button>
                    <button class="type-btn filter-btn" data-type="feature">Feature</button>
                    <button class="type-btn filter-btn" data-type="bug">Bug</button>
                    <button class="type-btn filter-btn" data-type="epic">Epic</button>
                </div>
            </div>
            <div class="issue-list">{% for issue in issues %}
                <div class="issue-card {% if issue.is_blocked %}blocked{% endif %}" data-status="{{ issue.status }}" data-type="{{ issue.issue_type or 'task' }}" onclick="showIssue('{{ issue.id }}')">
                    <div class="issue-header"><span class="issue-id">{{ issue.id }}</span><span class="issue-title">{{ issue.title }}</span><span class="status {{ issue.status }}">{{ issue.status | replace('_', ' ') }}</span></div>
                    <div class="issue-meta"><span class="priority p{{ issue.priority }}">P{{ issue.priority }}</span>{% if issue.issue_type %}<span class="type {{ issue.issue_type }}">{{ issue.issue_type }}</span>{% endif %}<span>{{ issue.created_at_rel }}</span>{% if issue.assignee %}<span>👤 {{ issue.assignee }}</span>{% endif %}</div>
                    {% if issue.blocks or issue.blocked_by or issue.parent_id %}<div class="issue-deps">{% if issue.parent_id %}<span class="dep-badge parent">📦 {{ issue.parent_id }}</span>{% endif %}{% for b in issue.blocks %}<span class="dep-badge blocks">→ {{ b }}</span>{% endfor %}{% for b in issue.blocked_by %}<span class="dep-badge blocked-by">⛔ {{ b }}</span>{% endfor %}</div>{% endif %}
                </div>{% endfor %}
            </div>
        </div>
        <div id="epics" class="content-section">{% if epics %}<div class="issue-list">{% for epic in epics %}
            <div class="epic-card">
                <div class="epic-header" onclick="toggleEpic('{{ epic.id }}')">
                    <div class="epic-title-row"><span>🎯</span><span class="issue-id">{{ epic.id }}</span><span class="issue-title">{{ epic.title }}</span><span class="status {{ epic.status }}">{{ epic.status | replace('_', ' ') }}</span></div>
                    <div class="epic-progress"><div class="progress-bar"><div class="progress-fill" style="width:{{ epic.progress }}%"></div></div><span class="progress-text">{{ epic.closed_children }}/{{ epic.total_children }}</span></div>
                </div>
                <div class="epic-children" id="epic-{{ epic.id }}" style="display:none">{% for child in epic.children %}
                    <div class="issue-card" onclick="showIssue('{{ child.id }}')"><div class="issue-header"><span class="issue-id">{{ child.id }}</span><span class="issue-title">{{ child.title }}</span><span class="status {{ child.status }}">{{ child.status | replace('_', ' ') }}</span></div></div>
                {% endfor %}{% if not epic.children %}<div class="empty-state" style="padding:20px"><p>No children</p></div>{% endif %}</div>
            </div>{% endfor %}</div>
        {% else %}<div class="empty-state"><div class="empty-state-icon">🎯</div><p>No epics</p><p style="font-size:.9rem;margin-top:8px"><code>bd create "Title" --type epic</code></p></div>{% endif %}</div>
        <div id="deps" class="content-section">{% if dependencies %}<div class="graph-section"><div class="graph-title">🔗 Dependencies</div><div class="dep-list">{% for dep in dependencies %}
            <div class="dep-item"><span class="issue-id">{{ dep.issue_id }}</span><span class="dep-arrow">→</span><span class="dep-badge">{{ dep.type }}</span><span class="dep-arrow">→</span><span class="issue-id">{{ dep.depends_on_id }}</span></div>
        {% endfor %}</div></div>{% else %}<div class="empty-state"><div class="empty-state-icon">🔗</div><p>No dependencies</p></div>{% endif %}</div>
        <div id="timeline" class="content-section"><div class="timeline">{% for event in events %}
            <div class="event {{ event.event_type }}"><div class="event-header"><span class="event-type">{{ event.event_type | replace('_', ' ') }} <span class="event-issue">{{ event.issue_id }}</span></span><span class="event-time">{{ event.created_at_fmt }}</span></div>{% if event.title %}<div class="event-detail"><strong>{{ event.title }}</strong></div>{% endif %}{% if event.extra_info %}<div class="event-detail">{{ event.extra_info }}</div>{% endif %}</div>
        {% endfor %}</div></div>
    </div>
    <div class="modal" id="modal"><div class="modal-content"><div class="modal-header"><span id="modal-title"></span><button class="modal-close" onclick="closeModal()">×</button></div><div class="modal-body" id="modal-body"></div></div></div>
    <script>
        const issues={{ issues_json | safe }};
        document.querySelectorAll('.tab').forEach(t=>t.addEventListener('click',()=>{document.querySelectorAll('.tab').forEach(x=>x.classList.remove('active'));document.querySelectorAll('.content-section').forEach(x=>x.classList.remove('active'));t.classList.add('active');document.getElementById(t.dataset.tab).classList.add('active')}));
        let sf='all',tf='all';
        function af(){document.querySelectorAll('#issues .issue-card').forEach(c=>{c.style.display=(sf==='all'||c.dataset.status===sf)&&(tf==='all'||c.dataset.type===tf)?'block':'none'})}
        document.querySelectorAll('.filter-btn:not(.type-btn)').forEach(b=>b.addEventListener('click',()=>{document.querySelectorAll('.filter-btn:not(.type-btn)').forEach(x=>x.classList.remove('active'));b.classList.add('active');sf=b.dataset.filter;af()}));
        document.querySelectorAll('.type-btn').forEach(b=>b.addEventListener('click',()=>{document.querySelectorAll('.type-btn').forEach(x=>x.classList.remove('active'));b.classList.add('active');tf=b.dataset.type;af()}));
        function toggleEpic(id){const e=document.getElementById('epic-'+id);e.style.display=e.style.display==='none'?'block':'none'}
        function showIssue(id){const i=issues.find(x=>x.id===id);if(!i)return;document.getElementById('modal-title').innerHTML=`<span class="issue-id">${i.id}</span> <span class="status ${i.status}">${i.status}</span>`;let h=`<div class="detail-section"><h3>Title</h3><p>${i.title}</p></div>`;if(i.description)h+=`<div class="detail-section"><h3>Description</h3><p>${i.description}</p></div>`;h+=`<div class="detail-section"><h3>Details</h3><p>Priority: P${i.priority}<br>Type: ${i.issue_type||'task'}<br>Created: ${i.created_at_fmt}${i.assignee?'<br>Assignee: '+i.assignee:''}${i.closed_at_fmt?'<br>Closed: '+i.closed_at_fmt:''}</p></div>`;if(i.close_reason)h+=`<div class="detail-section"><h3>Close Reason</h3><p>${i.close_reason}</p></div>`;document.getElementById('modal-body').innerHTML=h;document.getElementById('modal').classList.add('active')}
        function closeModal(){document.getElementById('modal').classList.remove('active')}
        document.getElementById('modal').addEventListener('click',e=>{if(e.target.id==='modal')closeModal()});
        document.addEventListener('keydown',e=>{if(e.key==='Escape')closeModal()});
    </script>
</body>
</html>'''

@app.route('/')
def index():
    conn = get_db()
    stats = {
        'total': conn.execute("SELECT COUNT(*) FROM issues WHERE status != 'tombstone'").fetchone()[0],
        'open': conn.execute("SELECT COUNT(*) FROM issues WHERE status = 'open'").fetchone()[0],
        'in_progress': conn.execute("SELECT COUNT(*) FROM issues WHERE status = 'in_progress'").fetchone()[0],
        'closed': conn.execute("SELECT COUNT(*) FROM issues WHERE status = 'closed'").fetchone()[0],
        'blocked': conn.execute("SELECT COUNT(*) FROM issues WHERE status = 'blocked'").fetchone()[0],
        'epics': conn.execute("SELECT COUNT(*) FROM issues WHERE issue_type = 'epic'").fetchone()[0],
    }
    all_deps, blocked_by, parent_child = {}, {}, {}
    for row in conn.execute("SELECT issue_id, depends_on_id, type FROM dependencies").fetchall():
        if row['type'] == 'blocks':
            all_deps.setdefault(row['issue_id'], []).append(row['depends_on_id'])
            blocked_by.setdefault(row['depends_on_id'], []).append(row['issue_id'])
        elif row['type'] == 'parent-child':
            parent_child[row['issue_id']] = row['depends_on_id']
    issues = []
    for row in conn.execute("SELECT id,title,description,status,priority,issue_type,created_at,created_by,updated_at,closed_at,close_reason,assignee FROM issues WHERE status!='tombstone' ORDER BY CASE status WHEN 'blocked' THEN 1 WHEN 'in_progress' THEN 2 WHEN 'open' THEN 3 ELSE 4 END,priority,updated_at DESC").fetchall():
        issue = dict(row)
        issue['created_at_fmt'] = format_datetime(issue['created_at'])
        issue['created_at_rel'] = format_relative_time(issue['created_at'])
        issue['closed_at_fmt'] = format_datetime(issue['closed_at'])
        issue['blocks'] = all_deps.get(issue['id'], [])
        issue['blocked_by'] = blocked_by.get(issue['id'], [])
        issue['parent_id'] = parent_child.get(issue['id'])
        issue['is_blocked'] = len(issue['blocked_by']) > 0
        issues.append(issue)
    epics = []
    for i in issues:
        if i['issue_type'] == 'epic':
            children = [x for x in issues if parent_child.get(x['id']) == i['id']]
            epic = dict(i)
            epic['children'] = children
            epic['total_children'] = len(children)
            epic['closed_children'] = len([c for c in children if c['status'] == 'closed'])
            epic['progress'] = (epic['closed_children'] / epic['total_children'] * 100) if epic['total_children'] else 0
            epics.append(epic)
    dependencies = [dict(r) for r in conn.execute("SELECT issue_id,depends_on_id,type FROM dependencies ORDER BY created_at DESC").fetchall()]
    events = []
    for row in conn.execute("SELECT issue_id,event_type,actor,new_value,comment,created_at FROM events ORDER BY created_at DESC LIMIT 50").fetchall():
        t = conn.execute("SELECT title FROM issues WHERE id=?", (row['issue_id'],)).fetchone()
        events.append({'issue_id': row['issue_id'], 'event_type': row['event_type'], 'created_at_fmt': format_datetime(row['created_at']), 'title': t[0] if t else '', 'extra_info': f"→ {row['new_value']}" if row['new_value'] else ''})
    conn.close()
    return render_template_string(HTML_TEMPLATE, stats=stats, issues=issues, issues_json=json.dumps(issues), epics=epics, dependencies=dependencies, events=events, db_path=str(BEADS_DB))

@app.route('/api/issues')
def api_issues():
    conn = get_db()
    q, p = "SELECT * FROM issues WHERE status!='tombstone'", []
    if request.args.get('status'): q += " AND status=?"; p.append(request.args.get('status'))
    if request.args.get('type'): q += " AND issue_type=?"; p.append(request.args.get('type'))
    r = [dict(row) for row in conn.execute(q + " ORDER BY updated_at DESC", p).fetchall()]
    conn.close()
    return jsonify(r)

@app.route('/api/epics')
def api_epics():
    conn = get_db()
    epics = []
    for row in conn.execute("SELECT * FROM issues WHERE issue_type='epic' AND status!='tombstone'").fetchall():
        epic = dict(row)
        epic['children'] = [dict(c) for c in conn.execute("SELECT i.* FROM issues i JOIN dependencies d ON i.id=d.issue_id WHERE d.depends_on_id=? AND d.type='parent-child'", (epic['id'],)).fetchall()]
        epics.append(epic)
    conn.close()
    return jsonify(epics)

def main():
    import argparse
    global BEADS_DB
    parser = argparse.ArgumentParser(description='Beads UI - Web dashboard for beads')
    parser.add_argument('--db', '-d', help='Path to beads database')
    parser.add_argument('--port', '-p', type=int, default=5050)
    parser.add_argument('--host', default='0.0.0.0')
    args = parser.parse_args()
    BEADS_DB = Path(args.db) if args.db else find_beads_db()
    if not BEADS_DB or not BEADS_DB.exists():
        print("❌ No beads database found!\n\nOptions:\n  1. Run from a beads project directory\n  2. beads-ui --db /path/to/.beads/beads.db\n  3. Set BEADS_DB env var\n\nInit beads: bd init")
        exit(1)
    print(f"📿 Beads UI\n📁 {BEADS_DB}\n🚀 http://localhost:{args.port}")
    app.run(host=args.host, port=args.port, debug=True)

if __name__ == '__main__':
    main()

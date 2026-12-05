from diagram_style import (
    setup_canvas, draw_uml_class, draw_arrow, draw_polyline_arrow, save_diagram
)

fig, ax = setup_canvas(10.0, 7.6)

# 1. repositories (top-left)
draw_uml_class(
    ax, 0.30, 5.65, 2.65,
    "repositories",
    [
        "PK  id : INTEGER",
        "    owner : VARCHAR (idx)",
        "    name : VARCHAR (idx)",
        "    created_at : TIMESTAMP",
        "UK  _owner_name_uc(owner, name)",
    ],
    role="green", line_h=0.19, body_fs=8.4, fontsize=10.0, stereotype="<<table>>"
)

# 2. releases (top-center)
draw_uml_class(
    ax, 3.65, 5.45, 2.85,
    "releases",
    [
        "PK  id : INTEGER",
        "FK  repository_id : INTEGER",
        "    tag_name : VARCHAR (idx)",
        "    previous_tag : VARCHAR?",
        "    published_at : TIMESTAMP?",
        "    created_at : TIMESTAMP",
        "UK  _repo_tag_uc(repository_id, tag_name)",
    ],
    role="green", line_h=0.19, body_fs=8.4, fontsize=10.0, stereotype="<<table>>"
)

# 3. release_approvals (top-right, standalone logical relation)
draw_uml_class(
    ax, 7.10, 4.95, 2.60,
    "release_approvals",
    [
        "PK  id : INTEGER",
        "    repository : VARCHAR (idx)",
        "    release : VARCHAR (idx)",
        "    status : VARCHAR",
        "    approver_name : VARCHAR?",
        "    approver_role : VARCHAR?",
        "    notes : TEXT?",
        "    actions_completed : JSON?",
        "    created_at : TIMESTAMP",
        "    updated_at : TIMESTAMP?",
    ],
    role="red", line_h=0.185, body_fs=8.3, fontsize=10.0, stereotype="<<table>>"
)

# 4. git_metrics (bottom-left)
draw_uml_class(
    ax, 0.30, 0.35, 3.45,
    "git_metrics",
    [
        "PK  id : INTEGER",
        "FK  release_id : INTEGER (UNIQUE, CASCADE)",
        "    release_interval_days : INTEGER",
        "    commit_count : INTEGER",
        "    merge_commit_count : INTEGER",
        "    unique_contributors : INTEGER",
        "    commits_per_day : FLOAT",
        "    commits_per_contributor : FLOAT",
        "    files_changed : INTEGER",
        "    lines_added / lines_deleted : INTEGER",
        "    code_churn : INTEGER",
        "    avg_changes_per_file : FLOAT",
        "    dependency_changes : INTEGER",
        "    pr_count / merged_pr_count : INTEGER",
        "    avg_pr_merge_time_hours : FLOAT",
        "    max_pr_merge_time_hours : FLOAT",
        "    large_pr_count : INTEGER",
    ],
    role="purple", line_h=0.185, body_fs=8.3, fontsize=10.0, stereotype="<<table>>"
)

# 5. risk_assessments (bottom-right)
draw_uml_class(
    ax, 5.45, 1.95, 3.55,
    "risk_assessments",
    [
        "PK  id : INTEGER",
        "FK  release_id : INTEGER (UNIQUE, CASCADE)",
        "    risk_score : FLOAT",
        "    risk_level : VARCHAR",
        "    confidence : FLOAT",
        "    trend : VARCHAR",
        "    findings_json : JSON?",
        "    llm_explanation : VARCHAR?",
    ],
    role="orange", line_h=0.195, body_fs=8.5, fontsize=10.0, stereotype="<<table>>"
)

# Relationship lines & cardinalities
# repositories (1) -> (0..*) releases
draw_arrow(ax, (2.95, 6.45), (3.65, 6.45), label="1 .. *", label_offset=(0, 0.16), fontsize=9.0)

# releases (1) -> (0..1) git_metrics
draw_polyline_arrow(ax, [(4.45, 5.45), (4.45, 4.45), (2.05, 4.45), (2.05, 3.94)],
                    label="1 .. 0..1 (CASCADE)", label_xy=(3.30, 4.45), fontsize=8.8)

# releases (1) -> (0..1) risk_assessments
draw_polyline_arrow(ax, [(5.60, 5.45), (5.60, 4.45), (7.20, 4.45), (7.20, 3.95)],
                    label="1 .. 0..1 (CASCADE)", label_xy=(6.45, 4.45), fontsize=8.8)

# releases <- logical link -> release_approvals (no DB FK)
draw_arrow(ax, (6.50, 6.35), (7.10, 6.35), dashed=True, arrowstyle="<->",
           label="logical\n(repo, tag)", label_offset=(0, 0.28), fontsize=8.3)

# Note box at bottom right explaining Alembic/runtime DB behavior
draw_uml_class(
    ax, 5.45, 0.35, 4.25,
    "Database Engine & Fallback Notes",
    [
        "- Primary: PostgreSQL / Supabase (psycopg2-binary)",
        "- Fallback: Local SQLite (backend/app/releaseshield.db)",
        "- ApprovalService falls back to _IN_MEMORY_APPROVALS",
        "- Alembic env.py tracks first 4 tables; ApprovalRecord in models/",
    ],
    role="blue", line_h=0.19, body_fs=8.3, fontsize=9.5, stereotype="<<note>>"
)

save_diagram(fig, "fig_3_10_er_diagram")

import json
import pandas as pd
from pathlib import Path
from typing import List, Dict, Any
from tracker.config import BASE_DIR, setup_logging
from tracker.normalizer import parse_annual_salary

logger = setup_logging()

def generate_csv(new_jobs: List[Dict[str, Any]], output_path: Path = BASE_DIR / "new_jobs.csv") -> None:
    """Generates a CSV file containing all new jobs."""
    if not new_jobs:
        # Create empty CSV with columns
        df = pd.DataFrame(columns=["company", "title", "location", "repository", "category", "salary", "age", "url"])
    else:
        df = pd.DataFrame(new_jobs)
        # Select and reorder columns
        df = df[["company", "title", "location", "repository", "category", "salary", "age", "url"]]
        
    df.to_csv(output_path, index=False, encoding="utf-8")
    logger.info(f"Generated CSV with {len(new_jobs)} jobs at: {output_path}")

def generate_html(new_jobs: List[Dict[str, Any]], output_path: Path = BASE_DIR / "new_jobs.html") -> None:
    """Generates a modern, responsive HTML page to browse new jobs."""
    # Annual salary (top of range) computed once in Python so the dashboard's
    # sort uses the same hourly/"missing K" rules as the salary floor.
    for job in new_jobs:
        parsed = parse_annual_salary(job.get("salary") or "")
        job["salary_value"] = parsed[1] if parsed else 0
    jobs_json = json.dumps(new_jobs)
    
    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>JobTracker - New Graduate Opportunities</title>
    <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <style>
        :root {{
            --bg-color: #0b0f19;
            --card-bg: rgba(22, 28, 45, 0.6);
            --card-border: rgba(255, 255, 255, 0.08);
            --text-primary: #f3f4f6;
            --text-secondary: #9ca3af;
            --accent: #3b82f6;
            --accent-hover: #2563eb;
            --success: #10b981;
            --danger: #ef4444;
            --shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.37);
        }}

        * {{
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }}

        body {{
            background-color: var(--bg-color);
            background-image: 
                radial-gradient(at 0% 0%, rgba(59, 130, 246, 0.1) 0px, transparent 50%),
                radial-gradient(at 100% 100%, rgba(16, 185, 129, 0.05) 0px, transparent 50%);
            color: var(--text-primary);
            font-family: 'Plus Jakarta Sans', sans-serif;
            min-height: 100vh;
            padding: 2rem 1rem;
            line-height: 1.5;
            scroll-behavior: smooth;
        }}

        .container {{
            max-width: 1200px;
            margin: 0 auto;
        }}

        header {{
            text-align: center;
            margin-bottom: 2rem;
        }}

        h1 {{
            font-size: 2.5rem;
            font-weight: 700;
            margin-bottom: 0.5rem;
            background: linear-gradient(135deg, #60a5fa 0%, #34d399 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }}

        .stats-badge {{
            display: inline-block;
            background: rgba(59, 130, 246, 0.15);
            border: 1px solid rgba(59, 130, 246, 0.3);
            color: #93c5fd;
            padding: 0.25rem 1rem;
            border-radius: 9999px;
            font-weight: 600;
            font-size: 0.9rem;
            margin-top: 0.5rem;
        }}

        .tab-count-badge {{
            background: rgba(167, 139, 250, 0.15);
            border-color: rgba(167, 139, 250, 0.35);
            color: #c4b5fd;
            margin-left: 0.5rem;
        }}

        /* Undo panel styling */
        .undo-container {{
            display: flex;
            justify-content: center;
            margin-bottom: 1.5rem;
        }}

        .undo-btn {{
            background: rgba(52, 211, 153, 0.15);
            border: 1px solid rgba(52, 211, 153, 0.3);
            color: #34d399;
            padding: 0.5rem 1.2rem;
            border-radius: 9999px;
            font-weight: 600;
            font-size: 0.85rem;
            cursor: pointer;
            display: flex;
            align-items: center;
            gap: 0.5rem;
            transition: all 0.2s ease;
            backdrop-filter: blur(8px);
            font-family: inherit;
        }}

        .undo-btn:hover {{
            background: rgba(52, 211, 153, 0.3);
            transform: translateY(-1px);
        }}

        .undo-btn:disabled {{
            opacity: 0.3;
            cursor: not-allowed;
            background: transparent;
            border-color: var(--card-border);
            color: var(--text-secondary);
            transform: none;
        }}

        /* Tabs styling */
        .tabs-container {{
            display: flex;
            justify-content: center;
            gap: 0.75rem;
            margin-bottom: 2rem;
            flex-wrap: wrap;
        }}

        .tab-btn {{
            padding: 0.6rem 1.2rem;
            background: var(--card-bg);
            border: 1px solid var(--card-border);
            border-radius: 9999px;
            color: var(--text-secondary);
            font-weight: 600;
            font-size: 0.9rem;
            font-family: inherit;
            cursor: pointer;
            transition: all 0.3s ease;
            backdrop-filter: blur(12px);
        }}

        .tab-btn:hover {{
            border-color: rgba(59, 130, 246, 0.4);
            color: var(--text-primary);
        }}

        .tab-btn.active {{
            background: var(--accent);
            border-color: var(--accent);
            color: white;
            box-shadow: 0 0 15px rgba(59, 130, 246, 0.4);
        }}

        .sub-tabs {{
            margin-top: -1.25rem;
            gap: 0.5rem;
        }}

        .sub-tab-btn {{
            padding: 0.4rem 0.95rem;
            font-size: 0.8rem;
        }}

        /* Search and Filter Panel */
        .controls-panel {{
            background: var(--card-bg);
            backdrop-filter: blur(12px);
            border: 1px solid var(--card-border);
            border-radius: 16px;
            padding: 1.25rem;
            margin-bottom: 2rem;
            box-shadow: var(--shadow);
            display: flex;
            flex-wrap: wrap;
            gap: 1rem;
            align-items: center;
        }}

        .search-box {{
            flex: 1;
            min-width: 280px;
        }}

        .search-box input {{
            width: 100%;
            padding: 0.75rem 1rem;
            background: rgba(15, 23, 42, 0.6);
            border: 1px solid var(--card-border);
            border-radius: 10px;
            color: var(--text-primary);
            font-family: inherit;
            font-size: 1rem;
            transition: all 0.3s ease;
        }}

        .search-box input:focus {{
            outline: none;
            border-color: var(--accent);
            box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.2);
        }}

        .filter-group {{
            display: flex;
            gap: 1rem;
            align-items: center;
            flex-wrap: wrap;
        }}

        .sort-select {{
            padding: 0.75rem 1rem;
            background: rgba(15, 23, 42, 0.6);
            border: 1px solid var(--card-border);
            border-radius: 10px;
            color: var(--text-primary);
            font-family: inherit;
            font-size: 0.95rem;
            cursor: pointer;
            outline: none;
            transition: all 0.3s ease;
        }}

        .sort-select:focus {{
            border-color: var(--accent);
        }}

        /* Section navigation bar */
        .section-nav-container {{
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 0.75rem;
            margin-bottom: 2rem;
            background: rgba(22, 28, 45, 0.4);
            border: 1px solid var(--card-border);
            border-radius: 12px;
            padding: 0.6rem 1rem;
            flex-wrap: wrap;
            box-shadow: var(--shadow);
            backdrop-filter: blur(8px);
        }}

        .section-nav-label {{
            font-size: 0.8rem;
            font-weight: 700;
            color: var(--text-secondary);
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }}

        .section-nav-btn {{
            background: rgba(255, 255, 255, 0.04);
            border: 1px solid rgba(255, 255, 255, 0.08);
            border-radius: 6px;
            padding: 0.35rem 0.75rem;
            color: #93c5fd;
            font-size: 0.8rem;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.2s ease;
            font-family: inherit;
        }}

        .section-nav-btn:hover {{
            background: var(--accent);
            border-color: var(--accent);
            color: white;
        }}

        /* Grouped Sections styling */
        .repo-group {{
            background: rgba(15, 23, 42, 0.3);
            border: 1px solid rgba(255, 255, 255, 0.04);
            border-radius: 20px;
            padding: 1.75rem;
            margin-bottom: 2.5rem;
            box-shadow: inset 0 0 20px rgba(0, 0, 0, 0.2);
            scroll-margin-top: 1.5rem;
        }}

        .repo-title {{
            font-size: 1.6rem;
            font-weight: 700;
            color: #93c5fd;
            margin-bottom: 1.5rem;
            border-bottom: 1px solid rgba(255, 255, 255, 0.08);
            padding-bottom: 0.5rem;
            letter-spacing: -0.02em;
        }}

        .category-group {{
            margin-bottom: 2rem;
            scroll-margin-top: 2rem;
        }}

        .category-group:last-child {{
            margin-bottom: 0;
        }}

        .category-title {{
            font-size: 1.15rem;
            font-weight: 600;
            color: #34d399;
            margin-bottom: 1rem;
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }}

        /* Jobs Grid */
        .jobs-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
            gap: 1.25rem;
        }}

        /* Card styling */
        .job-card {{
            background: var(--card-bg);
            backdrop-filter: blur(12px);
            border: 1px solid var(--card-border);
            border-radius: 16px;
            padding: 1.25rem;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            box-shadow: var(--shadow);
            transition: transform 0.3s cubic-bezier(0.4, 0, 0.2, 1), border-color 0.3s ease;
            position: relative;
        }}

        .job-card:hover {{
            transform: translateY(-4px);
            border-color: rgba(59, 130, 246, 0.4);
        }}

        .card-header {{
            display: flex;
            justify-content: space-between;
            align-items: flex-start;
            gap: 0.5rem;
            margin-bottom: 0.4rem;
        }}

        .company-name {{
            font-size: 0.85rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: var(--success);
        }}

        .close-btn {{
            background: transparent;
            border: none;
            color: var(--text-secondary);
            font-size: 1.25rem;
            cursor: pointer;
            padding: 0;
            line-height: 1;
            transition: color 0.2s, transform 0.1s;
            opacity: 0.4;
            margin-top: -2px;
        }}

        .close-btn:hover {{
            color: var(--danger);
            opacity: 1;
            transform: scale(1.15);
        }}

        .job-title {{
            font-size: 1.1rem;
            font-weight: 600;
            color: var(--text-primary);
            margin-bottom: 0.75rem;
            display: -webkit-box;
            -webkit-line-clamp: 2;
            -webkit-box-orient: vertical;
            overflow: hidden;
            min-height: 3.3rem;
        }}

        .job-meta {{
            font-size: 0.85rem;
            color: var(--text-secondary);
            margin-bottom: 1.25rem;
            display: flex;
            flex-direction: column;
            gap: 0.4rem;
        }}

        .meta-item {{
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }}

        .meta-icon {{
            width: 14px;
            height: 14px;
            fill: currentColor;
            opacity: 0.7;
        }}

        .salary-ask {{
            display: inline-block;
            font-size: 0.8rem;
            font-weight: 600;
            color: var(--text-secondary);
            text-decoration: none;
            border: 1px dashed var(--card-border);
            border-radius: 9999px;
            padding: 0.15rem 0.6rem;
        }}

        .salary-ask:hover {{
            color: var(--text-primary);
            border-color: rgba(59, 130, 246, 0.6);
        }}

        .salary-badge {{
            display: inline-flex;
            align-items: center;
            background: rgba(16, 185, 129, 0.12);
            border: 1px solid rgba(16, 185, 129, 0.25);
            color: #34d399;
            font-size: 0.75rem;
            font-weight: 700;
            padding: 0.15rem 0.5rem;
            border-radius: 6px;
            align-self: flex-start;
        }}

        .fit-badge {{
            display: inline-flex;
            align-items: center;
            font-size: 0.75rem;
            font-weight: 700;
            padding: 0.15rem 0.5rem;
            border-radius: 6px;
            cursor: help;
            border: 1px solid;
        }}
        .fit-high {{ background: rgba(139, 92, 246, 0.14); border-color: rgba(139, 92, 246, 0.35); color: #a78bfa; }}
        .fit-mid {{ background: rgba(245, 158, 11, 0.12); border-color: rgba(245, 158, 11, 0.3); color: #fbbf24; }}
        .fit-low {{ background: rgba(148, 163, 184, 0.1); border-color: rgba(148, 163, 184, 0.25); color: #94a3b8; }}

        .flag-badge {{
            display: inline-flex;
            align-items: center;
            background: rgba(239, 68, 68, 0.1);
            border: 1px solid rgba(239, 68, 68, 0.25);
            color: #f87171;
            font-size: 0.72rem;
            font-weight: 600;
            padding: 0.15rem 0.5rem;
            border-radius: 6px;
        }}

        .fit-chips {{
            display: flex;
            flex-wrap: wrap;
            gap: 0.35rem;
            margin-top: 0.4rem;
        }}

        .strength-badge, .gap-badge {{
            display: inline-flex;
            align-items: center;
            font-size: 0.72rem;
            font-weight: 600;
            padding: 0.15rem 0.5rem;
            border-radius: 6px;
        }}

        .strength-badge {{
            background: rgba(34, 197, 94, 0.1);
            border: 1px solid rgba(34, 197, 94, 0.25);
            color: #4ade80;
        }}

        .gap-badge {{
            background: rgba(234, 179, 8, 0.1);
            border: 1px solid rgba(234, 179, 8, 0.25);
            color: #facc15;
        }}

        .fit-note {{
            font-size: 0.78rem;
            color: var(--text-secondary);
            font-style: italic;
            line-height: 1.35;
        }}

        .badge-group {{
            display: flex;
            gap: 0.5rem;
            margin-top: 0.25rem;
            flex-wrap: wrap;
        }}

        .age-badge {{
            display: inline-flex;
            align-items: center;
            background: rgba(59, 130, 246, 0.12);
            border: 1px solid rgba(59, 130, 246, 0.25);
            color: #93c5fd;
            font-size: 0.75rem;
            font-weight: 700;
            padding: 0.15rem 0.5rem;
            border-radius: 6px;
            align-self: flex-start;
        }}

        .warning-badge {{
            display: inline-flex;
            align-items: center;
            background: rgba(245, 158, 11, 0.12);
            border: 1px solid rgba(245, 158, 11, 0.25);
            color: #fbbf24;
            font-size: 0.75rem;
            font-weight: 700;
            padding: 0.15rem 0.5rem;
            border-radius: 6px;
            align-self: flex-start;
        }}

        .apply-btn {{
            display: block;
            text-align: center;
            background: var(--accent);
            color: white;
            padding: 0.7rem;
            border-radius: 10px;
            text-decoration: none;
            font-weight: 600;
            font-size: 0.9rem;
            transition: background-color 0.2s, transform 0.1s;
        }}

        .apply-btn:hover {{
            background: var(--accent-hover);
        }}

        .apply-btn:active {{
            transform: scale(0.98);
        }}

        .no-results {{
            text-align: center;
            padding: 4rem 2rem;
            color: var(--text-secondary);
            font-size: 1.2rem;
            width: 100%;
        }}

        .fetch-btn {{
            background: linear-gradient(135deg, rgba(59, 130, 246, 0.2) 0%, rgba(16, 185, 129, 0.2) 100%);
            border: 1px solid rgba(59, 130, 246, 0.4);
            color: #60a5fa;
            padding: 0.6rem 1.4rem;
            border-radius: 9999px;
            font-weight: 700;
            font-size: 0.92rem;
            cursor: pointer;
            display: inline-flex;
            align-items: center;
            gap: 0.6rem;
            transition: all 0.25s ease;
            backdrop-filter: blur(12px);
            font-family: inherit;
            box-shadow: 0 4px 15px rgba(59, 130, 246, 0.15);
        }}

        .fetch-btn:hover {{
            background: linear-gradient(135deg, rgba(59, 130, 246, 0.35) 0%, rgba(16, 185, 129, 0.35) 100%);
            border-color: #60a5fa;
            color: #ffffff;
            transform: translateY(-1px);
            box-shadow: 0 6px 20px rgba(59, 130, 246, 0.3);
        }}

        .fetch-btn:active {{
            transform: translateY(0);
        }}

        .fetch-btn:disabled, .fetch-btn.loading {{
            opacity: 0.75;
            cursor: wait;
            pointer-events: none;
            border-color: rgba(59, 130, 246, 0.3);
        }}

        .fetch-btn.loading .fetch-icon {{
            animation: spin 1s linear infinite;
        }}

        @keyframes spin {{
            from {{ transform: rotate(0deg); }}
            to {{ transform: rotate(360deg); }}
        }}

        .toast-notification {{
            position: fixed;
            bottom: 2rem;
            right: 2rem;
            background: rgba(15, 23, 42, 0.95);
            border: 1px solid rgba(255, 255, 255, 0.15);
            padding: 0.9rem 1.4rem;
            border-radius: 12px;
            color: var(--text-primary);
            font-size: 0.92rem;
            font-weight: 600;
            display: flex;
            align-items: center;
            gap: 0.75rem;
            box-shadow: 0 10px 30px rgba(0, 0, 0, 0.5);
            backdrop-filter: blur(16px);
            z-index: 10000;
            opacity: 0;
            transform: translateY(20px);
            transition: all 0.3s cubic-bezier(0.16, 1, 0.3, 1);
            pointer-events: none;
            max-width: 440px;
        }}
        .toast-notification.show {{
            opacity: 1;
            transform: translateY(0);
            pointer-events: auto;
        }}
        .toast-notification.success {{
            border-color: rgba(16, 185, 129, 0.5);
            color: #34d399;
        }}
        .toast-notification.error {{
            border-color: rgba(239, 68, 68, 0.5);
            color: #f87171;
        }}
        .toast-notification code {{
            background: rgba(255, 255, 255, 0.1);
            padding: 0.15rem 0.35rem;
            border-radius: 4px;
            font-family: monospace;
            color: #93c5fd;
        }}

        @media (max-width: 768px) {{
            .controls-panel {{
                flex-direction: column;
                align-items: stretch;
            }}
            .search-box {{
                width: 100%;
            }}
            .filter-group {{
                width: 100%;
                justify-content: space-between;
            }}
        }}
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>JobTracker Dashboard</h1>
            <div id="stats-container">
                <span class="stats-badge" id="stats-badge">Loading...</span>
                <span class="stats-badge tab-count-badge" id="tab-count-badge" hidden title="Job tabs open in Chrome (jobs JobTracker knows), kept current by the JobTracker extension"></span>
            </div>
            <div style="display: flex; justify-content: center; flex-wrap: wrap; gap: 0.75rem; margin-top: 1rem;">
                <button class="fetch-btn" id="fetch-btn-all" data-label="Fetch All Jobs" onclick="triggerFetch('all')">
                    <svg class="fetch-icon" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">
                        <path d="M21.5 2v6h-6M21.34 15.57a10 10 0 1 1-.57-8.38l5.67-5.67"/>
                    </svg>
                    <span class="fetch-btn-text">Fetch All Jobs</span>
                </button>
                <button class="fetch-btn" id="fetch-btn-github" data-label="Fetch GitHub Only" onclick="triggerFetch('github')">
                    <svg class="fetch-icon" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">
                        <path d="M21.5 2v6h-6M21.34 15.57a10 10 0 1 1-.57-8.38l5.67-5.67"/>
                    </svg>
                    <span class="fetch-btn-text">Fetch GitHub Only</span>
                </button>
                <button class="fetch-btn" id="fetch-btn-linkedin" data-label="Fetch LinkedIn Only" onclick="triggerFetch('linkedin')">
                    <svg class="fetch-icon" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">
                        <path d="M21.5 2v6h-6M21.34 15.57a10 10 0 1 1-.57-8.38l5.67-5.67"/>
                    </svg>
                    <span class="fetch-btn-text">Fetch LinkedIn Only</span>
                </button>
                <button class="fetch-btn" id="fetch-btn-boards" data-label="Fetch Company Boards" onclick="triggerFetch('boards')">
                    <svg class="fetch-icon" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">
                        <path d="M21.5 2v6h-6M21.34 15.57a10 10 0 1 1-.57-8.38l5.67-5.67"/>
                    </svg>
                    <span class="fetch-btn-text">Fetch Company Boards</span>
                </button>
                <button class="fetch-btn" id="open-jobs-btn" onclick="openRemainingJobs()" title="Open every job shown below as tabs that load when you click them, then line up all job tabs right after this one, best resume fit first">
                    <span class="fetch-btn-text" id="open-jobs-text">🗂️ Open &amp; Arrange Job Tabs</span>
                </button>
            </div>
        </header>

        <div class="tabs-container">
            <button class="tab-btn active" data-repo="all" onclick="setTab('all')">All Repositories</button>
            <button class="tab-btn" data-repo="github" onclick="setTab('github')">GitHub Jobs</button>
            <button class="tab-btn" data-repo="linkedin" onclick="setTab('linkedin')">LinkedIn Jobs</button>
            <button class="tab-btn" data-repo="company-boards" onclick="setTab('company-boards')">Company Boards</button>
        </div>
        <div class="tabs-container sub-tabs" id="github-subtabs" hidden>
            <button class="tab-btn sub-tab-btn" data-repo="github" onclick="setTab('github')">All GitHub</button>
            <button class="tab-btn sub-tab-btn" data-repo="2027-AI-College-Jobs" onclick="setTab('2027-AI-College-Jobs')">2027 AI College Jobs</button>
            <button class="tab-btn sub-tab-btn" data-repo="SimplifyJobs" onclick="setTab('SimplifyJobs')">SimplifyJobs</button>
            <button class="tab-btn sub-tab-btn" data-repo="2027-SWE-College-Jobs" onclick="setTab('2027-SWE-College-Jobs')">2027 SWE College Jobs</button>
        </div>

        <div class="undo-container">
            <button class="undo-btn" id="undo-btn" onclick="undoLastAction()" disabled>
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M3 7v6h6M21 17a9 9 0 00-9-9 9 9 0 00-6 2.3L3 13"/></svg>
                Undo Last Action
            </button>
        </div>

        <div class="controls-panel">
            <div class="search-box">
                <input type="text" id="search-input" placeholder="Search by company, title, or location...">
            </div>
            <div class="filter-group">
                <select id="sort-select" class="sort-select">
                    <option value="fit-asc" selected>Least Relevant First (Default)</option>
                    <option value="fit">Most Relevant First</option>
                    <option value="none">Latest to Oldest</option>
                    <option value="salary-desc">Sort by Salary (High to Low)</option>
                    <option value="salary-asc">Sort by Salary (Low to High)</option>
                    <option value="salary-undefined">Undefined Salary</option>
                    <option value="company">Sort by Company</option>
                    <option value="location">Sort by Location</option>
                </select>
            </div>
        </div>

        <div id="section-nav-bar" class="section-nav-container" style="display: none;">
            <span class="section-nav-label">Toggle Sections:</span>
            <div id="section-nav-links" style="display: flex; gap: 0.5rem; flex-wrap: wrap;"></div>
        </div>

        <div id="dashboard-content">
            <!-- Structured groups will be dynamically rendered here -->
        </div>
    </div>

    <script>
        let jobs = {jobs_json};
        let activeTab = 'all';
        const undoStack = [];
        const disabledSections = new Set();

        const searchInput = document.getElementById('search-input');
        const sortSelect = document.getElementById('sort-select');
        const statsBadge = document.getElementById('stats-badge');
        const dashboardContent = document.getElementById('dashboard-content');
        const navBar = document.getElementById('section-nav-bar');
        const navLinks = document.getElementById('section-nav-links');
        const undoBtn = document.getElementById('undo-btn');

        // Retrieve local storage rules
        function getLocalStorageSet(key) {{
            return new Set(JSON.parse(localStorage.getItem(key) || '[]'));
        }}

        function saveLocalStorageSet(key, set) {{
            localStorage.setItem(key, JSON.stringify(Array.from(set)));
        }}

        function setTab(tabName) {{
            activeTab = tabName;
            const isGithub = !['all', 'linkedin', 'company-boards'].includes(tabName);
            document.querySelectorAll('.tab-btn').forEach(btn => {{
                const repo = btn.getAttribute('data-repo');
                // The top-level GitHub tab stays highlighted while any GitHub sub-tab is active
                const isActive = btn.classList.contains('sub-tab-btn')
                    ? repo === tabName
                    : repo === tabName || (repo === 'github' && isGithub);
                btn.classList.toggle('active', isActive);
            }});
            document.getElementById('github-subtabs').hidden = !isGithub;
            filterAndSortJobs();
        }}

        function hideJob(url, actionType = 'hide') {{
            const key = actionType === 'apply' ? 'applied_locally' : 'hidden_urls';
            const s = getLocalStorageSet(key);
            s.add(url);
            saveLocalStorageSet(key, s);
            
            undoStack.push({{ action: actionType, url: url }});
            updateUndoState();
            filterAndSortJobs();

            const apiUrl = (window.location.origin.includes('localhost') || window.location.origin.includes('127.0.0.1'))
                ? '/api/interact'
                : 'http://127.0.0.1:5050/api/interact';
            fetch(apiUrl, {{
                method: 'POST',
                headers: {{ 'Content-Type': 'application/json' }},
                body: JSON.stringify({{ url: url, action: actionType }})
            }}).catch(() => {{}});
        }}

        function undoLastAction() {{
            if (undoStack.length === 0) return;
            const last = undoStack.pop();
            const key = last.action === 'apply' ? 'applied_locally' : 'hidden_urls';
            // A bulk "Open Jobs in Tabs" is undone in one step
            const urls = last.urls || [last.url];

            const s = getLocalStorageSet(key);
            urls.forEach(u => s.delete(u));
            saveLocalStorageSet(key, s);
            
            updateUndoState();
            filterAndSortJobs();

            const apiUrl = (window.location.origin.includes('localhost') || window.location.origin.includes('127.0.0.1'))
                ? '/api/interact'
                : 'http://127.0.0.1:5050/api/interact';
            urls.forEach(u => fetch(apiUrl, {{
                method: 'POST',
                headers: {{ 'Content-Type': 'application/json' }},
                body: JSON.stringify({{ url: u, action: 'undo' }})
            }}).catch(() => {{}}));
        }}

        function updateUndoState() {{
            undoBtn.disabled = (undoStack.length === 0);
        }}

        function renderDashboard(filteredJobs) {{
            dashboardContent.innerHTML = '';
            navLinks.innerHTML = '';
            const navButtons = [];
            
            // Get hidden collections
            const hiddenSet = getLocalStorageSet('hidden_urls');
            const appliedSet = getLocalStorageSet('applied_locally');

            // Filter out hidden/locally applied cards
            const visibleJobs = filteredJobs.filter(job => !hiddenSet.has(job.url) && !appliedSet.has(job.url));

            // Filter by active tab
            let tabFiltered = visibleJobs;
            if (activeTab !== 'all') {{
                tabFiltered = visibleJobs.filter(job => {{
                    if (activeTab === 'github') {{
                        return job.repository !== 'linkedin' && job.repository !== 'company-boards';
                    }}
                    if (activeTab === 'SimplifyJobs') {{
                        return job.repository.startsWith('SimplifyJobs');
                    }}
                    return job.repository === activeTab;
                }});
            }}

            if (tabFiltered.length === 0) {{
                dashboardContent.innerHTML = '<div class="no-results">No new jobs found matching your filters.</div>';
                statsBadge.textContent = '0 New Jobs';
                navBar.style.display = 'none';
                return;
            }}

            statsBadge.textContent = `${{tabFiltered.length}} New Jobs Available`;
            shownJobs = tabFiltered;
            document.getElementById('open-jobs-text').textContent = tabFiltered.length
                ? `🗂️ Open ${{tabFiltered.length}} & Arrange Job Tabs` : '🗂️ Arrange Job Tabs';

            // Structured groupings mimicking target repositories
            let groups = {{
                "linkedin": {{
                    title: "LinkedIn Opportunities",
                    categories: {{ "All Roles": [] }}
                }},
                "company-boards": {{
                    title: "Company Job Boards",
                    categories: {{ "All Roles": [] }}
                }},
                "2027-AI-College-Jobs": {{
                    title: "2027 AI College Jobs",
                    categories: {{ "FAANG": [], "Finance": [], "Other": [] }}
                }},
                "SimplifyJobs": {{
                    title: "SimplifyJobs",
                    categories: {{ 
                        "Software Engineering": [], 
                        "Data Science, AI & Machine Learning": [] 
                    }}
                }},
                "2027-SWE-College-Jobs": {{
                    title: "2027 SWE College Jobs",
                    categories: {{ "FAANG": [], "Finance": [], "Other": [] }}
                }}
            }};

            // Distribute jobs into groups
            tabFiltered.forEach(job => {{
                if (job.repository === "linkedin" || job.repository === "company-boards") {{
                    groups[job.repository].categories["All Roles"].push(job);
                }} else if (job.repository === "2027-AI-College-Jobs") {{
                    const cat = job.category || "Other";
                    if (groups["2027-AI-College-Jobs"].categories[cat]) {{
                        groups["2027-AI-College-Jobs"].categories[cat].push(job);
                    }} else {{
                        groups["2027-AI-College-Jobs"].categories["Other"].push(job);
                    }}
                }} else if (job.repository.startsWith("SimplifyJobs")) {{
                    const cat = (job.category === "Data Science, AI & Machine Learning" || job.category === "Data Science/AI/ML") 
                        ? "Data Science, AI & Machine Learning" 
                        : "Software Engineering";
                    groups["SimplifyJobs"].categories[cat].push(job);
                }} else if (job.repository === "2027-SWE-College-Jobs") {{
                    const cat = job.category || "Other";
                    if (groups["2027-SWE-College-Jobs"].categories[cat]) {{
                        groups["2027-SWE-College-Jobs"].categories[cat].push(job);
                    }} else {{
                        groups["2027-SWE-College-Jobs"].categories["Other"].push(job);
                    }}
                }} else {{
                    if (!groups[job.repository]) {{
                        groups[job.repository] = {{
                            title: job.repository.toUpperCase(),
                            categories: {{ "Other": [] }}
                        }};
                    }}
                    groups[job.repository].categories["Other"].push(job);
                }}
            }});

            // Company / location / salary sorts are global orderings, so show every job in
            // one list instead of splitting it by the board it came from
            const sortLabels = {{
                'fit': 'Most Relevant', 'fit-asc': 'Least Relevant', 'company': 'Company', 'location': 'Location',
                'salary-desc': 'Salary (High to Low)', 'salary-asc': 'Salary (Low to High)',
            }};
            if (sortLabels[sortSelect.value]) {{
                groups = {{
                    "sorted": {{
                        title: `All Jobs, Sorted by ${{sortLabels[sortSelect.value]}}`,
                        categories: {{ "All Roles": tabFiltered }}
                    }}
                }};
            }}

            // Render groups
            Object.keys(groups).forEach(groupKey => {{
                const group = groups[groupKey];
                
                // Count how many jobs in this group
                let groupJobCount = 0;
                Object.keys(group.categories).forEach(catKey => {{
                    groupJobCount += group.categories[catKey].length;
                }});

                if (groupJobCount === 0) return;

                const groupDiv = document.createElement('div');
                groupDiv.className = 'repo-group';
                
                const groupTitle = document.createElement('h2');
                groupTitle.className = 'repo-title';
                groupTitle.textContent = group.title;
                groupDiv.appendChild(groupTitle);

                // Render categories inside group
                Object.keys(group.categories).forEach(catKey => {{
                    const catJobs = group.categories[catKey];
                    if (catJobs.length === 0) return;

                    const sectionId = 'sec-' + groupKey + '-' + catKey.replace(/\s+/g, '-').replace(/[^a-zA-Z0-9-]/g, '').toLowerCase();

                    const catDiv = document.createElement('div');
                    catDiv.className = 'category-group';
                    catDiv.id = sectionId;
                    if (disabledSections.has(sectionId)) {{
                        catDiv.style.display = 'none';
                    }}
                    
                    const catTitle = document.createElement('h3');
                    catTitle.className = 'category-title';
                    
                    // Add emojis or clean display names
                    let dispName = catKey;
                    let dispNameShort = catKey;
                    if (catKey === "FAANG") {{
                        dispName = "🔥 FAANG+ Roles";
                        dispNameShort = "FAANG+";
                    }} else if (catKey === "Finance") {{
                        dispName = "📈 Finance & Quant Roles";
                        dispNameShort = "Finance/Quant";
                    }} else if (catKey === "Other") {{
                        dispName = "💼 Other Roles";
                        dispNameShort = "Other";
                    }} else if (catKey === "Software Engineering") {{
                        dispName = "💻 Software Engineering Roles";
                        dispNameShort = "SWE";
                    }} else if (catKey === "Data Science, AI & Machine Learning") {{
                        dispName = "🤖 Data Science, AI & Machine Learning Roles";
                        dispNameShort = "DS/AI/ML";
                    }}
                    
                    catTitle.textContent = dispName;
                    catDiv.appendChild(catTitle);

                    // Add to nav buttons list
                    let buttonLabel = dispNameShort;
                    if ((activeTab === 'all' || activeTab === 'github') && groupKey !== 'sorted') {{
                        const prefix = groupKey === "2027-AI-College-Jobs" ? "AI" : groupKey === "2027-SWE-College-Jobs" ? "SWE" : groupKey === "linkedin" ? "LinkedIn" : groupKey === "company-boards" ? "Boards" : "Simplify";
                        buttonLabel = prefix + " - " + dispNameShort;
                    }}
                    navButtons.push({{
                        label: buttonLabel,
                        id: sectionId
                    }});

                    const grid = document.createElement('div');
                    grid.className = 'jobs-grid';

                    catJobs.forEach(job => {{
                        const card = document.createElement('div');
                        card.className = 'job-card';
                        
                        const salaryBadge = job.salary
                            ? `<span class="salary-badge">💵 ${{escapeHtml(job.salary)}}</span>`
                            : `<a class="salary-ask" href="${{salarySearchUrl(job)}}" target="_blank" rel="noopener noreferrer" title="Search Google AI Mode for this role's salary">🔎 Ask AI about salary</a>`;
                        let fitBadge = '', fitChips = '', fitNote = '';
                        if (job.fit_score !== null && job.fit_score !== undefined) {{
                            const tier = job.fit_score >= 70 ? 'fit-high' : (job.fit_score >= 45 ? 'fit-mid' : 'fit-low');
                            fitBadge = `<span class="fit-badge ${{tier}}" title="${{escapeHtml(job.fit_note || '')}}">🎯 Fit ${{job.fit_score}}</span>`;
                            const chips = (text, cls, icon, tip) => (text || '').split('; ').filter(Boolean)
                                .map(f => `<span class="${{cls}}" title="${{tip}}">${{icon}} ${{escapeHtml(f)}}</span>`).join('');
                            fitChips = chips(job.fit_strengths, 'strength-badge', '✓', 'Where your resume matches')
                                + chips(job.fit_gaps, 'gap-badge', '△', "Soft gap: lowers the fit but doesn't rule you out")
                                + chips(job.fit_flags, 'flag-badge', '🚩', "Requirement your resume doesn't show");
                            if (fitChips) fitChips = `<div class="fit-chips">${{fitChips}}</div>`;
                            if (job.fit_note) fitNote = `<div class="fit-note">${{escapeHtml(job.fit_note)}}</div>`;
                        }}
                        const ageBadge = job.age ? `<span class="age-badge">📅 ${{escapeHtml(job.age)}}</span>` : '';
                        
                        let warningBadge = '';
                        if (job.similar_status) {{
                            const label = job.similar_status === 'applied' ? 'Applied' : (job.similar_status === 'skipped' ? 'Skipped' : 'Opened');
                            warningBadge = `<span class="warning-badge" title="You previously marked a similar role at this company as ${{label}}">⚠️ Similar ${{label}}</span>`;
                        }}
                        
                        card.innerHTML = `
                            <div>
                                <div class="card-header">
                                    <div class="company-name">${{escapeHtml(job.company)}}</div>
                                    <button class="close-btn" title="Dismiss Job Listing" onclick="hideJob('${{job.url}}', 'hide')">×</button>
                                </div>
                                <div class="job-title" title="${{escapeHtml(job.title)}}">${{escapeHtml(job.title)}}</div>
                                <div class="job-meta">
                                    <div class="meta-item">
                                        <svg class="meta-icon" viewBox="0 0 24 24"><path d="M12 2C8.13 2 5 5.13 5 9c0 5.25 7 13 7 13s7-7.75 7-13c0-3.87-3.13-7-7-7zm0 9.5c-1.38 0-2.5-1.12-2.5-2.5s1.12-2.5 2.5-2.5 2.5 1.12 2.5 2.5-1.12 2.5-2.5 2.5z"/></svg>
                                        <span>${{escapeHtml(job.location)}}</span>
                                    </div>
                                    <div class="badge-group">
                                        ${{fitBadge}}
                                        ${{salaryBadge}}
                                        ${{ageBadge}}
                                        ${{warningBadge}}
                                    </div>
                                    ${{fitChips}}
                                    ${{fitNote}}
                                </div>
                            </div>
                            <a href="${{applyHref(job)}}" target="_blank" rel="noopener noreferrer" class="apply-btn" onclick="hideJob('${{job.url}}', 'apply')" onauxclick="if(event.button === 1) hideJob('${{job.url}}', 'apply')">Apply Now</a>
                        `;
                        grid.appendChild(card);
                    }});

                    catDiv.appendChild(grid);
                    groupDiv.appendChild(catDiv);
                }});

                dashboardContent.appendChild(groupDiv);
            }});

            // Build Section Jump Navigation Buttons
            if (navButtons.length > 1) {{
                navBar.style.display = 'flex';
                navButtons.forEach(btn => {{
                    const button = document.createElement('button');
                    button.className = 'section-nav-btn';
                    button.textContent = btn.label;
                    
                    if (disabledSections.has(btn.id)) {{
                        button.style.background = 'rgba(239, 68, 68, 0.15)';
                        button.style.borderColor = 'rgba(239, 68, 68, 0.3)';
                        button.style.color = '#f87171';
                        button.style.textDecoration = 'line-through';
                    }}
                    
                    button.onclick = () => {{
                        toggleSection(btn.id);
                    }};
                    navLinks.appendChild(button);
                }});
            }} else {{
                navBar.style.display = 'none';
            }}
        }}

        function escapeHtml(str) {{
            if (!str) return '';
            return str.replace(/&/g, "&amp;")
                      .replace(/</g, "&lt;")
                      .replace(/>/g, "&gt;")
                      .replace(/"/g, "&quot;")
                      .replace(/'/g, "&#039;");
        }}

        // Where "Apply Now" goes: the employer's own posting when we found one;
        // otherwise LinkedIn jobs get a marker the JobTracker Chrome extension
        // uses to jump from the LinkedIn page to the company's application.
        function applyHref(job) {{
            if (job.apply_url) return job.apply_url;
            if (job.repository === 'linkedin') return job.url + '#jobtracker-apply';
            return job.url;
        }}

        // Google AI Mode search for a job's pay, the same query you'd type by hand:
        // "<company> <title> <first location> salary"
        function salarySearchUrl(job) {{
            const location = (job.location || '').split(' / ')[0];
            const query = `${{job.company}} ${{job.title}} ${{location}} salary`;
            return 'https://www.google.com/search?udm=50&q=' + encodeURIComponent(query);
        }}

        function filterAndSortJobs() {{
            const query = searchInput.value.toLowerCase().trim ? searchInput.value.toLowerCase().trim() : searchInput.value.toLowerCase();
            const sortBy = sortSelect.value;

            // 1. Filter by search query
            let filtered = jobs.filter(job => {{
                return (
                    job.company.toLowerCase().includes(query) ||
                    job.title.toLowerCase().includes(query) ||
                    job.location.toLowerCase().includes(query)
                );
            }});

            // 2. Separate/filter undefined salaries from sorted lists
            if (sortBy === 'salary-desc' || sortBy === 'salary-asc') {{
                filtered = filtered.filter(job => job.salary_value > 0);
            }} else if (sortBy === 'salary-undefined') {{
                filtered = filtered.filter(job => !(job.salary_value > 0));
            }}

            // 3. Sort
            if (sortBy === 'fit' || sortBy === 'fit-asc') {{
                // Unscored jobs go last either way
                const fit = j => (j.fit_score === null || j.fit_score === undefined) ? null : j.fit_score;
                const dir = sortBy === 'fit' ? -1 : 1;
                filtered.sort((a, b) => {{
                    if (fit(a) === null || fit(b) === null) return (fit(a) === null) - (fit(b) === null);
                    return dir * (fit(a) - fit(b));
                }});
            }} else if (sortBy === 'company') {{
                filtered.sort((a, b) => a.company.localeCompare(b.company));
            }} else if (sortBy === 'location') {{
                filtered.sort((a, b) => a.location.localeCompare(b.location));
            }} else if (sortBy === 'salary-desc') {{
                filtered.sort((a, b) => b.salary_value - a.salary_value);
            }} else if (sortBy === 'salary-asc') {{
                filtered.sort((a, b) => a.salary_value - b.salary_value);
            }}

            renderDashboard(filtered);
        }}

        function toggleSection(sectionId) {{
            if (disabledSections.has(sectionId)) {{
                disabledSections.delete(sectionId);
            }} else {{
                disabledSections.add(sectionId);
            }}
            filterAndSortJobs();
        }}

        searchInput.addEventListener('input', filterAndSortJobs);
        sortSelect.addEventListener('change', filterAndSortJobs);

        async function triggerFetch(source = 'all') {{
            const btn = document.getElementById('fetch-btn-' + source);
            const btnText = btn.querySelector('.fetch-btn-text');
            const allBtns = document.querySelectorAll('.fetch-btn');
            if (btn.classList.contains('loading')) return;

            btn.classList.add('loading');
            allBtns.forEach(b => b.disabled = true);
            btnText.innerText = 'Fetching latest listings...';

            const apiBase = (window.location.origin.includes('localhost') || window.location.origin.includes('127.0.0.1'))
                ? ''
                : 'http://127.0.0.1:5050';
            const apiUrl = apiBase + '/api/fetch?source=' + encodeURIComponent(source);

            try {{
                const response = await fetch(apiUrl, {{
                    method: 'POST',
                    headers: {{ 'Content-Type': 'application/json' }}
                }});

                if (response.status === 429) {{
                    showToast('⚠️ A fetch is already in progress. Please wait a moment.', 'error');
                    return;
                }}

                if (!response.ok) {{
                    throw new Error(`HTTP ${{response.status}}`);
                }}

                const result = await response.json();
                if (result.status === 'success' && result.data) {{
                    const d = result.data;
                    jobs = d.jobs;
                    // Sync any hidden/applied interactions from the server to ensure UI reflects current state
                    await syncInteractionsWithServer();
                    filterAndSortJobs();
                    showToast(`✅ Fetch complete! Found ${{d.brand_new_added}} brand new jobs (${{d.total_unvisited}} unvisited)`, 'success');
                }} else {{
                    showToast(`⚠️ Fetch error: ${{result.message || 'Unknown issue'}}`, 'error');
                }}
            }} catch (err) {{
                console.error('Fetch error:', err);
                showToast('⚠️ Local server not running! Run <code>python server.py</code> or <code>./setup_daemon.sh</code>.', 'error', 6000);
            }} finally {{
                btn.classList.remove('loading');
                allBtns.forEach(b => b.disabled = false);
                btnText.innerText = btn.dataset.label;
            }}
        }}

        // Asks the JobTracker Chrome extension to line up open job tabs by fit,
        // best right after this tab. Only the extension can move tabs safely.
        // Jobs currently shown on the board (after tab, search and dismiss filters)
        var shownJobs;  // var without a value: renderDashboard may already have set it

        function needsExtension(minVersion) {{
            const v = document.documentElement.dataset.jobtrackerExtension;
            if (v && parseFloat(v) >= minVersion) return false;
            showToast(`⚠️ Needs the JobTracker extension v${{minVersion}}: open <code>chrome://extensions</code>, click reload on JobTracker, then refresh this page.`, 'error', 8000);
            return true;
        }}

        // Opens every job shown on the board in background tabs, best fit first,
        // merged into your already-open job tabs; they then leave the board like
        // "Apply Now" (one Undo brings them all back). The extension saves them as
        // opened itself and tells every dashboard tab, so a reload mid-way loses nothing.
        function openRemainingJobs() {{
            if (needsExtension(3.12)) return;
            const list = [...(shownJobs || [])].sort((a, b) => (b.fit_score ?? -1) - (a.fit_score ?? -1));
            // With nothing left on the board this just lines up the job tabs already open
            if (list.length && !confirm(`Open ${{list.length}} jobs in new tabs? Each loads when you switch to it, and all job tabs get lined up by resume fit.`)) return;

            const btn = document.getElementById('open-jobs-btn');
            const label = document.getElementById('open-jobs-text');
            const before = label.textContent;
            btn.disabled = true;
            label.textContent = list.length ? `⏳ Opening ${{list.length}} jobs…` : '⏳ Lining up tabs…';
            const onDone = (event) => {{
                if (event.source !== window || event.data?.type !== 'jobtracker-open-and-arrange-done') return;
                window.removeEventListener('message', onDone);
                btn.disabled = false;
                label.textContent = before;
                const r = event.data.result;
                if (r.error) {{ showToast(`⚠️ Couldn't open jobs: ${{escapeHtml(r.error)}}`, 'error', 6000); return; }}
                if (!list.length) showToast(r.moved ? `✅ Lined up ${{r.moved}} job tabs, best fit first` : 'No scored job tabs are open.', 'success');
            }};
            window.addEventListener('message', onDone);
            window.postMessage({{
                type: 'jobtracker-open-and-arrange',
                jobs: list.map(j => ({{
                    url: applyHref(j), keys: [j.url, j.apply_url].filter(Boolean),
                    title: `${{j.company}} — ${{j.title}}`, fit: j.fit_score
                }}))
            }}, '*');
        }}

        // Sent by the extension to every dashboard tab once jobs are open and saved
        window.addEventListener('message', (event) => {{
            if (event.source !== window || event.data?.type !== 'jobtracker-jobs-opened') return;
            const r = event.data.result;
            const s = getLocalStorageSet('applied_locally');
            const urls = (r.urls || []).filter(u => !s.has(u));
            if (!urls.length) return;
            urls.forEach(u => s.add(u));
            saveLocalStorageSet('applied_locally', s);
            undoStack.push({{ action: 'apply', urls }});
            updateUndoState();
            filterAndSortJobs();
            const already = r.alreadyOpen ? ` (${{r.alreadyOpen}} were already open)` : '';
            const lined = r.arrangeError ? "; couldn't line up tabs, press the button again to arrange" : `; ${{r.moved}} job tabs lined up by fit`;
            showToast(`✅ Opened ${{r.opened}} jobs${{already}}${{lined}}`, 'success', 6000);
        }});

        // Live count of job tabs open in Chrome, pushed by the extension on every
        // tab change (Chrome's tab strip stops showing them past a point)
        function showTabCount(r) {{
            const badge = document.getElementById('tab-count-badge');
            if (!r || r.error) {{ badge.hidden = true; return; }}
            const pending = r.notLoaded ? ` · ${{r.notLoaded}} not loaded yet` : '';
            badge.textContent = `🗂️ ${{r.jobTabs}} job tab${{r.jobTabs === 1 ? '' : 's'}} open${{pending}}`;
            badge.hidden = false;
        }}
        window.addEventListener('message', (event) => {{
            if (event.source === window && event.data?.type === 'jobtracker-tab-count-done') showTabCount(event.data.result);
        }});
        if (document.documentElement.dataset.jobtrackerExtension) window.postMessage({{ type: 'jobtracker-tab-count' }}, '*');

        function showToast(message, type = 'info', duration = 4000) {{
            let toast = document.getElementById('toast-notification');
            if (!toast) {{
                toast = document.createElement('div');
                toast.id = 'toast-notification';
                toast.className = 'toast-notification';
                document.body.appendChild(toast);
            }}
            toast.className = `toast-notification ${{type}} show`;
            toast.innerHTML = message;

            clearTimeout(window._toastTimeout);
            window._toastTimeout = setTimeout(() => {{
                toast.classList.remove('show');
            }}, duration);
        }}

        async function syncInteractionsWithServer() {{
            const apiBase = (window.location.origin.includes('localhost') || window.location.origin.includes('127.0.0.1'))
                ? ''
                : 'http://127.0.0.1:5050';

            try {{
                // 0. The database decides: drop local marks for jobs it says are back on the
                //    board (undone elsewhere), so they aren't pushed back as applied/hidden
                const pre = await fetch(apiBase + '/api/interactions');
                if (pre.ok) {{
                    const state = await pre.json();
                    const back = new Set(state.new_urls || []);
                    if (back.size) {{
                        for (const key of ['hidden_urls', 'applied_locally']) {{
                            const s = getLocalStorageSet(key);
                            const before = s.size;
                            back.forEach(u => s.delete(u));
                            if (s.size !== before) saveLocalStorageSet(key, s);
                        }}
                        filterAndSortJobs();
                    }}
                }}

                // 1. Sync whatever we have in local storage to the database
                const localHidden = Array.from(getLocalStorageSet('hidden_urls'));
                const localApplied = Array.from(getLocalStorageSet('applied_locally'));

                if (localHidden.length > 0 || localApplied.length > 0) {{
                    await fetch(apiBase + '/api/sync_interactions', {{
                        method: 'POST',
                        headers: {{ 'Content-Type': 'application/json' }},
                        body: JSON.stringify({{ hidden_urls: localHidden, applied_locally: localApplied }})
                    }});
                }}

                // 2. Fetch all known interactions from the database to sync cross-origin
                const res = await fetch(apiBase + '/api/interactions');
                if (res.ok) {{
                    const data = await res.json();
                    if (data.status === 'ok') {{
                        const hSet = getLocalStorageSet('hidden_urls');
                        const aSet = getLocalStorageSet('applied_locally');
                        let changed = false;
                        (data.hidden_urls || []).forEach(u => {{
                            if (!hSet.has(u)) {{ hSet.add(u); changed = true; }}
                        }});
                        (data.applied_locally || []).forEach(u => {{
                            if (!aSet.has(u)) {{ aSet.add(u); changed = true; }}
                        }});
                        if (changed) {{
                            saveLocalStorageSet('hidden_urls', hSet);
                            saveLocalStorageSet('applied_locally', aSet);
                            filterAndSortJobs();
                        }}
                    }}
                }}
            }} catch (err) {{
                console.debug('Interactions sync not available:', err);
            }}
        }}

        // Initial render
        filterAndSortJobs();
        syncInteractionsWithServer();
    </script>
</body>
</html>
"""
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html_content)
        
    logger.info(f"Generated HTML Dashboard with {len(new_jobs)} jobs at: {output_path}")

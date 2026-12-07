import sys
import json
import time
import os
import threading
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import subprocess

# Ensure project root is in sys.path
BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

from jobs import run_fetch_pipeline
from tracker.database import get_tracked_jobs, update_jobs_status_bulk, update_job_status
from tracker.normalizer import normalize_url, tab_key, load_page_links, is_job_page, PAGE_LINKS_FILE
from tracker.answer_drafter import draft_answers, load_profile, resume_for_upload, save_answer, saved_answers

PORT = 5050
HOST = "127.0.0.1"

# Concurrency & state tracking
fetch_lock = threading.Lock()
is_fetching = False
last_fetch_info = {
    "timestamp": None,
    "brand_new_added": 0,
    "total_unvisited": 0,
    "status": "idle"
}

page_links_lock = threading.Lock()


class JobTrackerHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(BASE_DIR), **kwargs)

    def _send_cors_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Private-Network", "true")

    def do_OPTIONS(self):
        self.send_response(204)
        self._send_cors_headers()
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path in ("/", "/index.html"):
            self.path = "/new_jobs.html"
            return super().do_GET()

        if path == "/api/status":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self._send_cors_headers()
            self.end_headers()
            response_data = {
                "status": "ok",
                "is_fetching": is_fetching,
                "last_fetch": last_fetch_info
            }
            self.wfile.write(json.dumps(response_data).encode("utf-8"))
            return

        if path == "/api/interactions":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self._send_cors_headers()
            self.end_headers()
            tracked = get_tracked_jobs()
            hidden = [j["original_url"] for j in tracked.values() if j.get("status") == "skipped"]
            applied = [j["original_url"] for j in tracked.values() if j.get("status") == "applied"]
            # Jobs put back on the board (e.g. an undo done outside this browser)
            restored = [j["original_url"] for j in tracked.values() if j.get("status") == "new"]
            self.wfile.write(json.dumps({
                "status": "ok",
                "hidden_urls": hidden,
                "applied_locally": applied,
                "new_urls": restored
            }).encode("utf-8"))
            return

        if path == "/api/fetch":
            self.handle_fetch_request(parsed)
            return

        return super().do_GET()

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/fetch":
            self.handle_fetch_request(parsed)
            return

        if parsed.path == "/api/sync_interactions":
            content_len = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_len).decode("utf-8") if content_len > 0 else "{}"
            try:
                data = json.loads(body)
                hidden_urls = data.get("hidden_urls", [])
                applied_locally = data.get("applied_locally", [])
                
                if hidden_urls:
                    norm_hidden = [normalize_url(u) for u in hidden_urls]
                    update_jobs_status_bulk(norm_hidden, "skipped")
                if applied_locally:
                    norm_applied = [normalize_url(u) for u in applied_locally]
                    update_jobs_status_bulk(norm_applied, "applied")
                    
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self._send_cors_headers()
                self.end_headers()
                self.wfile.write(json.dumps({"status": "success", "synced": len(hidden_urls) + len(applied_locally)}).encode("utf-8"))
            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self._send_cors_headers()
                self.end_headers()
                self.wfile.write(json.dumps({"status": "error", "message": str(e)}).encode("utf-8"))
            return

        if parsed.path == "/api/normalize":
            # Lets the Chrome extension tell whether a job is already open in a tab
            content_len = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_len).decode("utf-8") if content_len > 0 else "{}"
            urls = json.loads(body).get("urls", [])
            # A tab that went on to the company's site (Apply on LinkedIn, a
            # redirect) maps back to its job, so the job isn't opened a second time
            links = load_page_links()
            normalized = {}
            for url in urls:
                try:
                    key = tab_key(url)
                    normalized[url] = links.get(key, key)
                except Exception:
                    normalized[url] = url
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self._send_cors_headers()
            self.end_headers()
            self.wfile.write(json.dumps({"normalized": normalized}).encode("utf-8"))
            return

        if parsed.path == "/api/tab_scores":
            # The Chrome extension sends the URLs of every open tab; we answer with the
            # resume-fit score of each one we know as a job, so it can line them up
            content_len = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_len).decode("utf-8") if content_len > 0 else "{}"
            urls = json.loads(body).get("urls", [])
            # (unscored jobs map to None: they still count as job tabs, but can't be ranked)
            by_url = {}
            for job in get_tracked_jobs().values():
                for link in (job["normalized_url"], job.get("original_url"), job.get("apply_url")):
                    if link:
                        by_url.setdefault(tab_key(link), job.get("fit_score"))
            links = load_page_links()
            scores = {}
            jobs = []
            for url in urls:
                if url.startswith("http") and "localhost" not in url and "127.0.0.1" not in url:
                    key = tab_key(url)
                    key = key if key in by_url else links.get(key)
                    if key in by_url:
                        jobs.append(url)
                        if by_url[key] is not None:
                            scores[url] = by_url[key]
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self._send_cors_headers()
            self.end_headers()
            self.wfile.write(json.dumps({"scores": scores, "jobs": jobs}).encode("utf-8"))
            return

        if parsed.path == "/api/link_page":
            # A job tab went on to a page JobTracker doesn't know (LinkedIn's Apply leads
            # to the company's site); from now on that page counts as the same job
            content_len = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_len).decode("utf-8") if content_len > 0 else "{}"
            data = json.loads(body)
            with page_links_lock:
                if is_job_page(data.get("url", "")):
                    links = load_page_links()
                    job = tab_key(data.get("job_url", ""))
                    links[tab_key(data.get("url", ""))] = links.get(job, job)
                    PAGE_LINKS_FILE.write_text(json.dumps(links, indent=1))
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self._send_cors_headers()
            self.end_headers()
            self.wfile.write(b"{}")
            return

        if parsed.path == "/api/draft_answers":
            # The Chrome extension's answer panel sends an application page's
            # open-ended questions; we answer with drafts in the candidate's voice
            content_len = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_len).decode("utf-8") if content_len > 0 else "{}"
            try:
                data = json.loads(body)
                result = draft_answers(
                    data.get("urls", []), data.get("title", ""), data.get("page_text", ""), data.get("questions", [])
                )
            except Exception as e:
                result = {"error": str(e)}
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self._send_cors_headers()
            self.end_headers()
            self.wfile.write(json.dumps(result).encode("utf-8"))
            return

        if parsed.path in ("/api/profile", "/api/resume"):
            # The answer panel's "Fill rest": your standard answers and newest resume
            result = load_profile() if parsed.path == "/api/profile" else resume_for_upload()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self._send_cors_headers()
            self.end_headers()
            self.wfile.write(json.dumps(result).encode("utf-8"))
            return

        if parsed.path == "/api/saved_answers":
            # The answer panel opening: answers you approved for these questions at this
            # company before (another of its postings), shown without drafting
            content_len = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_len).decode("utf-8") if content_len > 0 else "{}"
            try:
                data = json.loads(body)
                result = {"answers": saved_answers(data.get("urls", []), data.get("questions", []))}
            except Exception as e:
                result = {"error": str(e)}
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self._send_cors_headers()
            self.end_headers()
            self.wfile.write(json.dumps(result).encode("utf-8"))
            return

        if parsed.path == "/api/save_answer":
            # An answer you filled in or copied from the panel, remembered for similar questions
            content_len = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_len).decode("utf-8") if content_len > 0 else "{}"
            try:
                data = json.loads(body)
                result = save_answer(data.get("urls", []), data.get("question", ""), data.get("note", ""), data.get("answer", ""))
            except Exception as e:
                result = {"error": str(e)}
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self._send_cors_headers()
            self.end_headers()
            self.wfile.write(json.dumps(result).encode("utf-8"))
            return

        if parsed.path == "/api/interact":
            content_len = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_len).decode("utf-8") if content_len > 0 else "{}"
            try:
                data = json.loads(body)
                url = data.get("url")
                action = data.get("action")
                if url and action:
                    norm_url = normalize_url(url)
                    if action == "apply":
                        update_job_status(norm_url, "applied")
                    elif action == "hide":
                        update_job_status(norm_url, "skipped")
                    elif action == "undo":
                        update_job_status(norm_url, "new")
                        
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self._send_cors_headers()
                self.end_headers()
                self.wfile.write(json.dumps({"status": "success"}).encode("utf-8"))
            except Exception as e:
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self._send_cors_headers()
                self.end_headers()
                self.wfile.write(json.dumps({"status": "error", "message": str(e)}).encode("utf-8"))
            return

        self.send_response(404)
        self._send_cors_headers()
        self.end_headers()

    def handle_fetch_request(self, parsed):
        global is_fetching, last_fetch_info

        query_params = parse_qs(parsed.query)
        force_refresh = query_params.get("refresh", ["false"])[0].lower() in ("true", "1", "yes")
        source = query_params.get("source", ["all"])[0].lower()
        if source not in ("all", "github", "linkedin", "boards"):
            source = "all"

        # Non-blocking lock check
        if not fetch_lock.acquire(blocking=False):
            self.send_response(429)
            self.send_header("Content-Type", "application/json")
            self._send_cors_headers()
            self.end_headers()
            self.wfile.write(json.dumps({
                "status": "busy",
                "message": "A fetch is already in progress. Please wait."
            }).encode("utf-8"))
            return

        try:
            is_fetching = True
            last_fetch_info["status"] = "running"
            
            # Execute pipeline
            result = run_fetch_pipeline(force_refresh=force_refresh, print_output=True, source_filter=source)
            
            last_fetch_info = {
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                "brand_new_added": result["brand_new_added"],
                "total_unvisited": result["total_unvisited"],
                "status": "success"
            }

            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self._send_cors_headers()
            self.end_headers()
            self.wfile.write(json.dumps({
                "status": "success",
                "data": result
            }).encode("utf-8"))

        except Exception as e:
            last_fetch_info["status"] = "error"
            self.send_response(500)
            self.send_header("Content-Type", "application/json")
            self._send_cors_headers()
            self.end_headers()
            self.wfile.write(json.dumps({
                "status": "error",
                "message": str(e)
            }).encode("utf-8"))

        finally:
            is_fetching = False
            fetch_lock.release()

def install_launchd_service():
    """Configures macOS launchd to run the server in the background automatically on login."""
    plist_dir = Path(os.path.expanduser("~/Library/LaunchAgents"))
    plist_dir.mkdir(parents=True, exist_ok=True)
    plist_path = plist_dir / "com.jobtracker.server.plist"

    python_bin = sys.executable
    server_script = str(BASE_DIR / "server.py")
    log_out = str(BASE_DIR / "logs" / "server_stdout.log")
    log_err = str(BASE_DIR / "logs" / "server_stderr.log")

    plist_content = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.jobtracker.server</string>
    <key>ProgramArguments</key>
    <array>
        <string>{python_bin}</string>
        <string>{server_script}</string>
    </array>
    <key>WorkingDirectory</key>
    <string>{str(BASE_DIR)}</string>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
    <key>StandardOutPath</key>
    <string>{log_out}</string>
    <key>StandardErrorPath</key>
    <string>{log_err}</string>
</dict>
</plist>
"""
    with open(plist_path, "w", encoding="utf-8") as f:
        f.write(plist_content)

    print(f"Created launchd agent configuration at:\n  {plist_path}")
    try:
        subprocess.run(["launchctl", "unload", str(plist_path)], stderr=subprocess.DEVNULL)
        subprocess.run(["launchctl", "load", "-w", str(plist_path)], check=True)
        print("Successfully loaded background service! Server is now active on port 5050.")
    except Exception as e:
        print(f"Warning: Could not load service automatically: {e}")
        print(f"Run manually: launchctl load -w {plist_path}")

def uninstall_launchd_service():
    plist_path = Path(os.path.expanduser("~/Library/LaunchAgents/com.jobtracker.server.plist"))
    if plist_path.exists():
        try:
            subprocess.run(["launchctl", "unload", str(plist_path)], stderr=subprocess.DEVNULL)
        except Exception:
            pass
        plist_path.unlink()
        print("Background service uninstalled successfully.")
    else:
        print("No background service plist found.")

if __name__ == "__main__":
    if "--install-service" in sys.argv:
        install_launchd_service()
        sys.exit(0)
    elif "--uninstall-service" in sys.argv:
        uninstall_launchd_service()
        sys.exit(0)

    ThreadingHTTPServer.allow_reuse_address = True
    server = ThreadingHTTPServer((HOST, PORT), JobTrackerHandler)
    print(f"\n==========================================")
    print(f"🚀 JobTracker Server running on http://{HOST}:{PORT}")
    print(f"👉 Dashboard: http://{HOST}:{PORT}/new_jobs.html")
    print(f"👉 API Endpoint: http://{HOST}:{PORT}/api/fetch")
    print(f"Press Ctrl+C to stop.")
    print(f"==========================================\n")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping server...")
        server.server_close()

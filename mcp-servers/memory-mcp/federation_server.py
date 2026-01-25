#!/usr/bin/env python3
"""
Federation Server for Memory MCP
A simple HTTP REST server that serves memory queries to federated peers.
"""

import argparse
import json
import os
import sqlite3
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from pathlib import Path


# Configuration
DEFAULT_PORT = 9876
DEFAULT_DB_PATH = Path(__file__).parent / ".cache" / "memory.db"
DEFAULT_CONFIG_PATH = Path.home() / ".claude" / "federation.json"


def load_config(config_path: Path) -> dict:
    """Load federation config."""
    if not config_path.exists():
        return {}
    with open(config_path) as f:
        return json.load(f)


def get_sharing_policy(config: dict, category: str) -> str:
    """Get sharing policy for a category."""
    sharing = config.get("sharing", {})
    default = sharing.get("default", "private")
    categories = sharing.get("categories", {})
    return categories.get(category, default)


class MemoryHandler(BaseHTTPRequestHandler):
    """HTTP request handler for memory queries."""

    def __init__(self, *args, db_path: Path, config: dict, **kwargs):
        self.db_path = db_path
        self.config = config
        super().__init__(*args, **kwargs)

    def log_message(self, format, *args):
        """Custom logging."""
        print(f"[Federation] {args[0]}")

    def send_json(self, data: dict, status: int = 200):
        """Send JSON response."""
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())

    def send_error_json(self, message: str, status: int = 400):
        """Send JSON error response."""
        self.send_json({"error": message}, status)

    def do_GET(self):
        """Handle GET requests."""
        parsed = urlparse(self.path)
        path = parsed.path
        params = parse_qs(parsed.query)

        if path == "/v1/health":
            self.handle_health()
        elif path == "/v1/memory/search":
            self.handle_search(params)
        elif path == "/v1/memory/categories":
            self.handle_categories()
        elif path.startswith("/v1/memory/entry/"):
            parts = path.split("/")
            if len(parts) >= 6:
                category = parts[4]
                key = "/".join(parts[5:])
                self.handle_entry(category, key)
            else:
                self.send_error_json("Invalid entry path", 400)
        else:
            self.send_error_json("Not found", 404)

    def handle_health(self):
        """Health check endpoint."""
        self.send_json({
            "status": "healthy",
            "federation": "enabled" if self.config.get("enabled") else "disabled"
        })

    def handle_search(self, params: dict):
        """Search memories."""
        query = params.get("q", [""])[0]
        categories = params.get("categories", [""])[0].split(",") if params.get("categories") else []
        limit = int(params.get("limit", [10])[0])

        if not query:
            self.send_error_json("Query parameter 'q' is required")
            return

        # Cap limit
        limit = min(limit, 50)

        # Connect to database
        if not self.db_path.exists():
            self.send_error_json("Memory database not initialized", 500)
            return

        conn = sqlite3.connect(str(self.db_path))
        cursor = conn.cursor()

        results = []
        try:
            # Check if FTS available
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='memories_fts'")
            has_fts = cursor.fetchone() is not None

            if has_fts:
                sql = """
                    SELECT m.category, m.key, m.value, bm25(memories_fts) as rank
                    FROM memories_fts f
                    JOIN memories m ON f.rowid = m.id
                    WHERE memories_fts MATCH ?
                """
                sql_params = [query]

                if categories:
                    # Filter to shared categories only
                    shared_categories = [c for c in categories if get_sharing_policy(self.config, c) == "shared"]
                    if shared_categories:
                        placeholders = ",".join("?" * len(shared_categories))
                        sql += f" AND m.category IN ({placeholders})"
                        sql_params.extend(shared_categories)
                    else:
                        # No shared categories requested
                        self.send_json({"results": [], "message": "No shared categories in request"})
                        return
                else:
                    # Only return shared categories
                    sharing = self.config.get("sharing", {})
                    cat_policies = sharing.get("categories", {})
                    shared_categories = [cat for cat, policy in cat_policies.items() if policy == "shared"]
                    if shared_categories:
                        placeholders = ",".join("?" * len(shared_categories))
                        sql += f" AND m.category IN ({placeholders})"
                        sql_params.extend(shared_categories)
                    else:
                        self.send_json({"results": [], "message": "No categories configured for sharing"})
                        return

                sql += " ORDER BY rank LIMIT ?"
                sql_params.append(limit)

                cursor.execute(sql, sql_params)
            else:
                # Fallback to LIKE
                sql = """
                    SELECT category, key, value, 0 as rank
                    FROM memories
                    WHERE (key LIKE ? OR value LIKE ?)
                """
                like_query = f"%{query}%"
                sql_params = [like_query, like_query]

                # Filter to shared categories
                sharing = self.config.get("sharing", {})
                cat_policies = sharing.get("categories", {})
                shared_categories = [cat for cat, policy in cat_policies.items() if policy == "shared"]

                if shared_categories:
                    placeholders = ",".join("?" * len(shared_categories))
                    sql += f" AND category IN ({placeholders})"
                    sql_params.extend(shared_categories)
                else:
                    self.send_json({"results": [], "message": "No categories configured for sharing"})
                    return

                sql += " ORDER BY updated_at DESC LIMIT ?"
                sql_params.append(limit)

                cursor.execute(sql, sql_params)

            for row in cursor.fetchall():
                category, key, value, rank = row
                # Skip entries marked as private
                if "<!-- private -->" in value:
                    continue
                results.append({
                    "category": category,
                    "key": key,
                    "value": value[:500],  # Truncate for API
                    "rank": rank
                })

        except sqlite3.OperationalError as e:
            self.send_error_json(f"Database error: {e}", 500)
            return
        finally:
            conn.close()

        self.send_json({"results": results, "total": len(results)})

    def handle_categories(self):
        """List shared categories."""
        sharing = self.config.get("sharing", {})
        cat_policies = sharing.get("categories", {})
        shared = [cat for cat, policy in cat_policies.items() if policy == "shared"]
        self.send_json({"categories": shared})

    def handle_entry(self, category: str, key: str):
        """Get a specific entry."""
        # Check if category is shared
        if get_sharing_policy(self.config, category) != "shared":
            self.send_error_json("Category not shared", 403)
            return

        if not self.db_path.exists():
            self.send_error_json("Memory database not initialized", 500)
            return

        conn = sqlite3.connect(str(self.db_path))
        cursor = conn.cursor()

        try:
            cursor.execute(
                "SELECT value FROM memories WHERE category = ? AND key = ?",
                (category, key)
            )
            row = cursor.fetchone()

            if row:
                value = row[0]
                if "<!-- private -->" in value:
                    self.send_error_json("Entry is private", 403)
                else:
                    self.send_json({"category": category, "key": key, "value": value})
            else:
                self.send_error_json("Entry not found", 404)

        finally:
            conn.close()


def make_handler(db_path: Path, config: dict):
    """Create handler class with config."""
    def handler(*args, **kwargs):
        return MemoryHandler(*args, db_path=db_path, config=config, **kwargs)
    return handler


def main():
    parser = argparse.ArgumentParser(description="Memory Federation Server")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="Port to listen on")
    parser.add_argument("--db", type=str, default=str(DEFAULT_DB_PATH), help="SQLite database path")
    parser.add_argument("--config", type=str, default=str(DEFAULT_CONFIG_PATH), help="Federation config path")
    args = parser.parse_args()

    db_path = Path(args.db)
    config_path = Path(args.config)

    # Load config
    config = load_config(config_path)

    if not config.get("enabled"):
        print("Warning: Federation is disabled in config")
        print("Set 'enabled: true' in federation.json to enable")

    # Check database
    if not db_path.exists():
        print(f"Warning: Database not found at {db_path}")
        print("Run memory_sync.sh to create the database first")

    # Create server
    handler = make_handler(db_path, config)
    server = HTTPServer(("0.0.0.0", args.port), handler)

    print(f"Memory Federation Server starting on port {args.port}")
    print(f"Database: {db_path}")
    print(f"Config: {config_path}")
    print()
    print("Endpoints:")
    print(f"  GET http://localhost:{args.port}/v1/health")
    print(f"  GET http://localhost:{args.port}/v1/memory/search?q=<query>")
    print(f"  GET http://localhost:{args.port}/v1/memory/categories")
    print(f"  GET http://localhost:{args.port}/v1/memory/entry/<category>/<key>")
    print()
    print("Press Ctrl+C to stop")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down...")
        server.shutdown()


if __name__ == "__main__":
    main()

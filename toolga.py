"""Export and update tasks on the Homelab52 Taiga instance."""

import argparse
import json
import os
from pathlib import Path
import sys

from dotenv import dotenv_values
from taiga import TaigaAPI
from taiga.exceptions import TaigaRestException


TAIGA_URL = "https://taiga.homelab52.ru"


def connect(env_file=".env"):
    """Return an authenticated python-taiga client."""
    config = dotenv_values(env_file, interpolate=False)
    email = os.getenv("TAIGA_EMAIL", config.get("TAIGA_EMAIL"))
    password = os.getenv("TAIGA_PASSWORD", config.get("TAIGA_PASSWORD"))
    if not email or not password:
        raise ValueError(f"Set TAIGA_EMAIL and TAIGA_PASSWORD in {env_file} or the environment.")

    api = TaigaAPI(host=TAIGA_URL)
    try:
        api.auth(username=email, password=password)
    except TaigaRestException as exc:
        raise ValueError(f"Taiga login failed (HTTP {exc.status_code}).") from None
    return api


def export_tasks(api):
    """Return full JSON records for every task visible to the account."""
    return [
        api.raw_request.get(f"tasks/{task.id}").json()
        for task in api.tasks.list()
    ]


def update_task(api, task_id, changes, *, version=None):
    """Patch one task and return the updated record."""
    if type(task_id) is not int or task_id <= 0:
        raise ValueError("A task ID must be a positive integer.")
    if not isinstance(changes, dict) or not changes or changes.keys() & {"id", "version"}:
        raise ValueError("Changes must be a nonempty object with editable task fields.")
    if version is not None and (type(version) is not int or version < 1):
        raise ValueError("A task version must be a positive integer.")
    endpoint = f"tasks/{task_id}"
    if version is None:
        version = api.raw_request.get(endpoint).json()["version"]
    return api.raw_request.patch(endpoint, payload={**changes, "version": version}).json()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env-file", type=Path, default=Path(".env"))
    commands = parser.add_subparsers(dest="command", required=True)
    export = commands.add_parser("export", help="Export all visible tasks as JSON.")
    export.add_argument("-o", "--output", type=Path, help="Output file (defaults to stdout).")
    apply = commands.add_parser("apply", help="Apply one or more task edits from JSON.")
    apply.add_argument("file", type=Path)
    args = parser.parse_args(argv)

    try:
        if args.command == "export":
            result = json.dumps(export_tasks(connect(args.env_file)), ensure_ascii=False, indent=2)
            if args.output is None:
                print(result)
            else:
                args.output.write_text(result + "\n", encoding="utf-8")
            return 0

        edits = json.loads(args.file.read_text(encoding="utf-8"))
        if isinstance(edits, dict):
            edits = [edits]
        if not isinstance(edits, list) or not all(
            isinstance(edit, dict)
            and {"id", "changes"} <= edit.keys() <= {"id", "version", "changes"}
            for edit in edits
        ):
            raise ValueError("Provide a JSON object or array of objects with id, changes, and optional version.")

        api = connect(args.env_file)
        for edit in edits:
            updated = update_task(api, edit["id"], edit["changes"], version=edit.get("version"))
            print(json.dumps({"id": updated["id"], "version": updated["version"]}), flush=True)
    except TaigaRestException as exc:
        print(f"Taiga {exc.method} {exc.uri} failed ({exc.status_code}): {exc}", file=sys.stderr)
        return 1
    except (OSError, ValueError) as exc:
        print(exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

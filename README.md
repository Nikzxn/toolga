# Toolga

Toolga exports and edits tasks on `https://taiga.homelab52.ru`. It uses
`python-taiga` for the API and `python-dotenv` for credentials.

## Set up

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

Set `TAIGA_EMAIL` and `TAIGA_PASSWORD` in `.env`. You can also set them in the
environment or pass `--env-file PATH` before the command to use a different file.

## Export

```sh
python -m toolga export -o tasks.json
```

The JSON array contains full task records, including descriptions, across every
project where your account can view tasks. Each record includes its API `id`,
project-local `ref`, and `version`. Omit `-o` to print the JSON to stdout.

## Edit

Create `edits.json` using task IDs and versions from the export. Put the fields
you want to change in `changes`. For example:

```json
[
  {"id": 123, "version": 4, "changes": {"subject": "New title"}},
  {"id": 456, "version": 2, "changes": {"description": "Revised details", "assigned_to": null}}
]
```

```sh
python -m toolga apply edits.json
```

A single edit object also works. Use the export's `version` to let Taiga
detect conflicting edits. If you omit it, Toolga fetches the latest version
before updating. Edits are applied in order. The command prints each successful
task ID and its new version, and stops on the first error.

## Use from Python

```python
from toolga import connect, export_tasks, update_task

api = connect()
tasks = export_tasks(api)
task = tasks[0]
updated = update_task(api, task["id"], {"subject": "New title"}, version=task["version"])
```

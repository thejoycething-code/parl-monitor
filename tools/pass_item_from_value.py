#!/usr/bin/env python3
"""Put one secret from a file on this machine into Proton Pass, never printing it
(22 November 2026, the Mini's secrets move to Pass: tools/mini_secrets.sh).

It makes a custom item shaped like the laptop's (section "Details", one hidden
field named "secret"), so the reference is pass://<vault>/<title>/secret. The
value is read here, built into pass-cli's template JSON in memory, and piped to
`pass-cli item create custom --from-template -`. Nothing is written to disk and
the value is never printed; --dry-run reports only its length.

    # a NAME=value line of a shell file (~/runner/env)
    python3 tools/pass_item_from_value.py --title "Hungary W-API token – Parl Monitor" \\
        --env-file ~/runner/env --name HU_WAPI_TOKEN
    # a key of a YAML file
    ... --yaml-file config/secrets.yaml --key slack_bot_token
    # a whole file (a JSON key is stored compact, on one line)
    ... --file config/google-service-account.json --json

Needs a write-capable pass-cli session (Chris's own `pass-cli login`), not the
runner's read-only PAT. Refuses if an item of that title is already in the vault.
"""

import argparse
import json
import os
import subprocess
import sys


def value_from_env_file(path, name):
    """The value the shell would give NAME after sourcing the file."""
    script = 'set -a; . "$1" >/dev/null 2>&1; printf %s "${!2-}"'
    out = subprocess.run(["/bin/bash", "-c", script, "x", path, name],
                         env={"PATH": "/usr/bin:/bin", "HOME": os.path.expanduser("~")},
                         capture_output=True)
    return out.stdout.decode("utf-8")


def value_from_yaml(path, key):
    import yaml
    with open(path, encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    got = data.get(key)
    return "" if got is None else str(got)


def value_from_file(path, compact_json):
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    if compact_json:
        return json.dumps(json.loads(text), separators=(",", ":"))
    return text.rstrip("\n")


def template(title, value, note):
    return {"title": title, "note": note,
            "sections": [{"section_name": "Details",
                          "fields": [{"field_name": "secret", "field_type": "hidden", "value": value}]}]}


def existing_titles(vault, run=subprocess.run):
    out = run(["pass-cli", "item", "list", vault, "--filter-state", "active", "--output", "json"],
              capture_output=True)
    if out.returncode:
        raise SystemExit("pass-cli item list failed: is pass-cli logged in?")
    data = json.loads(out.stdout.decode("utf-8") or "[]")
    items = data if isinstance(data, list) else data.get("items", [])
    titles = set()
    for item in items:
        content = item.get("content", item)
        titles.add(content.get("title") or item.get("title"))
    return titles


def main(argv=None, run=subprocess.run):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--title", required=True)
    p.add_argument("--vault", default="CitizenGO")
    p.add_argument("--note", default="Parl Monitor Mac Mini runner (tools/mini_secrets.sh)")
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--env-file")
    src.add_argument("--yaml-file")
    src.add_argument("--file")
    p.add_argument("--name", help="with --env-file: the variable")
    p.add_argument("--key", help="with --yaml-file: the key")
    p.add_argument("--json", action="store_true", help="with --file: store the JSON compact")
    p.add_argument("--dry-run", action="store_true")
    args = p.parse_args(argv)

    if args.env_file:
        if not args.name:
            p.error("--env-file needs --name")
        value = value_from_env_file(os.path.expanduser(args.env_file), args.name)
        where = "{0} in {1}".format(args.name, args.env_file)
    elif args.yaml_file:
        if not args.key:
            p.error("--yaml-file needs --key")
        value = value_from_yaml(os.path.expanduser(args.yaml_file), args.key)
        where = "{0} in {1}".format(args.key, args.yaml_file)
    else:
        value = value_from_file(os.path.expanduser(args.file), args.json)
        where = args.file
    if not value.strip():
        print("no value for {0}: nothing created".format(where), file=sys.stderr)
        return 1
    if args.dry_run:
        print("would create '{0}' in {1} from {2} ({3} characters)".format(
            args.title, args.vault, where, len(value)))
        return 0
    if args.title in existing_titles(args.vault, run=run):
        print("'{0}' is already in {1}: nothing created".format(args.title, args.vault), file=sys.stderr)
        return 1
    body = json.dumps(template(args.title, value, args.note)).encode("utf-8")
    out = run(["pass-cli", "item", "create", "custom", "--vault-name", args.vault, "--from-template", "-"],
              input=body, capture_output=True)
    del body, value
    if out.returncode:
        print("pass-cli item create failed for '{0}' (exit {1})".format(args.title, out.returncode),
              file=sys.stderr)
        return 1
    print("created '{0}' in {1} from {2}".format(args.title, args.vault, where))
    return 0


if __name__ == "__main__":
    sys.exit(main())

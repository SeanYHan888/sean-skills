#!/usr/bin/env python3
"""Preview one native Slurm launch bundle offline. Only controller.py may submit."""
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON field")
        result[key] = value
    return result


def load(path):
    data = path.read_bytes()
    bundle = json.loads(data, object_pairs_hook=unique)
    require(isinstance(bundle, dict) and set(bundle) == {"attempt", "host", "cwd", "nodes"},
            "expected attempt, host, cwd and nodes")
    for key in ("attempt", "host"):
        require(isinstance(bundle[key], str) and re.fullmatch(r"[\w][\w.-]{0,126}", bundle[key], re.ASCII),
                "invalid attempt or SSH alias")
    require(isinstance(bundle["cwd"], str) and re.fullmatch(r"/[\w./-]+", bundle["cwd"]),
            "expected absolute working directory")
    nodes = bundle["nodes"]
    require(isinstance(nodes, list) and nodes, "empty graph")
    seen = set()
    for node in nodes:
        require(isinstance(node, dict) and set(node) == {"name", "when", "parents", "script"},
                "expected name, when, parents and script")
        key, parents, when, script = (node[k] for k in ("name", "parents", "when", "script"))
        require(isinstance(key, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}", key)
                and key not in seen, "invalid or duplicate node")
        require(isinstance(parents, list) and all(isinstance(p, str) and p in seen for p in parents)
                and len(set(parents)) == len(parents), "parents must be unique earlier nodes")
        require(when in ("afterok", "afterany", "afternotok") if parents else when is None,
                "invalid dependency condition")
        require(isinstance(script, str) and script.startswith("#!") and "\0" not in script,
                "expected inline batch script")
        # The graph owns dependencies, output format and job identity.
        for line in script.splitlines():
            if line.lstrip().startswith(("#SBATCH", "#SLURM", "#PBS", "#BSUB")):
                require(re.fullmatch(r"#SBATCH --(account|partition|time|nodes|ntasks|cpus-per-task|"
                                     r"mem|gres|gpus|output|error|qos|job-name|constraint)=[^\s\\]+", line),
                        "unsupported batch directive, use the project adapter")
        seen.add(key)
    return bundle, hashlib.sha256(data).hexdigest()


def arguments(bundle, node, ids):
    args = ["sbatch", "--parsable", "--no-requeue", "--chdir=" + bundle["cwd"]]
    if node["parents"]:
        dep = ":".join([node["when"]] + [ids[p] for p in node["parents"]])
        args += ["--dependency=" + dep, "--kill-on-invalid-dep=yes"]
    return args


def preview(path):
    bundle, digest = load(path)
    ids = {n["name"]: "<" + n["name"] + ">" for n in bundle["nodes"]}
    return dict(sha256=digest, host=bundle["host"], commands={
        n["name"]: arguments(bundle, n, ids) for n in bundle["nodes"]})


def submit(path, approved, folder, fd):
    bundle, digest = load(path)
    require(approved == digest, "bundle differs from approval")
    destination = folder / ("attempt-" + bundle["attempt"])
    destination.mkdir(mode=0o700, exist_ok=False)
    ids = {}
    cluster = None
    for node in bundle["nodes"]:
        key = node["name"]
        args = arguments(bundle, node, ids)
        with (destination / (key + ".claim")).open("x") as claim:
            print(json.dumps(dict(sha256=digest, argv=args, host=bundle["host"])), file=claim, flush=True)
            os.fsync(claim.fileno())
        # One invocation per node. A partial submission is never replayed.
        command = ["ssh", "-T", "-oBatchMode=yes", bundle["host"],
                   "TZ=UTC " + " ".join(map(shlex.quote, args))]
        result = subprocess.run(command, input=node["script"].encode(), stdout=subprocess.PIPE,
                                check=True, timeout=60, pass_fds=(fd,))
        reply = result.stdout.decode().strip()
        match = re.fullmatch(r"([1-9][0-9]*)(?:;([A-Za-z0-9_.-]+))?", reply)
        require(match and match[1] not in ids.values(), "uncertain job ID, reconcile with Slurm")
        with (destination / (key + ".receipt")).open("x") as receipt:
            print(reply, file=receipt, flush=True)
            os.fsync(receipt.fileno())
        if ids:
            require(cluster == match[2], "cluster changed, reconcile with Slurm")
        cluster = match[2]
        ids[key] = match[1]
        print(key, reply, flush=True)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: slurm_dag.py BUNDLE.json (offline preview only)")
    try:
        print(json.dumps(preview(Path(sys.argv[1])), indent=2))
    except (OSError, ValueError) as error:
        sys.exit(f"invalid bundle: {error}")

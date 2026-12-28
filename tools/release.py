"""Verify both releases, or publish an annotated local tag without overwrites."""

import argparse
import hashlib
import json
import re
import subprocess
import tempfile
import zipfile
from pathlib import Path


def run(*args):
    return subprocess.check_output(args, encoding="utf8").strip()


def check(ok, message):
    if not ok:
        raise ValueError(message)


def release(a):
    tag = a.tag
    check(re.fullmatch(r"v\d+\.\d+\.\d+(-rc\.\d+)?", tag), "invalid tag")
    rc = "-rc." in tag
    version = tag[1:].replace("-rc.", "rc")
    filename = f"memo_field-{version}-py3-none-any.whl"
    ref = "refs/tags/" + tag
    main = "refs/heads/main"
    commit = run("git", "rev-parse", ref + "^{commit}")
    obj = run("git", "rev-parse", ref + "^{tag}")
    head = run("git", "rev-parse", main)
    run("git", "merge-base", "--is-ancestor", commit, head)
    if a.publish:
        check(a.notes and a.title and a.wheel and a.wheel.name == filename, filename)
        expected = (
            a.title,
            a.notes.read_text(encoding="utf8").strip(),
            hashlib.sha256(a.wheel.read_bytes()).hexdigest(),
        )
        with zipfile.ZipFile(a.wheel) as z:
            files = run(
                "git", "ls-tree", "-r", "--name-only", commit, "memo_field"
            ).splitlines()
            check(
                {n for n in z.namelist() if n.endswith(".py")}
                == {n for n in files if n.endswith(".py")},
                "package contents differ",
            )
            for n in files:
                if n.endswith(".py"):
                    check(
                        z.read(n).replace(b"\r\n", b"\n")
                        == subprocess.check_output(
                            ["git", "show", commit + ":" + n]
                        ).replace(b"\r\n", b"\n"),
                        n,
                    )
    else:
        expected = None

    for gh, remote, repo in [
        (False, "origin", "qq_37917228/memo-field"),
        (True, "github", "jimowo/agent-memory"),
    ]:
        git = ["git"] + (
            [
                "-c",
                "credential.helper=",
                "-c",
                "credential.helper=!gh auth git-credential",
            ]
            if gh
            else []
        )
        host = "github.com" if gh else "gitcode.com"
        check(
            run("git", "remote", "get-url", "--push", remote).removesuffix(".git")
            == f"https://{host}/{repo}",
            remote,
        )
        if a.publish:
            run(*git, "push", remote, main, ref)
        refs = {
            k: v
            for v, k in (
                line.split()
                for line in run(
                    *git, "ls-remote", remote, main, ref, ref + "^{}"
                ).splitlines()
            )
        }
        check(refs == {main: head, ref: obj, ref + "^{}": commit}, str(refs))
        cli = ["gh"] if gh else ["gitcode", "--no-interactive"]

        def action(cmd, *args, cli=cli, repo=repo):
            return run(*cli, "release", cmd, tag, *args, "-R", repo)

        def view(gh=gh, repo=repo, action=action):
            return json.loads(
                run("gh", "api", f"repos/{repo}/releases/tags/{tag}")
                if gh
                else action("view", "--json")
            )

        try:
            data = view()
        except subprocess.CalledProcessError:
            if not a.publish:
                raise
            action(
                "create",
                "--target",
                "main" if gh else commit,
                "--title",
                a.title,
                "--notes-file",
                a.notes,
                *(["--verify-tag"] if gh else ["--json"]),
                *(["--prerelease"] if rc else []),
            )
            data = view()
        check(
            data["tag_name"] == tag and not data["draft"] and data["prerelease"] == rc,
            "release status",
        )
        meta = (data["name"], data["body"].replace("\r\n", "\n").strip())
        check(not expected or expected[:2] == meta, "title or notes mismatch")
        if a.publish and filename not in [x["name"] for x in data["assets"]]:
            action("upload", a.wheel)
        with tempfile.TemporaryDirectory() as folder:
            action(
                "download",
                *(
                    ["-p", filename, "-D", folder]
                    if gh
                    else [filename, "--output", folder + "/"]
                ),
            )
            sha = hashlib.sha256((Path(folder) / filename).read_bytes()).hexdigest()
        actual = (*meta, sha)
        check(not expected or expected == actual, "wheel mismatch")
        expected = actual
        print(remote, head, tag, commit, sha)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("tag")
    p.add_argument("--publish", action="store_true")
    p.add_argument("--wheel", type=Path)
    p.add_argument("--title")
    p.add_argument("--notes", type=Path)
    release(p.parse_args())

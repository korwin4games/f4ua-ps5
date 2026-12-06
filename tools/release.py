"""Check a release against the previous main commit. Use --publish to tag and release HEAD."""
import argparse
import re
import subprocess


def version_number(text):
    if not re.fullmatch(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}", text):
        raise ValueError(f"Expected a major.minor.patch version, got {text!r}")
    return tuple(map(int, text.split(".")))


def git(*args):
    return subprocess.check_output(["git", *args], encoding="utf-8").strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", help="main commit immediately before the release push")
    parser.add_argument("--publish", action="store_true", help="create the tag and GitHub Release on origin")
    args = parser.parse_args()

    head = git("rev-parse", "HEAD")
    version = git("show", f"{head}:VERSION")
    number = version_number(version)
    tag = f"v{version}"
    notes_path = f"releases/{version}.md"
    notes = git("show", f"{head}:{notes_path}")
    if not notes:
        raise ValueError(f"Empty release notes in {notes_path}")
    if args.before == "0" * 40 or not git("ls-tree", "--name-only", args.before, "--", "VERSION"):
        print(f"Recorded the existing Creation {version} as the versioning baseline.")
        return
    previous = git("show", f"{args.before}:VERSION")
    if previous == version:
        print(f"Version remains {version}.")
        return
    if number <= version_number(previous):
        raise ValueError(f"Release version {version} must be newer than {previous}")
    print(f"{previous} -> {tag} at {head} using {notes_path}", flush=True)
    if args.publish:
        # An existing published release is immutable. It may already have been
        # tagged on a feature branch that is now being integrated into main.
        existing = subprocess.run(["gh", "release", "view", tag, "--json", "isDraft", "--jq", ".isDraft"],
                                  capture_output=True, text=True)
        if existing.returncode == 0:
            if existing.stdout.strip() != "false":
                raise ValueError(f"An existing draft or unknown release state for {tag} needs review")
            tagged = git("rev-parse", f"refs/tags/{tag}^{{commit}}")
            if git("show", f"{tagged}:VERSION") != version:
                raise ValueError(f"Existing tag {tag} has a different VERSION")
            subprocess.run(["git", "merge-base", "--is-ancestor", tagged, head], check=True)
            print(f"GitHub Release {tag} already exists at ancestor {tagged}; leaving it unchanged.")
            return
        # An ordinary tag push is retryable at the same commit and rejects a conflicting tag.
        subprocess.run(["git", "push", "origin", f"{head}:refs/tags/{tag}"], check=True)
        subprocess.run(["gh", "release", "create", tag, "--verify-tag", "--title",
                        f"Fallout 4 Ukrainian Localization {version}", "--notes-file", "-"],
                       input=notes.encode("utf-8"), check=True)


if __name__ == "__main__":
    main()

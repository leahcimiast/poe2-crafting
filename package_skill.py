"""Build an offline, versioned skill bundle from reviewed Git files."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re
import subprocess
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
FILES = {
    "SKILL.md", "VERSION", "agents/openai.yaml",
    "references/amulet-plan.json", "references/evidence.md", "references/inputs-zh-TW.md",
    "references/greatsword.md", "references/inputs.md", "references/interactions.md", "references/lunar.md",
    "references/method.md", "references/planning.md",
    "scripts/affixes.py", "scripts/evidence.py", "scripts/market.py", "scripts/routes.py",
}


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def main():
    if git("status", "--porcelain").strip():
        raise SystemExit("Commit reviewed changes before packaging.")
    head = git("rev-parse", "HEAD").decode().strip()
    subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests"],
                   cwd=ROOT, check=True)
    data = git("archive", "--format=zip", head, "poe2-crafting")
    with ZipFile(BytesIO(data)) as archive:
        names = {name for name in archive.namelist() if not name.endswith("/")}
        if archive.testzip() or names != {"poe2-crafting/" + name for name in FILES}:
            raise SystemExit("Unexpected file list or corrupt bundle. Review before sharing.")
        for name in names:
            text = archive.read(name).decode("utf8")
            if re.search(r"(?i)([a-z]:\\|/Users/|/home/|github_pat_|ghp_|@gmail\.com)", text):
                raise SystemExit(f"Possible local or private content in {name}")
        version = archive.read("poe2-crafting/VERSION").decode().strip()
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise SystemExit("Expected a numeric major.minor.patch version")
    bundle = ROOT / f"poe2-crafting-v{version}.zip"
    digest = sha256(data).hexdigest()
    if bundle.exists() and bundle.read_bytes() != data:
        raise SystemExit("This version has a different bundle. Increment VERSION.")
    bundle.write_bytes(data)
    bundle.with_suffix(".zip.sha256").write_text(f"{digest}  {bundle.name}\n", encoding="ascii")
    (ROOT / "poe2-crafting-latest.zip").write_bytes(data)
    print(head, bundle.name, digest)


if __name__ == "__main__":
    main()

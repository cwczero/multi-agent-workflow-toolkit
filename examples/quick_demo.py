"""Run a synthetic handoff through the public Agentflow CLI."""
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


def main():
    with TemporaryDirectory(prefix="agentflow-demo-") as folder:
        workspace = Path(folder)
        artifacts = workspace / "artifacts"
        artifacts.mkdir()
        report = artifacts / "report.txt"
        report.write_bytes(b"Demo report: version 1.\n")

        def run(*args, rejection=None):
            result = subprocess.run(
                [sys.executable, "-m", "agentflow", args[0], "--root",
                 str(artifacts), *args[1:]],
                capture_output=True, text=True, check=False,
            )
            if rejection is not None:
                if result.returncode != 1 or rejection not in result.stderr:
                    raise RuntimeError(f"Expected rejection, got: {result}")
            elif result.returncode != 0:
                raise RuntimeError(f"Unexpected CLI failure: {result}")

        previous = None
        for stage, agent, status in (
            ("research", "planner", "pending"),
            ("build", "builder", "pending"),
            ("review", "reviewer", "pass"),
            ("ready", "coordinator", "pass"),
        ):
            manifest = str(workspace / f"{stage}.json")
            run(
                "create", "--run-id", "public-demo", "--stage", stage,
                "--agent", agent, "--artifact", "report.txt",
                "--check", f"format={status}", "--output", manifest,
                "--notes", "Synthetic example, not a real approval.",
            )
            if previous:
                run("transition", previous, manifest)
            previous = manifest
        run("gate", "--require", "format", manifest)
        print("PASS: research -> build -> review -> ready")

        # One byte changes; file size stays the same.
        report.write_bytes(b"Demo report: version 2.\n")
        run("verify", manifest, rejection="artifact integrity mismatch")
        print("BLOCKED: report.txt changed after review")


if __name__ == "__main__":
    main()

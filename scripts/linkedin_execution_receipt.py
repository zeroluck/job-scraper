"""Small non-secret worker attestation; never infers source failures from logs."""
import json
import os
from pathlib import Path


def receipt(env):
    return {"format": "linkedin-execution-v1", "run_id": env["GITHUB_RUN_ID"],
        "sha": env["GITHUB_SHA"], "cycle_id": env.get("EXECUTION_CYCLE_ID", ""),
        "sequence": env.get("EXECUTION_SEQUENCE", ""),
        "outcome": env.get("EXECUTION_OUTCOME", ""),
        "step_outcome": env.get("EXECUTION_STEP_OUTCOME", ""),
        "source_retry_exhausted": env.get("EXECUTION_RETRY_EXHAUSTED") == "true"}


if __name__ == "__main__":
    folder = Path(os.environ["RUNNER_TEMP"]) / "linkedin-execution"
    folder.mkdir(exist_ok=True)
    (folder / "receipt.json").write_text(json.dumps(receipt(os.environ), indent=2)+"\n")

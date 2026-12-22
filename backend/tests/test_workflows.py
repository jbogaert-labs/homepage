"""Supply chain of the GitHub workflows (security review 20/12): every action is pinned to a full commit SHA with
its version as a comment (Dependabot keeps both up to date), and CodeQL and OpenSSF Scorecard run."""

import re
from pathlib import Path

import yaml

WORKFLOWS = Path(__file__).parents[2] / ".github" / "workflows"
USES = re.compile(r"^\s*-?\s*uses:\s*(\S+)(.*)$", re.M)


def _uses():
    for f in sorted(WORKFLOWS.glob("*.yml")):
        for ref, rest in USES.findall(f.read_text(encoding="utf-8")):
            yield f.name, ref, rest


def test_elke_action_vast_op_een_commit():
    # The shared checks of our own organisation have no version tags: pinned to a commit of main, with that date.
    own = re.compile(r"\s+#\s+main \d{4}-\d{2}-\d{2}")
    loose = [f"{f}: {ref}" for f, ref, rest in _uses()
             if not ref.startswith("./") and not (re.fullmatch(r"[\w.-]+/[\w./-]+@[0-9a-f]{40}", ref)
                                                 and (re.match(r"\s+#\s+v\d+\.\d+\.\d+", rest)
                                                      or (ref.startswith("jbogaert-labs/") and own.match(rest))))]
    assert not loose, f"pin these actions to a commit SHA with '# vX.Y.Z': {loose}"


def test_codeql_en_scorecard():
    codeql = yaml.safe_load((WORKFLOWS / "codeql.yml").read_text(encoding="utf-8"))
    langs = codeql["jobs"]["analyze"]["strategy"]["matrix"]["language"]
    assert {"python", "javascript-typescript", "actions"} <= set(langs)
    scorecard = yaml.safe_load((WORKFLOWS / "scorecard.yml").read_text(encoding="utf-8"))
    assert scorecard["permissions"] == "read-all"


def test_workflows_beperken_het_token():
    for f in sorted(WORKFLOWS.glob("*.yml")):
        wf = yaml.safe_load(f.read_text(encoding="utf-8"))
        assert "permissions" in wf, f"{f.name}: set top-level permissions (least privilege)"

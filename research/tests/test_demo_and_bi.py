"""The demonstration entry point and the BI provisioning stay local, bounded and read-only."""

import importlib.util
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("provision", ROOT / "platform/bi/provision.py")
provision = importlib.util.module_from_spec(spec)
spec.loader.exec_module(provision)


class Fake:
    """The calls of the Superset API, kept as objects by kind and name."""

    def __init__(self):
        self.objects, self.calls = {}, []

    def call(self, method, path, body=None):
        self.calls.append((method, path, body))
        kind = path.strip("/").split("/")[0]
        if method == "POST":
            number = len(self.objects) + 1
            name = body.get("database_name") or body.get("table_name")
            name = name or body.get("slice_name") or body.get("dashboard_title")
            self.objects[kind, name] = number
            return {"id": number}
        return {}

    def find(self, kind, column, value):
        return self.objects.get((kind, value))

    upsert = provision.Api.upsert


def test_provisioning_registers_a_read_only_warehouse_and_only_marts():
    api = Fake()
    built = provision.provision(api)
    database = next(body for method, path, body in api.calls if path == "/database/")
    assert json.loads(database["extra"])["engine_params"]["connect_args"] == {
        "read_only": True,
        "config": {"enable_external_access": False},
    }
    tables = {body["table_name"] for _, path, body in api.calls if path == "/dataset/"}
    assert tables and all(name.startswith("mart_") for name in tables)
    models = ROOT / "platform/dbt_warehouse/models/marts"
    assert tables <= {path.stem for path in models.glob("*.sql")}
    assert set(built) == set(provision.NOTES) == set(provision.CHARTS)


def test_a_second_run_updates_and_creates_nothing_new():
    api = Fake()
    first = provision.provision(api)
    count = len(api.objects)
    assert provision.provision(api) == first and len(api.objects) == count


def test_every_dashboard_carries_its_note_and_places_every_chart_once():
    nodes = provision.layout([(1, "a"), (2, "b"), (3, "c")], "Advisory only.")
    assert nodes["MARKDOWN-note"]["meta"]["code"] == "Advisory only."
    assert nodes["GRID_ID"]["children"] == ["ROW-note", "ROW-0", "ROW-1"]
    assert nodes["ROW-0"]["children"] == ["CHART-1", "CHART-2"]
    assert nodes["ROW-1"]["children"] == ["CHART-3"]
    assert "Advisory only" in provision.NOTES[provision.OPERATIONS]


def test_the_demo_lists_its_stages_and_every_stage_it_lists_exists():
    script = ROOT / "platform/demo.sh"
    done = subprocess.run(["bash", str(script)], capture_output=True, text=True, check=False)
    assert done.returncode == 2 and "Advisory" not in done.stderr
    listed = re.findall(r"platform/demo\.sh (\w+)", done.stdout)
    cases = script.read_text().split('case "${1:-}" in')[-1]
    assert listed and all(re.search(rf"^  {stage}\)", cases, re.MULTILINE) for stage in listed)
    assert "advisory" in done.stdout


def test_cleanup_is_limited_to_the_demonstration_and_bi_projects():
    text = (ROOT / "platform/demo.sh").read_text()
    assert 'PROJECT="etl-demo-$ID"' in text and "docker system prune" not in text
    assert 'rm -rf "$DEMO"' in text and "rm -rf build\n" not in text
    assert "name: etl-bi" in (ROOT / "platform/bi/compose.yaml").read_text()
    assert "platform/bi/compose.yaml" in (ROOT / "platform/bi/run.sh").read_text()

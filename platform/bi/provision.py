"""Create the warehouse connection, datasets, charts and dashboards through the local Superset API.

Run inside the container. Safe to run again: an object that already exists by name is updated. Only
the governed marts are registered; study estimates stay with the Explorer, and simulated records are
labelled as such.
"""

import http.cookiejar
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

BASE = "http://127.0.0.1:8088"
DATABASE = "warehouse"
ORDERS = "Order scenario (synthetic)"
OPERATIONS = "Incidents and models (simulated)"
CORPUS = "Corpus inventory"
NOTES = {
    ORDERS: "Synthetic order scenario. No real customer or sale.",
    OPERATIONS: "**Advisory only.** Records come from a simulator. A component name is a ranked "
    "candidate, not a confirmed cause; no detector met the alert limits under workload change, and "
    "nothing acts on these records.",
    CORPUS: "Counts of the dataset inventory. No detector result and no protected material.",
}


def count(column="*"):
    return {"expressionType": "SQL", "sqlExpression": f"COUNT({column})", "label": "rows"}


def total(column, label):
    return {"expressionType": "SQL", "sqlExpression": f"SUM({column})", "label": label}


def bar(x, metric, groupby=()):
    return "echarts_timeseries_bar", {
        "x_axis": x, "metrics": [metric], "groupby": list(groupby), "row_limit": 1000,
        "stack": "Stack" if groupby else None, "show_legend": True,
    }  # fmt: skip


def table(*columns):
    return "table", {"query_mode": "raw", "all_columns": list(columns), "row_limit": 1000}


INCIDENT = ("incident_id", "component", "status", "leading_cause", "advice", "evidence_class")
MONITORING = (
    "window_name",
    "model_version",
    "recall",
    "false_per_1000",
    "action",
    "evidence_class",
)
DELIVERY = (
    "connector",
    "delivered",
    "loaded",
    "quarantined",
    "duplicates",
    "late",
    "evidence_class",
)
REVENUE = "mart_scn_daily_revenue"
DISPOSITION = "mart_corpus_disposition"

# dashboard -> (chart name, mart, chart)
CHARTS = {
    ORDERS: [
        ("Revenue in cents by day and tier", REVENUE,
         bar("day", total("amount_cents", "cents"), ["tier"])),
        ("Paid orders by tier", REVENUE, bar("tier", total("orders", "orders"))),
        ("Daily revenue rows", REVENUE,
         table("day", "tier", "orders", "amount_cents", "evidence_class")),
        ("Paid orders not shipped", "mart_scn_unshipped", table("order_id", "evidence_class")),
    ],
    OPERATIONS: [
        ("Incident records by component", "mart_incident", bar("component", count(), ["status"])),
        ("Incident records", "mart_incident", table(*INCIDENT)),
        ("Model monitoring by window", "mart_model_monitoring", table(*MONITORING)),
        ("Ingestion by connector", "mart_connector_delivery", table(*DELIVERY)),
    ],
    CORPUS: [
        ("Datasets by kind and exposure", DISPOSITION,
         bar("kind", total("datasets", "datasets"), ["exposure"])),
        ("Disposition detail", DISPOSITION,
         table("kind", "disposition", "exposure", "protected_reserve", "datasets", "with_licence")),
    ],
}  # fmt: skip


class Api:
    def __init__(self, password):
        jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
        self.headers = {"Content-Type": "application/json", "Referer": BASE}
        login = {"username": "admin", "password": password, "provider": "db", "refresh": True}
        token = self.call("POST", "/security/login", login)["access_token"]
        self.headers["Authorization"] = f"Bearer {token}"
        self.headers["X-CSRFToken"] = self.call("GET", "/security/csrf_token/")["result"]

    def call(self, method, path, body=None):
        data = None if body is None else json.dumps(body).encode()
        request = urllib.request.Request(
            f"{BASE}/api/v1{path}", data=data, headers=self.headers, method=method
        )
        with self.opener.open(request, timeout=60) as response:
            return json.load(response)

    def find(self, kind, column, value):
        query = f"(filters:!((col:{column},opr:eq,value:'{value}')))"
        found = self.call("GET", f"/{kind}/?q={urllib.parse.quote(query)}")["result"]
        return found[0]["id"] if found else None

    def upsert(self, kind, column, value, body, update=None):
        found = self.find(kind, column, value)
        if found is None:
            return self.call("POST", f"/{kind}/", body)["id"]
        self.call("PUT", f"/{kind}/{found}", update or body)
        return found


def node(kind, key, parents, children=(), **meta):
    return {"type": kind, "id": key, "parents": parents, "children": list(children), "meta": meta}


def layout(charts, note):
    """The note, then two charts per row on the 12-column grid."""
    inside = ["ROOT_ID", "GRID_ID"]
    clear = {"background": "BACKGROUND_TRANSPARENT"}
    nodes = {
        "DASHBOARD_VERSION_KEY": "v2",
        "ROOT_ID": {"type": "ROOT", "id": "ROOT_ID", "children": ["GRID_ID"]},
        "GRID_ID": node("GRID", "GRID_ID", ["ROOT_ID"], ["ROW-note"]),
        "ROW-note": node("ROW", "ROW-note", inside, ["MARKDOWN-note"], **clear),
        "MARKDOWN-note": node(
            "MARKDOWN", "MARKDOWN-note", [*inside, "ROW-note"], code=note, width=12, height=12
        ),
    }
    for index, (chart_id, name) in enumerate(charts):
        row, key = f"ROW-{index // 2}", f"CHART-{chart_id}"
        if row not in nodes:
            nodes[row] = node("ROW", row, inside, **clear)
            nodes["GRID_ID"]["children"].append(row)
        meta = {"chartId": chart_id, "sliceName": name, "width": 6, "height": 50}
        nodes[key] = node("CHART", key, [*inside, row], **meta)
        nodes[row]["children"].append(key)
    return nodes


def provision(api):
    connection = {
        "database_name": DATABASE,
        "sqlalchemy_uri": "duckdb:////warehouse/warehouse.duckdb",
        "expose_in_sqllab": True,
        # no write to the file, and no COPY, read_text or ATTACH against the container's own files
        "extra": json.dumps(
            {
                "engine_params": {
                    "connect_args": {
                        "read_only": True,
                        "config": {"enable_external_access": False},
                    }
                }
            }
        ),
    }
    database = api.upsert("database", "database_name", DATABASE, connection)
    datasets, built = {}, {}
    for dashboard, charts in CHARTS.items():
        found = api.find("dashboard", "dashboard_title", dashboard)
        number = found or api.call("POST", "/dashboard/", {"dashboard_title": dashboard})["id"]
        members = []
        for name, mart, (viz, params) in charts:
            if mart not in datasets:
                existing = api.find("dataset", "table_name", mart)
                body = {"database": database, "schema": "main", "table_name": mart}
                datasets[mart] = existing or api.call("POST", "/dataset/", body)["id"]
            params = {"viz_type": viz, "datasource": f"{datasets[mart]}__table", **params}
            body = {
                "slice_name": name,
                "viz_type": viz,
                "datasource_id": datasets[mart],
                "datasource_type": "table",
                "params": json.dumps(params),
                "dashboards": [number],
            }
            members.append((api.upsert("chart", "slice_name", name, body), name))
        api.call(
            "PUT",
            f"/dashboard/{number}",
            {"position_json": json.dumps(layout(members, NOTES[dashboard])), "published": True},
        )
        built[dashboard] = {"id": number, "charts": [chart for chart, _ in members]}
    return built


def check(api, built):
    """Every chart must return rows from the warehouse; an empty mart is reported, not hidden."""
    rows = {}
    for charts in built.values():
        for chart in charts["charts"]:
            context = api.call("GET", f"/chart/{chart}")["result"]
            params = json.loads(context["params"])
            number, _ = params["datasource"].split("__")
            query = {"row_limit": 5}
            if params.get("query_mode") == "raw":
                query["columns"] = params["all_columns"]
            else:
                query["columns"] = [params["x_axis"], *params["groupby"]]
                query["metrics"] = params["metrics"]
            body = {"datasource": {"id": int(number), "type": "table"}, "queries": [query]}
            result = api.call("POST", "/chart/data", body)["result"][0]
            rows[context["slice_name"]] = result["rowcount"]
    return rows


PROBES = {
    "write_refused": "CREATE TABLE bi_write_probe (x INTEGER)",
    "file_access_refused": "SELECT content FROM read_text('/etc/hostname')",
}


def refused(api, database, sql):
    """A statement SQL Lab must reject: the warehouse is opened read-only and without file access."""
    body = {"database_id": database, "sql": sql, "runAsync": False}
    try:
        api.call("POST", "/sqllab/execute/", body)
    except urllib.error.HTTPError as error:
        return error.code >= 400
    return False


def main():
    api = Api(os.environ["SUPERSET_ADMIN_PASSWORD"])
    built = provision(api)
    rows = check(api, built)
    report = {"dashboards": built, "rows_returned": rows}
    number = api.find("database", "database_name", DATABASE)
    report |= {name: refused(api, number, sql) for name, sql in PROBES.items()}
    json.dump(report, sys.stdout, indent=1)
    print()


if __name__ == "__main__":
    main()

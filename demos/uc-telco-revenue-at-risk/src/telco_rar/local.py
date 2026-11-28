"""Local test harness: runs the same pipeline on DuckDB, without Databricks.

The Databricks SQL is transpiled with sqlglot. Unity Catalog's three-level names
(catalog.schema.table) are kept by attaching an in-memory DuckDB database named after
the catalog. Governance statements are Databricks-only and are not run here.

Usage:  python -m telco_rar.local   (from the src folder)
"""
import logging
import sys

import duckdb
import sqlglot

from .agent import RevenueAtRiskAgent
from .data import AS_OF, SCHEMAS, generate
from .sql import Layout, audit_ddl, gold_statements, tool_select, tools

logging.getLogger("sqlglot").setLevel(logging.ERROR)

DUCK_TYPES = {"STRING": "VARCHAR", "INT": "INTEGER", "BIGINT": "BIGINT", "DOUBLE": "DOUBLE",
              "DATE": "DATE", "TIMESTAMP": "TIMESTAMP", "BOOLEAN": "BOOLEAN"}


def to_duckdb(sql: str) -> str:
    return sqlglot.transpile(sql, read="databricks", write="duckdb")[0]


class LocalPipeline:
    def __init__(self, layout: Layout = Layout(), seed: int = 7):
        self.L = layout
        self.con = duckdb.connect()
        self.con.execute(f"ATTACH ':memory:' AS {layout.catalog}")
        for schema in layout.schemas():
            self.con.execute(f"CREATE SCHEMA IF NOT EXISTS {schema}")
        self.data = generate(seed)

    def query(self, sql: str) -> list:
        cur = self.con.execute(sql)
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, row)) for row in cur.fetchall()]

    def load_raw(self):
        for table, cols in SCHEMAS.items():
            ddl = ", ".join(f"{c} {DUCK_TYPES[t]}" for c, t, _ in cols)
            self.con.execute(f"CREATE OR REPLACE TABLE {self.L.raw}.{table} ({ddl})")
            names = [c for c, _, _ in cols]
            rows = [tuple(r[n] for n in names) for r in self.data[table]]
            self.con.executemany(
                f"INSERT INTO {self.L.raw}.{table} VALUES ({', '.join('?' * len(names))})", rows)

    def build_gold(self):
        for stmt in gold_statements(self.L):
            self.con.execute(to_duckdb(stmt))

    def create_tools(self):
        for t in tools(self.L):
            params = ", ".join(p for p, _, _ in t["params"])
            body = to_duckdb(tool_select(t))
            self.con.execute(f"CREATE OR REPLACE MACRO {self.L.agent}.{t['name']}({params}) AS TABLE {body}")

    def create_audit(self):
        self.con.execute(to_duckdb(audit_ddl(self.L)))

    def write_decisions(self, decisions):
        cols = list(decisions[0].__dict__) if decisions else []
        for d in decisions:
            self.con.execute(
                f"INSERT INTO {self.L.audit}.agent_decisions ({', '.join(cols)}) "
                f"VALUES ({', '.join('?' * len(cols))})", [getattr(d, c) for c in cols])

    def run_all(self, top_n: int = 10):
        self.load_raw()
        self.build_gold()
        self.create_tools()
        self.create_audit()
        agent = RevenueAtRiskAgent(self.query, lambda table: "local", self.L)
        decisions = agent.run(top_n=top_n, now=AS_OF)
        self.write_decisions(decisions)
        return decisions


def main(top_n: int = 10):
    p = LocalPipeline()
    decisions = p.run_all(top_n)
    totals = p.query(f"SELECT COUNT(*) AS n, SUM(revenue_at_risk_eur) AS rar, "
                     f"SUM(penalty_exposure_eur) AS pen FROM {p.L.gold}.incident_exposure")[0]
    top = p.query(f"SELECT SUM(revenue_at_risk_eur) AS rar FROM {p.L.agent}.top_incidents_at_risk({top_n})")[0]
    print(f"Open incidents: {totals['n']}, revenue at risk EUR {totals['rar']:,.0f} "
          f"(SLA penalty exposure EUR {totals['pen']:,.0f})")
    print(f"Top {top_n} incidents hold EUR {top['rar']:,.0f} "
          f"({top['rar'] / totals['rar']:.0%} of the total)\n")
    for d in decisions:
        print(f"[{d.status}] {d.subject_id}  {d.proposed_action}\n    {d.reason}\n")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 10)

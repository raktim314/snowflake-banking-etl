from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_PARAGRAPH_ALIGNMENT

prs = Presentation()
prs.slide_width = Inches(13.33)
prs.slide_height = Inches(7.5)

def add_slide(title, bullets):
    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = title
    tf = slide.shapes.placeholders[1].text_frame
    tf.clear()
    for i, b in enumerate(bullets):
        p = tf.add_paragraph()
        p.text = b
        p.level = 0
        p.font.size = Pt(18)
        if i == 0:
            p.font.bold = True

slides = [
    ("Title — Banking Data Pipeline (TL;DR)", [
        "Project: Postgres CDC → Kafka → Parquet → MinIO (S3) → Snowflake",
        "Outcome: reliable, auditable, scalable ingestion for analytics"
    ]),
    ("Problem statement & business impact", [
        "Analysts needed fresh, trustworthy customer/account/transaction data",
        "Pain: long ETL windows, stale reports, manual reconciliations",
        "Goal: near‑real‑time availability + robust bulk ingest"
    ]),
    ("Scope & Success Metrics", [
        "Scope: CDC capture, staging, Parquet files, Snowflake ingestion, dbt marts",
        "KPIs: p95 latency, load success %, throughput (rows/min), availability SLA"
    ]),
    ("Requirements gathering → Technical spec", [
        "Workshops with analytics, ops and product to capture use cases",
        "Deliverables: data contracts, acceptance criteria (latency, PII, retention)",
        "Translate to tech spec: tables, fields, formats, SLAs, security"
    ]),
    ("Architecture overview", [
        "Postgres (source) → Debezium → Kafka → batcher → Parquet → MinIO/S3",
        "→ Snowpipe / COPY INTO Snowflake → RAW schema → dbt-transformed marts",
        "Reasons: decoupling, performance, replayability, auditability"
    ]),
    ("Data modelling approach", [
        "Raw canonical layer: preserve source columns + metadata (lsn, op, ts)",
        "Analytical marts via dbt: star schemas, conformed dimensions, SCDs",
        "Keys: UUIDs for global uniqueness; hybrid integer PK + UUID for perf"
    ]),
    ("Technical implementation & tools", [
        "Debezium, Kafka, Parquet, MinIO, Snowflake (COPY/Snowpipe), dbt, Airflow",
        "Monitoring: Prometheus/Grafana; orchestration: Airflow DAGs",
        "Development: local containers, synthetic generator, CI for dbt tests"
    ]),
    ("Development, testing & deployment", [
        "Unit tests for dbt models, schema/contract tests, e2e with synthetic data",
        "Perf tests and chaos scenarios (broker or worker restarts)",
        "CI: run dbt tests and smoke e2e before deploy"
    ]),
    ("Key technical challenges & resolutions", [
        "Issue: Connect topic configs (need compact) → alter or recreate topics",
        "Idempotency & ordering → include LSN/timestamp, micro-batching to Parquet",
        "Platform mismatches on M1/M2 → use multi-arch images or QEMU"
    ]),
    ("Stakeholder management", [
        "Weekly demos, runbooks, Slack channel, change-control for schema changes",
        "Prioritise by impact; prototype fast-track for urgent reporting needs"
    ]),
    ("Measuring success", [
        "SLIs: latency (p50/p95/p99), load success %, query performance, adoption",
        "Example outcome: ETL window reduced from 2h → 10m; 80% less manual work"
    ]),
    ("Demo plan & runbook highlights", [
        "Demo: generate Parquet → upload to MinIO → Airflow DAG PUT + COPY",
        "Runbook: recreate connector, restart Connect, reprocess staged files"
    ]),
    ("Next steps & recommendations", [
        "Add data quality automation (dbt tests / Great Expectations)",
        "Consider Snowpipe for near-real-time auto-ingest; formalise schema contracts"
    ]),
    ("Q&A", [
        "Prepared to dive into architecture, testing, or stakeholder examples"
    ]),
]

for title, bullets in slides:
    add_slide(title, bullets)

out_path = "pipeline_presentation.pptx"
prs.save(out_path)
print(f"Presentation written to {out_path}")
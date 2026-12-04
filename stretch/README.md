# Phần mở rộng

Các mục S6–S10, S13 và S14 đã triển khai, tổng 10 điểm theo rubric. Cách kiểm và tính điểm ở [STRETCH](../docs/STRETCH.md).

| Mã | Lệnh hoặc điểm vào | Bằng chứng |
|---|---|---|
| S1 | `uv sync --locked --extra gx`, sau đó `python -m pytest tests/stretch/test_s1_gx.py` | GX Checkpoint so với Q03–Q05 |
| S2 | `python stretch/dcc_parity.py` | `results/stretch/dcc_parity.json` và ba tệp JUnit |
| S3 | `opa test policy/`, sau đó `python -m pytest tests/stretch/test_s3_opa_parity.py` | Quyết định Rego khớp PDP Python |
| S4 | `python run.py up`, `python stretch/replay_lineage.py`, `python run.py down` | `results/stretch/marquez_jobs.json` |
| S5 | `python stretch/draft_contract.py` | Báo cáo bốn lỗi và log chi phí chế độ mock |
| S6 | `volume.volume_check`, `freshness_check`, `baseline_band`, `distribution_check`, `slo_check` | Năm tín hiệu quan sát Ch5: volume, freshness, dải nền, phân phối và SLO |
| S7 | `training_gate.check_training` | ID feature đến sau giờ dự báo và đơn trùng split |
| S8 | `python stretch/erasure.py` | Kế hoạch xoá theo tài sản dẫn xuất |
| S9 | `unit_drift.classify_unit_change`, `unit_drift.unit_drift_check` | Đổi đơn vị major và tỷ lệ trung vị |
| S10 | `escalation.validate_raci`, `escalation.escalation_decision` | Một A, người quyết định và hạn phản hồi |
| S11 | `orchestrated_lineage.dag_run_events`, `derive_task_graph` | Sự kiện DAG/task có ParentRunFacet và đồ thị task |
| S12 | `training_lineage.training_run_record`, `training_event`, `log_to_mlflow` | Tag `lineage.*`, dataset input và facet `mlflow` |
| S13 | `quality_metrics.render_metrics`, `push_metrics` | Text exposition Prometheus, tùy chọn Pushgateway |
| S14 | `retention.contract_retention_days`, `retention_plan`, `dsar_deadlines` | Kế hoạch retention và hạn DSAR |

`ol_facets.py` là helper có sẵn để kiểm facet parent và jobType theo schema đã vendor.


## Tái tạo bằng chứng bonus

Chạy từ thư mục lab với môi trường Python đã cài. Phép kiểm đọc metric bằng parser cần `prometheus-client==0.26.0` từ extra `obs`.

```sh
python -m pytest tests/stretch/test_s6_s8.py tests/stretch/test_s9_s10.py tests/stretch/test_s11_s14.py -q \
  -k 's6_s8 or s9_s10 or s13_ or s14_' --junitxml=results/stretch/bonus-tests.xml
python stretch/erasure.py
python - <<'PYTHON'
from lib.io import read_json, write_json, write_text
from lib.paths import FIXTURES, RESULTS
from stretch import escalation, quality_metrics, retention, training_gate, unit_drift, volume

out = RESULTS / "stretch"
signals = read_json(FIXTURES / "s6/signals.json")
vol, dist = signals["volume"], signals["distribution"]
cutoff = "2026-12-03T02:00:00Z"
training_rows = [
    {"order_id": "O-1", "feature_id": "late", "split": "train",
     "available_at": "2026-12-03T02:00:01Z", "prediction_at": cutoff},
    {"order_id": "O-1", "feature_id": "ok", "split": "test",
     "available_at": cutoff, "prediction_at": cutoff},
]
units = read_json(FIXTURES / "s9/contracts.json")
charter = read_json(FIXTURES / "s10/charter.json")
metrics = read_json(FIXTURES / "s13/quality.json")
policy = read_json(FIXTURES / "s14/retention.json")

write_json(out / "signals.json", {
    "volume": volume.volume_check(vol["normal"], vol["observed"]),
    "freshness": volume.freshness_check(**signals["freshness"]),
    "baseline": volume.baseline_band(vol["history"], vol["observed"]),
    "distribution": volume.distribution_check(dist["history"], dist["observed"]),
    "slo": volume.slo_check(**signals["slo"]),
})
write_json(out / "training_gate.json", training_gate.check_training(training_rows))
write_json(out / "unit_drift.json", {
    "changes": unit_drift.classify_unit_change(units["base"], units["candidate"]),
    "measurement": unit_drift.unit_drift_check(units["baseline_values"], units["observed_values"]),
})
write_json(out / "escalation.json", {
    "raci": escalation.validate_raci(charter["change_raci"]),
    "incident": escalation.escalation_decision(charter["incident"], charter),
})
for action in ("WARN", "HOLD"):
    write_text(out / f"quality_{action.lower()}.prom",
               quality_metrics.render_metrics(metrics["rules"], action, metrics["finished_at"]))
write_json(out / "retention.json", {
    "contract_days": retention.contract_retention_days(policy["contract"]),
    "plan": retention.retention_plan(policy["assets"], policy["now"]),
    "delete_deadlines": retention.dsar_deadlines("delete", "2026-12-30T09:00:00Z", policy["holidays"]),
})
PYTHON
```

import csv
import json
import math
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from benchmark.api import Client, DownloadRejected, StopRun, response_cost
from benchmark.cases import ROOT, prepare, t_critical, write_json
from benchmark.execution import digest, execution_cell, verify_execution
from benchmark.freeze import verify_main
from benchmark.run import CHECKLIST, run, save_recovered_script
from benchmark.score import paired_interval, review_table, summarize, validate


class FakeAPI:
    """Synthetic Responses fixtures only. No script is ever executed."""

    def __init__(self, work):
        schedule = json.loads((work / "cases" / "schedule.json").read_text())
        self.expected = iter((json.loads((work / "cases" / case / "case.json").read_text())
                              ["reference"], arm) for case, arm in schedule)
        self.serial = 0
        self.paths = []
        self.report = None
        self.allocated = set()
        self.file_metadata = {"bytes": None}
        self.contents = b"# mock-only script\n"
        self.download_unavailable = False
        self.data = None

    def __call__(self, method, path, body, content_type):
        self.paths.append((method, path))
        if path == "/containers":
            self.serial += 1
            result = {"id": f"cntr_{self.serial}"}
        elif method == "POST" and path.endswith("/files"):
            file = re.search(rb'filename="([^"]+)"', body)[1].decode()
            data = body.split(b"\r\n\r\n", 1)[1].rsplit(b"\r\n--", 1)[0]
            assert file == "case.csv"
            self.data = data
            result = {"path": "/mnt/data/upload-" + file,
                      "container_id": path.split("/")[2], "bytes": len(data)}
        elif path.endswith("/content"):
            if self.download_unavailable:
                raise DownloadRejected("script unavailable from container (HTTP 404)")
            return self.contents, {"request_id": "mock"}
        elif method == "GET":
            result = {"data": [{"path": "/mnt/data/analysis.py", "id": "cfile_mock",
                                **self.file_metadata}]}
        else:
            payload = json.loads(body)
            assert set(payload["tools"][0]) == {"type", "container"}
            assert "conversation" not in payload and "previous_response_id" not in payload
            container = payload["tools"][0]["container"]
            assert container not in self.allocated
            self.allocated.add(container)
            code = (f"script = {self.contents.decode()!r}\n"
                    "open('/mnt/data/analysis.py','w').write(script)")
            assert path == "/responses" and payload["max_tool_calls"] == 5
            ref, arm = next(self.expected)
            assert (CHECKLIST in payload["input"]) == (arm == "B")
            assert "reference" not in payload["input"].lower()
            wrapper = execution_cell("/mnt/data/upload-case.csv")
            assert payload["input"].endswith(wrapper)
            self.report = {k: ref[k] for k in ("estimate", "lower", "upper")}
            message = json.dumps(dict(self.report, method=ref["method"],
                                      interpretation="Illustrative fixture only."))
            logs = json.dumps(dict(script_sha256=digest(self.contents), csv_sha256=digest(self.data),
                                   exit_code=0, stdout=json.dumps(self.report) + "\n"))
            result = {
                "id": "resp_mock", "status": "completed", "model": payload["model"],
                "service_tier": "default",
                "usage": {"input_tokens": 10000, "output_tokens": 2000},
                "output": [
                    {"id": "ci_mock", "type": "code_interpreter_call", "container_id": container, "code": code,
                     "status": "completed", "outputs": []},
                    {"id": "ci_exec", "type": "code_interpreter_call", "container_id": container,
                     "code": wrapper, "status": "completed", "outputs": [{"type": "logs", "logs": logs}]},
                    {"type": "message", "content": [{"type": "output_text", "text": message}]},
                ],
            }
        return json.dumps(result).encode(), {"request_id": "mock"}


class WorkflowTests(unittest.TestCase):
    def temporary(self):
        directory = tempfile.TemporaryDirectory(dir=ROOT / ".tmp")
        self.addCleanup(directory.cleanup)
        return Path(directory.name)

    def test_references_and_repeatability(self):
        temp = self.temporary()
        for name in ("one", "two"):
            prepare(temp / name, "pilot")
        expected = [
            (-0.371, -1.029516221, 0.287516221),
            (1.58, 0.700114237, 2.459885763),
        ]
        for i, values in enumerate(expected, 1):
            name = f"pilot-{i:02d}/case.json"
            ref = json.loads((temp / "one" / name).read_text())["reference"]
            for key, value in zip(("estimate", "lower", "upper"), values):
                self.assertAlmostEqual(ref[key], value, places=7)
        for path in sorted((temp / "one").rglob("*.*")):
            copy = temp / "two" / path.relative_to(temp / "one")
            self.assertEqual(path.read_bytes(), copy.read_bytes())
        self.assertAlmostEqual(t_critical(9), 2.262157163, places=7)

    def test_main_freeze_matches_generated_cases_and_rejects_changes(self):
        import sys
        root = self.temporary()
        cases = root / "cases"
        prepare(cases, "main")
        write_json(root / "MAIN_FREEZE.json", {
            "python": list(sys.version_info[:3]),
            "software_and_protocol": {},
            "cases": {str(p.relative_to(cases)): digest(p.read_bytes())
                      for p in cases.rglob("*") if p.is_file()},
        })
        with patch("benchmark.freeze.ROOT", root):
            self.assertEqual(verify_main(cases), 96)
            with (cases / "main-01" / "case.csv").open("ab") as handle:
                handle.write(b"\n")
            with self.assertRaisesRegex(StopRun, "Frozen file missing or changed"):
                verify_main(cases)
        with self.assertRaisesRegex(StopRun, "explicit main spending flag"):
            run(root, "main")

    def test_mock_pilot_and_resume(self):
        root = self.temporary()
        work = root / "pilot"
        prepare(work / "cases", "pilot")
        fake = FakeAPI(work)
        first, _ = run(root, "pilot", transport=fake, limit=1)
        self.assertEqual(len(fake.paths), 5)
        last, pilot = run(root, "pilot", transport=fake)
        self.assertEqual(len(fake.paths), 40)
        self.assertLess(first, last)
        self.assertEqual(pilot, 420000)
        self.assertEqual(run(root, "pilot", transport=fake), (last, pilot))
        self.assertEqual(len(fake.paths), 40)
        review_table(work)
        self.assertEqual(len(list((work / "review-scripts").glob("*.txt"))), 8)
        with (work / "review.csv").open() as handle:
            reader = csv.DictReader(handle)
            fields, rows = reader.fieldnames, list(reader)
        self.assertEqual({row["automated_status"] for row in rows}, {"review"})
        self.assertTrue(all("arm" not in row for row in rows))
        self.assertEqual(summarize(work)["complete_pairs"], 0)
        key = json.loads((work / "review-key.json").read_text())
        first_case = key[rows[0]["review_id"]]["case"]
        for row in rows:
            row["decision"] = "pass"
            mapped = key[row["review_id"]]
            if mapped["case"] == first_case:
                point = str(int(mapped["arm"] == "B"))
                row["diagnostic_point"] = row["consequence_point"] = point
            else:
                row["diagnostic_point"] = "0"
        with (work / "review.csv").open("w") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
        result = summarize(work)
        self.assertEqual(result["counts"]["11"], 4)
        self.assertEqual(result["exploratory_thoroughness"], {
            "complete_pairs": 1, "missing_pairs": 3, "mean_difference": 2.0,
            "difference_counts": {"-2": 0, "-1": 0, "0": 0, "1": 0, "2": 1},
        })
        rows[0]["diagnostic_point"] = "2"
        with (work / "review.csv").open("w") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
        with self.assertRaisesRegex(ValueError, "must be 0, 1 or blank"):
            summarize(work)

    def test_pending_and_spending_guards(self):
        root = self.temporary()
        fail = lambda *_: self.fail("Transport should not be called")
        client = Client(root / "ledger", "pilot", fail)
        with self.assertRaisesRegex(StopRun, "spending limit"):
            client.call(root / "trial", "container", "POST", "/containers", {}, reserve=3000001)
        def interrupted(*_):
            raise StopRun("mock network interruption")
        client.transport = interrupted
        with self.assertRaisesRegex(StopRun, "mock network interruption"):
            client.call(root / "trial", "container", "POST", "/containers", {}, reserve=30000)
        with self.assertRaisesRegex(StopRun, "Pending request"):
            client.totals()
        write_json(root / "trial" / "container.json", {"id": "cntr_mock"})
        self.assertEqual(client.totals(), (30000, 30000))
        client.transport = fail
        self.assertEqual(client.call(root / "trial", "container", "POST",
                                     "/containers", {}, reserve=30000), {"id": "cntr_mock"})
        self.assertEqual(response_cost({"usage": {"input_tokens": 2000, "output_tokens": 500,
                         "input_tokens_details": {"cached_tokens": 1000}}}), 3800)

    def test_script_size_and_recovery(self):
        for contents, expected in [(b"#" * 30000, "completed"), (b"#" * 30001, "failed"),
                                   (b"", "failed")]:
            with self.subTest(size=len(contents)):
                root = self.temporary()
                work = root / "pilot"
                prepare(work / "cases", "pilot")
                fake = FakeAPI(work)
                fake.file_metadata = {}
                fake.contents = contents
                run(root, "pilot", transport=fake, limit=1)
                trial = next((work / "runs").iterdir())
                result = json.loads((trial / "result.json").read_text())
                self.assertEqual(result["execution"]["status"], expected)
                self.assertEqual((trial / "analysis.py").exists(), expected == "completed")
                if len(contents) > 30000:
                    self.assertFalse((trial / "analysis-script.bin").exists())
        root = self.temporary()
        work = root / "pilot"
        prepare(work / "cases", "pilot")
        fake = FakeAPI(work)
        fake.download_unavailable = True
        with self.assertRaisesRegex(StopRun, "offline transcript recovery"):
            run(root, "pilot", transport=fake, limit=1)
        trial = next((work / "runs").iterdir())
        response = (trial / "analysis.json").read_bytes()
        save_recovered_script(trial)
        run(root, "pilot", transport=fake, limit=1)
        self.assertEqual(fake.paths.count(("POST", "/responses")), 1)
        self.assertEqual(sum(p.endswith("/content") for _, p in fake.paths), 1)
        self.assertEqual((trial / "analysis.json").read_bytes(), response)
        self.assertEqual((trial / "analysis.py").read_bytes(), fake.contents)
        result = json.loads((trial / "result.json").read_text())
        self.assertEqual(result["script_source"], "archived_tool_call_literal")
        self.assertEqual(result["execution"]["status"], "completed")

    def test_scoring_and_paired_interval(self):
        ref = dict(estimate=1, lower=0, upper=2)
        report = dict(ref, method="bootstrap", interpretation="mock", upper=2.3)
        run = dict(reported=report, analysis_tool_calls=1,
                   execution={"status": "completed", "result": report})
        self.assertIn("alternative", validate(run, ref)[1])
        self.assertEqual(validate(run, dict(ref, estimate=-1))[0], "fail")
        diff, lo, hi = paired_interval({"00": 20, "01": 6, "10": 2, "11": 20})
        reverse = paired_interval({"00": 20, "01": 2, "10": 6, "11": 20})
        self.assertTrue(all(math.isclose(a, -b) for a, b in
                            zip((diff, lo, hi), (reverse[0], reverse[2], reverse[1]))))
        _, lower, upper = paired_interval({"00": 0, "01": 0, "10": 0, "11": 48})
        self.assertAlmostEqual(upper, 0.0605034093)
        self.assertEqual(lower, -upper)

    def test_original_execution_requires_matching_tool_evidence(self):
        script, data = b"script", b"case"
        wrapper = execution_cell("/mnt/data/case.csv")
        result = dict(estimate=1, lower=0, upper=2)
        proof = dict(script_sha256=digest(script), csv_sha256=digest(data),
                     exit_code=0, stdout=json.dumps(result) + "\n")
        call = dict(type="code_interpreter_call", container_id="container", id="call",
                    status="completed", code=wrapper,
                    outputs=[dict(type="logs", logs=json.dumps(proof))])
        response = dict(id="response", output=[call])
        verified = verify_execution(response, "container", wrapper, script, data)
        self.assertEqual(verified["result"], result)
        self.assertEqual(verify_execution(response, "container", wrapper, b"different", data)
                         ["status"], "failed")
        self.assertEqual(verify_execution(response, "container", wrapper, script, b"different")
                         ["status"], "failed")
        call["code"] = "print('assertion only')"
        self.assertEqual(verify_execution(response, "container", wrapper, script, data)
                         ["status"], "failed")
        call.update(code=wrapper, status="interpreting", outputs=[])
        self.assertEqual(verify_execution(response, "container", wrapper, script, data)
                         ["status"], "infrastructure")


if __name__ == "__main__":
    unittest.main()

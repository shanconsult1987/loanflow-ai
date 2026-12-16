import contextlib
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, mock_open, patch

from evaluation import evaluate


class EvaluationImportTests(unittest.TestCase):
    def test_direct_script_import_finds_application(self):
        script = Path(__file__).resolve().parents[1] / "evaluation" / "evaluate.py"
        result = subprocess.run(
            [
                sys.executable, "-I", "-c",
                "import runpy, sys; sys.path.insert(0, sys.argv[2]); "
                "runpy.run_path(sys.argv[1])",
                str(script), str(script.parent),
            ],
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stderr)


class EvaluationTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(evaluate.loan_app, "DB", "original.db"))
        self.initialize = self.enterContext(patch.object(
            evaluate.loan_app, "initialize_database"
        ))
        self.client = Mock()
        self.enterContext(patch.object(
            evaluate.loan_app.app, "test_client", return_value=self.client
        ))
        self.temp = SimpleNamespace(name="evaluation-temp.db", close=Mock())
        self.enterContext(patch.object(
            evaluate.tempfile, "NamedTemporaryFile", return_value=self.temp
        ))
        self.enterContext(patch.object(evaluate.os.path, "exists", return_value=True))
        self.remove = self.enterContext(patch.object(evaluate.os, "remove"))

    def run_with_csv(self, csv_text):
        with patch("builtins.open", mock_open(read_data=csv_text)):
            with contextlib.redirect_stdout(io.StringIO()) as output:
                result = evaluate.run_evaluation()
        return result, output.getvalue()

    def test_counts_accepted_and_rejected_applications(self):
        self.client.post.side_effect = [
            SimpleNamespace(status_code=200),
            SimpleNamespace(json={"customer_id": 1}),
            SimpleNamespace(json={
                "employment_id": 1,
                "suggested_amount": 30000,
                "maximum_amount": 45000,
            }),
            SimpleNamespace(status_code=201),
            SimpleNamespace(json={"customer_id": 2}),
            SimpleNamespace(json={
                "employment_id": 2,
                "suggested_amount": 20000,
                "maximum_amount": 30000,
            }),
            SimpleNamespace(status_code=400),
        ]
        result, output = self.run_with_csv(
            "net_income,requested_amount,expected_suggested,expected_maximum,"
            "expected_status\n"
            "90000,30000,30000,45000,ACCEPT\n"
            "60000,35000,20000,30000,REJECT\n"
        )

        self.assertTrue(result)
        self.assertIn("Passed: 2", output)
        self.assertIn("Failed: 0", output)
        self.assertEqual(evaluate.loan_app.DB, "original.db")
        self.remove.assert_called_once_with(self.temp.name)

    def test_reports_mismatched_results(self):
        csv_text = (
            "net_income,requested_amount,expected_suggested,expected_maximum,"
            "expected_status\n"
            "90000,30000,30000,45000,ACCEPT\n"
        )
        for suggested, maximum, status in (
            (29999, 45000, 201),
            (30000, 44999, 201),
            (30000, 45000, 400),
        ):
            with self.subTest(suggested=suggested, maximum=maximum, status=status):
                self.client.post.side_effect = [
                    SimpleNamespace(status_code=200),
                    SimpleNamespace(json={"customer_id": 1}),
                    SimpleNamespace(json={
                        "employment_id": 1,
                        "suggested_amount": suggested,
                        "maximum_amount": maximum,
                    }),
                    SimpleNamespace(status_code=status),
                ]
                result, output = self.run_with_csv(csv_text)
                self.assertFalse(result)
                self.assertIn("FAIL: Evaluation case 1", output)
                self.assertIn("Failed: 1", output)

    def test_restores_database_and_removes_temp_on_failure(self):
        self.initialize.side_effect = RuntimeError("initialization failed")

        with self.assertRaisesRegex(RuntimeError, "initialization failed"):
            evaluate.run_evaluation()

        self.assertEqual(evaluate.loan_app.DB, "original.db")
        self.temp.close.assert_called_once()
        self.remove.assert_called_once_with(self.temp.name)


class EvaluationIntegrationTests(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.object(evaluate.loan_app, "DB", "original.db"))
        self.enterContext(patch.dict(evaluate.loan_app.app.config, {"TESTING": True}))
        self.temp_paths = []
        original_temp = evaluate.tempfile.NamedTemporaryFile
        original_connect = evaluate.loan_app.sqlite3.connect

        def create_temp(*args, **kwargs):
            temp = original_temp(*args, dir=directory, **kwargs)
            self.temp_paths.append(temp.name)
            return temp

        def create_connection(*args, **kwargs):
            connection = original_connect(*args, **kwargs)
            self.addCleanup(connection.close)
            return connection

        self.enterContext(patch.object(
            evaluate.tempfile, "NamedTemporaryFile", side_effect=create_temp
        ))
        self.enterContext(patch.object(
            evaluate.loan_app.sqlite3, "connect", side_effect=create_connection
        ))

    def test_real_evaluation_passes_and_removes_temporary_database(self):
        with contextlib.redirect_stdout(io.StringIO()) as output:
            result = evaluate.run_evaluation()

        self.assertTrue(result)
        self.assertIn("Passed: 7", output.getvalue())
        self.assertIn("Failed: 0", output.getvalue())
        self.assertEqual(evaluate.loan_app.DB, "original.db")
        self.assertEqual(len(self.temp_paths), 1)
        self.assertFalse(Path(self.temp_paths[0]).exists())

    def test_initialization_failure_is_not_masked_by_cleanup(self):
        original_initialize = evaluate.loan_app.initialize_database

        def fail_initialization():
            original_initialize()
            raise RuntimeError("initialization failed")

        with patch.object(
            evaluate.loan_app, "initialize_database", side_effect=fail_initialization
        ):
            with self.assertRaisesRegex(RuntimeError, "initialization failed"):
                evaluate.run_evaluation()

        self.assertEqual(evaluate.loan_app.DB, "original.db")
        self.assertEqual(len(self.temp_paths), 1)
        self.assertFalse(Path(self.temp_paths[0]).exists())


if __name__ == "__main__":
    unittest.main()

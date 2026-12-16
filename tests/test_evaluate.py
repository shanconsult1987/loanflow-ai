import contextlib
import io
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, mock_open, patch

from evaluation import evaluate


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


if __name__ == "__main__":
    unittest.main()

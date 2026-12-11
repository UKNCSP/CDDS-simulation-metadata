# (C) British Crown Copyright 2026, Met Office.
# Please see LICENSE.md for license details.
import unittest
import os
import requests

from unittest.mock import MagicMock, mock_open, patch

from scripts.common import read_json, get_issue, process_metadata, format_message, get_latest_cdds_release


class TestReadJson(unittest.TestCase):
    def test_read_json(self):
        mock_json = '{"foo": "bar"}'
        with patch("builtins.open", mock_open(read_data=mock_json)):
            result = read_json("mock_json.json")

        self.assertEqual(result, {"foo": "bar"}, "Failed to read source JSON file.")
        self.assertIsInstance(result, dict,
                              f"JSON file content returned as incorrect type, expected dict, got {type(result)}")

    def test_read_list_json(self):
        mock_json = '[{"foo": "bar"}, {"baz": "bing"}]'
        with patch("builtins.open", mock_open(read_data=mock_json)):
            result = read_json("mock_json.json")

        msg = f"JSON file content returned as incorrect type, expected list, got {type(result)}"
        self.assertIsInstance(result, list, msg)


class TestGetIssue(unittest.TestCase):
    def test_get_issue_success(self):
        os.environ = {"ISSUE_BODY": "foo", "ISSUE_NUMBER": "1"}
        expected = {"body": "foo", "number": "1"}
        self.assertEqual(get_issue(), expected, "Failed to extract issue body from environment variable.")

    def test_get_issue_failure(self):
        os.environ = {"ISSUE_TITLE": "bar"}
        expected = {"body": None, "number": None}
        self.assertEqual(get_issue(), expected, "Incorrectly identified issue body when none exists")


class TestProcessMetadata(unittest.TestCase):
    def test_process_metadata(self):
        metadata = [
            ("Base date", "1850-01-01T00:00:00Z"), ("Branch method", "no parent"),
            ("Child branch date", "_No response_"), ("Parent branch date", "_No response_"),
            ("Parent experiment id", "_No response_"), ("Parent activity id (mip)", "_No response_"),
            ("Parent mip era", "_No response_"), ("Parent model id", "_No response_"),
            ("Parent time units", "_No response_"), ("Parent variant label", "_No response_"),
            ("Calendar type", "360_day"), ("Experiment id", "1pctCO2"), ("Institution id", "UKNCSP"),
            ("Activity id (mip)", "CMIP"), ("Mip era", "CMIP7"), ("Variant label", "r1i1p1f1"),
            ("Model id", "UKCM2-0-LL"), ("Start date", "1850"), ("End date", "2100"), ("Mass data class", "crum"),
            ("Mass ensemble member id", "_No response_"), ("Model workflow id", "a-bc123"),
            ("Atmospheric timestep", "1200")
        ]
        expected = {
            "base_date": "1850-01-01T00:00:00Z",
            "branch_method": "no parent",
            "branch_date_in_child": "",
            "branch_date_in_parent": "",
            "parent_experiment_id": "",
            "parent_mip": "",
            "parent_mip_era": "",
            "parent_model_id": "",
            "parent_time_units": "",
            "parent_variant_label": "",
            "calendar": "360_day",
            "experiment_id": "1pctCO2",
            "institution_id": "UKNCSP",
            "mip": "CMIP",
            "mip_era": "CMIP7",
            "variant_label": "r1i1p1f1",
            "model_id": "UKCM2-0-LL",
            "start_date": "1850",
            "end_date": "2100",
            "mass_data_class": "crum",
            "mass_ensemble_member": "",
            "model_workflow_id": "a-bc123",
            "atmos_timestep": "1200"
        }
        result = process_metadata(metadata)
        self.maxDiff = None
        self.assertEqual(result, expected, "Failed to process issue form content into a dictionary.")


class TestFormatMessage(unittest.TestCase):
    def test_format_message(self):
        err_msg_result = format_message({"error_message": "This is an error message"}, "error")
        err_msg_expected = "Error message error: This is an error message."

        warn_msg_result = format_message({"warning_message": "This is an warning message"}, "warning")
        warn_msg_expected = "Warning message warning: This is an warning message."

        self.assertEqual(err_msg_result, err_msg_expected, "Failed to correctly format error message")
        self.assertEqual(warn_msg_result, warn_msg_expected, "Failed to correctly format warning message")


class TestGetLatestCDDSRelease(unittest.TestCase):
    def setUp(self):
        self.mock_response = [{"tag_name": "v4.0.7"}]
        self.expected_version = "v4.0.7"

        return self

    def test_success(self):
        with patch("scripts.common.requests.get") as mock_get:
            mock_get.return_value.json.return_value = self.mock_response
            result = get_latest_cdds_release()

            self.assertEqual(result, self.expected_version)
            mock_get.assert_called_once()

    def test_retry_success_third_attempt(self):
        with patch("scripts.common.requests.get") as mock_get:
            with patch("scripts.common.time.sleep") as mock_sleep:
                # First two calls fail, third call succeeds
                response = MagicMock()
                response.json.return_value = self.mock_response
                timeout = requests.Timeout("Connection timeout")
                mock_get.side_effect = [timeout, timeout, response]
                result = get_latest_cdds_release()

                self.assertEqual(mock_get.call_count, 3)  # Retry thrice
                sleep_calls = mock_sleep.call_args_list
                self.assertEqual(sleep_calls[0][0][0], 1)  # First sleep: 1 second
                self.assertEqual(sleep_calls[1][0][0], 2)  # Second sleep: 2 seconds

    def test_failure(self):
        with patch("scripts.common.requests.get") as mock_get:
            with patch("scripts.common.time.sleep") as mock_sleep:
                mock_get.side_effect = requests.Timeout("Connection timeout")
                with self.assertRaisesRegex(RuntimeError, "Failed to get latest CDDS release"):
                    get_latest_cdds_release()

    def test_failure_403(self):
        with patch("scripts.common.requests.get") as mock_get:
            response = MagicMock()
            response.status_code = 403
            response.headers = {}
            response.raise_for_status.side_effect = requests.exceptions.HTTPError(response=response)
            mock_get.return_value = response
            with self.assertRaises(RuntimeError):
                get_latest_cdds_release()

    def test_retry_exceeds_maximum(self):
        response = requests.Response()
        response.status_code = 403
        response.headers["Retry-After"] = "21"

        with patch("scripts.common.requests.get", return_value=response) as mock_get:
            with patch("scripts.common.time.sleep") as mock_sleep:
                with self.assertRaisesRegex(RuntimeError, "exceeds the 20s maximum"):
                    get_latest_cdds_release()

        mock_get.assert_called_once()
        mock_sleep.assert_not_called()


if __name__ == '__main__':
    unittest.main()

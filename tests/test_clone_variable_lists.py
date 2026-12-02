# (C) British Crown Copyright 2026, Met Office.
# Please see LICENSE.md for license details.
import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch

from scripts import clone_variable_list
from scripts.clone_variable_list import (process_issue_form, validate_workflow_id, identify_variable_list,
                                         construct_target_variable_list_path, construct_target_variable_list, main)


class TestProcessIssueForm(unittest.TestCase):
    def test_process_issue_form(self):
        issue_body = ("### Action\n\nremove clone\n\n"
                      "### Target model workflow ID\n\nu-aa111\n\n"
                      "### Source model workflow ID\n\n_No response_\n")

        self.assertEqual(process_issue_form(issue_body), ("remove clone", "u-aa111", None),
                         msg="Failed to parse issue form.")


class TestValidateWorkflowID(unittest.TestCase):
    def test_validate_workflow_id_success(self):
        validate_workflow_id("u-aa111", "u-ab123")

    def test_validate_rejects_invalid_workflow_ids(self):
        invalid_ids = ("u-a111", "u-abc123", "U-ab123", "u-ab12x", "u-ab1234", "1-ab123")
        for invalid_id in invalid_ids:
            with self.assertRaises(ValueError) as context:
                validate_workflow_id(invalid_id, "a-bc123")
            self.assertIn("Invalid workflow ID structure", str(context.exception),
                          msg=f"Failed to flag invalid workflow ID: {invalid_id}.")


class TestIdentifyVariableList(unittest.TestCase):
    def test_identify_variable_list(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            variable_list = Path(temp_dir) / "u-aa111_1pctCO2_UKCM2-0-LL.txt"
            variable_list.touch()
            with patch.object(clone_variable_list, "VARIABLE_LIST_DIR", Path(temp_dir)):
                self.assertEqual(identify_variable_list("u-aa111"), str(variable_list),
                                 msg="Failed to identify variable list from workflow ID.")

    def test_identify_variable_list_missing(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            with patch.object(clone_variable_list, "VARIABLE_LIST_DIR", Path(temp_dir)):
                with self.assertRaises(ValueError) as context:
                    identify_variable_list("u-missing")
                self.assertIn("Unable to find a variable list for ", str(context.exception),
                              msg="Failed to flag missing variable list.")

    def test_identify_variable_list_ambiguous(self):
        dummy_id = "u-aa111"
        with tempfile.TemporaryDirectory() as temp_dir:
            for name in (f"{dummy_id}_first.txt", f"{dummy_id}_second.txt"):
                (Path(temp_dir) / name).touch()
            with patch.object(clone_variable_list, "VARIABLE_LIST_DIR", Path(temp_dir)):
                with self.assertRaises(ValueError) as context:
                    identify_variable_list(dummy_id)
                self.assertIn("Each workflow should have only one associated variable list.", str(context.exception),
                              msg="Failed to flag multiple variable lists found.")


class TestConstructTargetVariableListPath(unittest.TestCase):
    def test_construct_target_variable_list_path(self):
        dummy_id = "u-aa111"
        with tempfile.TemporaryDirectory() as temp_dir:
            metadata_dir = Path(temp_dir) / "metadata"
            variable_list_dir = Path(temp_dir) / "variable_lists"
            metadata_dir.mkdir()
            (metadata_dir / f"{dummy_id}.cfg").write_text(
                "[metadata]\nmodel_id = UKCM2-0-LL\nexperiment_id = 1pctCO2\n")
            with (patch.object(clone_variable_list, "WORKFLOW_METADATA_DIR", metadata_dir),
                  patch.object(clone_variable_list, "VARIABLE_LIST_DIR", variable_list_dir)):
                result = construct_target_variable_list_path(dummy_id)

        self.assertEqual(result, variable_list_dir / f"{dummy_id}_1pctCO2_UKCM2-0-LL.txt",
                         msg="Failed to construct path to target variable list.")

    def test_construct_target_variable_list_path_missing_metadata(self):
        dummy_id = "u-missing"
        with tempfile.TemporaryDirectory() as temp_dir:
            with patch.object(clone_variable_list, "WORKFLOW_METADATA_DIR", Path(temp_dir)):
                with self.assertRaises(ValueError) as context:
                    construct_target_variable_list_path(dummy_id)
                expected = f"The metadata configuration file for the target workflow {dummy_id} could not be found."
                self.assertIn(expected, str(context.exception),
                              msg="Failed to flag missing metadata configuration file.")

    def test_construct_target_variable_list_path_missing_required_fields(self):
        dummy_id = "u-aa111"
        with tempfile.TemporaryDirectory() as temp_dir:
            metadata_dir = Path(temp_dir)
            (metadata_dir / f"{dummy_id}.cfg").write_text("[metadata]\nmodel_id = UKCM2-0-LL\n")
            with patch.object(clone_variable_list, "WORKFLOW_METADATA_DIR", metadata_dir):
                with self.assertRaises(ValueError) as context:
                    construct_target_variable_list_path(dummy_id)
                self.assertIn("Unable to identify the model or experiment", str(context.exception),
                              msg="Failed to flag missing key fields from the metadata config.")


class TestConstructTargetVariableList(unittest.TestCase):
    def test_construct_target_variable_list(self):
        dummy_id = "u-bb222"
        with tempfile.TemporaryDirectory() as temp_dir:
            source_list = Path(temp_dir) / "source.txt"
            source_list.write_text("# existing header\n#keep-without-space\n# comment\nvariable_a\n\n")
            with patch("scripts.clone_variable_list.datetime") as mock_datetime:
                mock_datetime.today.return_value.strftime.return_value = "2026-01-02"
                result = construct_target_variable_list(str(source_list), dummy_id, 42)

        expected = [
            f"# WARNING: This variable list was cloned from {dummy_id} on 2026-01-02 at the request of "
            "CDDS-simulation-metadata issue #42\n",
            "# WARNING: This variable list may not accurately reperesent the variables present in the data request.\n",
            "# Note: only global variables are currently producible by CDDS\n",
            "#keep-without-space\n",
            "variable_a\n",
            "\n"
        ]
        self.assertEqual(result, expected, msg="Failed to construct target variable list with new header")

    def test_construct_target_variable_list_rejects_clone_source(self):
        dummy_id = "u-aa111"
        with tempfile.TemporaryDirectory() as temp_dir:
            source_list = Path(temp_dir) / "source.txt"
            source_list.write_text("# WARNING: This variable list was cloned from another workflow\nvariable_a\n")
            with self.assertRaises(RuntimeError) as context:
                construct_target_variable_list(str(source_list), dummy_id, 42)
            expected = f"The requested source variable list {dummy_id} is a clone of another list."
            self.assertIn(expected, str(context.exception),
                          msg="Failed to identify attempt to clone from an already cloned list")

    def test_construct_target_variable_list_rejects_empty_source(self):
        dummy_id = "u-aa111"
        with tempfile.TemporaryDirectory() as temp_dir:
            source_list = Path(temp_dir) / "source.txt"
            source_list.write_text("# header only\n# another comment\n")
            with self.assertRaises(RuntimeError) as context:
                construct_target_variable_list(str(source_list), dummy_id, 42)
            expected = f"The requested source variable list {dummy_id} is empty and does not contain any variables."
            self.assertIn(expected, str(context.exception), msg="Failed to flag empty source variable list.")


class TestMain(unittest.TestCase):

    def test_main_clone(self):
        issue = {
            "body": ("### Action\n\nclone\n\n"
                     "### Target model workflow ID\n\nu-aa111\n\n"
                     "### Source model workflow ID\n\nu-ab123\n"),
            "number": 42,
        }
        with tempfile.TemporaryDirectory() as temp_dir:
            source_list = Path(temp_dir) / "source.txt"
            source_list.write_text("# source header\nvariable_a\n")
            target_list = Path(temp_dir) / "target.txt"
            target_list.write_text("# existing header\n")

            with (patch.object(clone_variable_list, "get_issue", return_value=issue),
                  patch.object(clone_variable_list, "identify_variable_list", return_value=str(source_list)),
                  patch.object(clone_variable_list, "construct_target_variable_list_path", return_value=target_list)):
                clone_variable_list.main()
            result = target_list.read_text()

        self.assertIn("# WARNING: This variable list was cloned from u-ab123", result)
        self.assertIn("variable_a\n", result)

    def test_main_remove_clone(self):
        issue = {
            "body": ("### Action\n\nremove clone\n\n"
                     "### Target model workflow ID\n\nu-aa111\n\n"
                     "### Source model workflow ID\n\n_No response_\n"),
            "number": 42,
        }
        with tempfile.TemporaryDirectory() as temp_dir:
            target_list = Path(temp_dir) / "target.txt"
            target_list.write_text("# WARNING: This variable list was cloned from u-ab123\nvariable_a\n")

            with (patch.object(clone_variable_list, "get_issue", return_value=issue),
                  patch.object(clone_variable_list, "identify_variable_list", return_value=str(target_list))):
                clone_variable_list.main()

            result = target_list.read_text().splitlines(keepends=True)

        self.assertEqual(result, clone_variable_list.CLONE_REMOVAL_HEADER)


if __name__ == "__main__":
    unittest.main()

# (C) British Crown Copyright 2026, Met Office.
# Please see LICENSE.md for license details.
import unittest
import argparse

from unittest.mock import patch

from scripts.edit_known_issues import (get_valid_experiment_ids, validate_input, check_existance, append_to_issues_dict,
                                       remove_from_issues_dict)

dummy_list = ["foo", "bar", "bing"]


class TestGetValidExperimentIDS(unittest.TestCase):

    @patch("scripts.edit_known_issues.read_json", return_value={"Header": {"Experiments included": dummy_list}})
    def test_get_valid_experiment_ids(self, mock_read_json):
        self.assertEqual(get_valid_experiment_ids(), dummy_list)


class TestValidateInput(unittest.TestCase):
    def setUp(self):
        self.model = "UKCM2-0-LL"
        self.experiment = "1pctCO2"
        self.variant = "r1i1p1f1"
        self.valid_experiments = ["1pctCO2", "piControl"]

        return self

    def test_success(self):
        self.assertEqual(validate_input(self.model, self.experiment, self.variant, self.valid_experiments), None)

    def test_invalid_model(self):
        self.model = "invalid"
        with self.assertRaises(ValueError) as context:
            validate_input(self.model, self.experiment, self.variant, self.valid_experiments)
        self.assertEqual(str(context.exception), f"Invalid model '{self.model}'.",
                         msg="Failed to recognised invalid model.")

    def test_invalid_experiment(self):
        self.experiment = "invalid"
        with self.assertRaises(ValueError) as context:
            validate_input(self.model, self.experiment, self.variant, self.valid_experiments)
        self.assertEqual(str(context.exception), f"Invalid experiment '{self.experiment}'.",
                         msg="Failed to identify invalid experiment.")

    def test_invalid_variant(self):
        self.variant = "invalid"
        with self.assertRaises(ValueError) as context:
            validate_input(self.model, self.experiment, self.variant, self.valid_experiments)
        expected_err_msg = f"Invalid input value. Variant label '{self.variant}' does not follow the expected format."
        self.assertEqual(str(context.exception), expected_err_msg,
                         msg="Failed to identify invalid variant label.")


class TestCheckExistance(unittest.TestCase):
    def setUp(self):
        self.source_dict = {"UKCM2-0-LL": {"1pctCO2": {"r1i1p1f1": {"atmos/tas_tavg-u-h2m-u@mon": "comment"}}}}
        self.model = "UKCM2-0-LL"
        self.experiment = "1pctCO2"
        self.variant = "r1i1p1f1"
        self.variable = "atmos/tas_tavg-u-h2m-u@mon"

        return self

    def test_exists(self):
        self.assertTrue(check_existance(self.source_dict, self.model, self.experiment, self.variant, self.variable))

    def test_not_exists(self):
        self.assertFalse(check_existance(self.source_dict, self.model, self.experiment, self.variant, "bing"))


class TestAppendToIssues(unittest.TestCase):
    def setUp(self):
        self.source_dict = {"UKCM2-0-LL": {"1pctCO2": {"r1i1p1f1": {"atmos/tas_tavg-u-h2m-u@mon": "comment"}}}}
        self.model = "UKCM2-0-LL"
        self.experiment = "1pctCO2"
        self.variant = "r1i1p1f1"
        self.variable = "atmos/tas_tavg-u-h2m-u@mon"
        self.comment = "Missing STASH in suite"

        return self

    def test_new_model(self):
        new_model = "UKESM1-3-LL"
        expected_output = {
            "UKCM2-0-LL": {"1pctCO2": {"r1i1p1f1": {"atmos/tas_tavg-u-h2m-u@mon": "comment"}}},
            "UKESM1-3-LL": {"1pctCO2": {"r1i1p1f1": {"atmos/tas_tavg-u-h2m-u@mon": "Missing STASH in suite"}}}
        }
        result = append_to_issues_dict(self.source_dict, new_model, self.experiment, self.variant, self.variable,
                                       self.comment)
        self.assertEqual(result, expected_output, msg="Failed to append new model to known issues.")

    def test_new_experiment(self):
        new_experiment = "piControl"
        expected_output = {
            "UKCM2-0-LL": {"1pctCO2": {"r1i1p1f1": {"atmos/tas_tavg-u-h2m-u@mon": "comment"}},
                           "piControl": {"r1i1p1f1": {"atmos/tas_tavg-u-h2m-u@mon": "Missing STASH in suite"}}
            },
        }
        result = append_to_issues_dict(self.source_dict, self.model, new_experiment, self.variant, self.variable,
                                       self.comment)
        self.assertEqual(result, expected_output, msg="Failed to append new experiment to known issues.")

    def test_new_variant(self):
        new_variant = "r2i1p1f1"
        expected_output = {
            "UKCM2-0-LL": {"1pctCO2": {"r1i1p1f1": {"atmos/tas_tavg-u-h2m-u@mon": "comment"},
                                       "r2i1p1f1": {"atmos/tas_tavg-u-h2m-u@mon": "Missing STASH in suite"}}}
        }
        result = append_to_issues_dict(self.source_dict, self.model, self.experiment, new_variant, self.variable,
                                       self.comment)
        self.assertEqual(result, expected_output, msg="Failed to append new variant to known issues.")

    def test_new_variable(self):
        new_variable = "atmos/tas_tavg-u-h2m-u@day"
        expected_output = {
            "UKCM2-0-LL": {"1pctCO2": {"r1i1p1f1": {"atmos/tas_tavg-u-h2m-u@mon": "comment",
                                                    "atmos/tas_tavg-u-h2m-u@day": "Missing STASH in suite"}}
            }
        }
        result = append_to_issues_dict(self.source_dict, self.model, self.experiment, self.variant, new_variable,
                                       self.comment)
        self.assertEqual(result, expected_output)


class TestRemoveFromIssues(unittest.TestCase):
    def test_remove(self):
        source_dict = {
            "UKCM2-0-LL": {"1pctCO2": {"r1i1p1f1": {"atmos/tas_tavg-u-h2m-u@mon": "comment",
                                                    "atmos/tas_tavg-u-h2m-u@day": "comment"}}}
        }
        model = "UKCM2-0-LL"
        experiment = "1pctCO2"
        variant = "r1i1p1f1"
        variable = "atmos/tas_tavg-u-h2m-u@mon"

        expected_output = {
            "UKCM2-0-LL": {"1pctCO2": {"r1i1p1f1": {"atmos/tas_tavg-u-h2m-u@day": "comment"}}}
        }
        result = remove_from_issues_dict(source_dict, model, experiment, variant, variable)
        self.assertEqual(result, expected_output, msg="Failed to remove variable from known issues.")


if __name__ == "__main__":
    unittest.main()

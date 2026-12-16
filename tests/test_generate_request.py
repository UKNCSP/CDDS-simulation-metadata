# (C) British Crown Copyright 2026, Met Office.
# Please see LICENSE.md for license details.

import unittest
import os
import configparser
from pathlib import Path
from datetime import datetime
from unittest.mock import mock_open, patch

from scripts.generate_request import (REQUEST_TEMPLATE, process_issue_form, identify_mip_convert_plugin, update_request,
                                      construct_variable_list_path, manage_inventory_check, override_timerange,
                                      validate_time_override, validate_request, write_request)
from scripts.constants import DR_VERSION


class TestProcessIssueForm(unittest.TestCase):
    def test_process_issue_form(self):
        os.environ = {
            'ISSUE_BODY': ('### Model Workflow ID\n\nu-eb840\n\n### Request Type\n\nStandard Met Office Request\n\n'
                           '### Streams\n\nap4\n\n### Package Name\n\nround-1')
        }
        result = process_issue_form()
        expected = {'model_workflow_id': 'u-eb840',
                    'request_type': 'Standard Met Office Request',
                    'streams': 'ap4',
                    'package_name': 'round-1'}
        self.assertEqual(result, expected, "Failed to process request creation issue form.")


class TestIdentifyMIPPlugin(unittest.TestCase):
    def setUp(self):
        self.config = configparser.ConfigParser()
        self.config["metadata"] = {}
        return self

    def test_identify_mip_convert_plugin_ukcm2(self):
        self.config["metadata"] = {"model_id": "UKCM2-0-LL"}
        result = identify_mip_convert_plugin(self.config["metadata"])
        self.assertEqual(result, "UKCM2", "Failed to correctly identify `ukcm2` plugin")

    def test_identify_mip_convert_plugin_ukcm2a(self):
        self.config["metadata"] = {"model_id": "UKCM2a-0-HH"}
        result = identify_mip_convert_plugin(self.config["metadata"])
        self.assertEqual(result, "UKCM2", "Failed to correctly identify `ukcm2` plugin")

    def test_identify_mip_convert_plugin_ukesm(self):
        self.config["metadata"] = {"model_id": "UKESM1-3-LL"}
        result = identify_mip_convert_plugin(self.config["metadata"])
        self.assertEqual(result, "UKESM1p3", "Failed to correctly identify `ukesm1p3` plugin")

    def test_identify_mip_convert_plugin_hadgem(self):
        self.config["metadata"] = {"model_id": "HadGEM3-GC31-MM"}
        result = identify_mip_convert_plugin(self.config["metadata"])
        self.assertEqual(result, "UKESM1p3", "Failed to correctly identify `HadGEM3` plugin")

    def test_identify_mip_convert_plugin_unrecognised(self):
        self.config["metadata"] = {"model_id": "foo"}
        with self.assertRaises(RuntimeError):
            identify_mip_convert_plugin(self.config["metadata"])


class TestUpdateRequest(unittest.TestCase):
    def setUp(self):
        self.config = configparser.ConfigParser()
        self.config["metadata"] = {
            'base_date': '1850-01-01T00:00:00Z',
            'branch_date_in_child': '',
            'branch_date_in_parent': '',
            'branch_method': 'no parent',
            'calendar': '360_day',
            'experiment_id': '1pctCO2',
            'institution_id': 'UKNCSP',
            'mip': 'CMIP',
            'mip_era': 'CMIP7',
            'model_id': 'UKCM2-0-LL',
            'parent_experiment_id': '',
            'parent_mip': '',
            'parent_mip_era': '',
            'parent_model_id': '',
            'parent_time_units': '',
            'parent_variant_label': '',
            'variant_label': 'r1i1p1f1'
        }
        self.config["data"] = {
            'end_date': '2100',
            'mass_data_class': 'crum',
            'mass_ensemble_member': '',
            'model_workflow_id': 'a-bc123',
            'start_date': '1850'
        }
        self.config["misc"] = {
            'atmos_timestep': '1200'
        }

        self.issue_info = {
            'model_workflow_id': 'a-bc123',
            'request_type': 'Standard Met Office Request',
            'streams': 'ap4',
            'package_name': 'round-1',
            'inventory_check': 'True'
        }

        self.errors = []

        return self

    def test_update_request(self):
        result = update_request(REQUEST_TEMPLATE, self.config, self.issue_info, self.errors)
        expected = {
            'metadata': {
                'base_date': '1850-01-01T00:00:00Z',
                'branch_date_in_child': '',
                'branch_date_in_parent': '',
                'branch_method': 'no parent',
                'calendar': '360_day',
                'experiment_id': '1pctCO2',
                'institution_id': 'UKNCSP',
                'license': 'CC-BY-4.0',
                'mip': 'CMIP',
                'mip_era': 'CMIP7',
                'model_id': 'UKCM2-0-LL',
                'parent_experiment_id': '',
                'parent_mip': '',
                'parent_mip_era': '',
                'parent_model_id': '',
                'parent_time_units': '',
                'parent_variant_label': '',
                'variant_label': 'r1i1p1f1'},
            'common': {
                'external_plugin': '',
                'external_plugin_location': '',
                'log_level': 'INFO',
                'mip_table_dir': '$CDDS_ETC/mip_tables/CMIP7/DR-1.2.2.6-v1.0.1',
                'mode': 'strict',
                'package': 'round-1',
                'root_ancil_dir': '$CDDS_ETC/ancil/',
                'root_data_dir': '$CDDS_DATA/$USER/data',
                'root_hybrid_heights_dir': '$CDDS_ETC/vertical_coordinates/',
                'root_proc_dir': '$CDDS_DATA/$USER/proc',
                'root_replacement_coordinates_dir': '$CDDS_ETC/horizontal_coordinates/',
                'sites_file': '$CDDS_ETC/cfmip2/cfmip2-sites-orog.txt',
                'standard_names_dir': '$CDDS_ETC/standard_names/',
                'standard_names_version': '93',
                'workflow_basename': 'UKCM2-0-LL_1pctCO2_r1i1p1f1_round-1'},
            'conversion': {
                'continue_if_mip_convert_failed': 'False',
                'cylc_args': '-v',
                'mip_convert_plugin': 'UKCM2',
                'skip_archive': 'False',
                'skip_configure': 'False',
                'skip_extract': 'False',
                'skip_extract_validation': 'False',
                'skip_qc': 'False'},
            'data': {
                'data_version': f"v{datetime.today().strftime('%Y%m%d')}",
                'end_date': '2100',
                'mass_data_class': 'crum',
                'mass_ensemble_member': '',
                'model_workflow_id': 'a-bc123',
                'output_mass_root': 'moose:/adhoc/projects/cdds',
                'output_mass_suffix': 'production',
                'start_date': '1850',
                'streams': 'ap4',
                'variable_list_file': '<UPDATE_WITH_PATH>/variables/v1.2.2.5/a-bc123_1pctCO2_UKCM2-0-LL.txt'},
            'inventory': {'inventory_check': 'True'},
            'misc': {'atmos_timestep': '1200'},
            'netcdf_global_attributes': {
                'data_specs_version': 'MIP-DS7.1.0.0',
                'drs_specs': 'MIP-DRS7',
                'region': 'glb'}
        }
        self.assertEqual(result, expected, "Failed to update request from metadata config file.")

    def test_construct_variable_list(self):
        expected = f"variables/v{DR_VERSION}/a-bc123_1pctCO2_UKCM2-0-LL.txt"
        self.assertEqual(construct_variable_list_path(self.config), expected,
                         msg="Failed to construct variable list path")

    def test_manage_inventory_check_jasmin(self):
        issue_info = {"request_type": "JASMIN request", "inventory_check": "False"}
        request = {'inventory': {'inventory_check': 'True'}}
        updated_request = manage_inventory_check(issue_info, request)

        self.assertEqual(updated_request.get('inventory').get('inventory_check'), 'False',
                         msg="Failed to disable inventory check for a JASMIN request")

    def test_manage_inventory_check_jasmin(self):
        issue_info = {"request_type": "Standard Met Office Request", "inventory_check": "True"}
        request = {'inventory': {'inventory_check': 'True'}}
        updated_request = manage_inventory_check(issue_info, request)

        self.assertEqual(updated_request.get('inventory').get('inventory_check'), 'True',
                         msg="Failed to apply inventory check choice to a standard Met Office request")

    def test_override_time_range(self):
        request = {
            'metadata': {'calendar': '360_day', 'base_date': '1850-01-01T00:00:00Z'},
            'data': {'start_date': '1850-01-01T00:00:00Z', 'end_date': '2100-01-01T00:00:00Z'}
        }
        issue_info = {"start_date_override": "1900-01-01T00:00:00Z", "end_date_override": "2000-01-01T00:00:00Z"}
        request = override_timerange(issue_info, request, self.errors)

        self.assertEqual(request['data']['start_date'], '1900-01-01T00:00:00Z')
        self.assertEqual(request['data']['end_date'], '2000-01-01T00:00:00Z')

    def test_validate_time_override_success(self):
        calendar = '360_day'
        override = "1900-01-01T00:00:00Z"
        registered_time_range = ("1850-01-01T00:00:00Z", "2100-01-01T00:00:00Z")
        base_date = '1850-01-01T00:00:00Z'
        key = 'start_date'

        result = validate_time_override(calendar, override, registered_time_range, base_date, key, self.errors)
        self.assertEqual(result, override, msg="Failed to validate time override")
        self.assertEqual(self.errors, [], msg="Unexpected errors identified when validating time override")

    def test_validate_time_override_invalid_format(self):
        calendar = '360_day'
        override = "1900-01-00"
        registered_time_range = ("1850-01-01T00:00:00Z", "2100-01-01T00:00:00Z")
        base_date = '1850-01-01T00:00:00Z'
        key = 'start_date'

        validate_time_override(calendar, override, registered_time_range, base_date, key, self.errors)
        self.assertEqual(self.errors, [f"Invalid datetime format for overriding {key} '{override}'."],
                         msg="Failed to flag invalid datetime override format.")

    def test_validate_time_override_beyond_registered_bounds(self):
        calendar = '360_day'
        override = "2150-01-01T00:00:00Z"
        registered_time_range = ("1850-01-01T00:00:00Z", "2100-01-01T00:00:00Z")
        base_date = '1850-01-01T00:00:00Z'
        key = 'end_date'

        validate_time_override(calendar, override, registered_time_range, base_date, key, self.errors)
        expected_msg = (f"{key} must be within the registered time range "
                        f"'{registered_time_range[0]} - {registered_time_range[1]}'")
        self.assertEqual(self.errors, [expected_msg], msg="Failed to flag out of bounds datetime override")


class TestValidateRequest(unittest.TestCase):
    def setUp(self):
        self.request = {
            'metadata': {
                'base_date': '1850-01-01T00:00:00Z',
                'branch_date_in_child': '',
                'branch_date_in_parent': '',
                'branch_method': 'standard',
                'calendar': '360_day',
                'experiment_id': '1pctCO2',
                'institution_id': 'UKNCSP',
                'license': 'CC-BY-4.0',
                'mip': 'CMIP',
                'mip_era': 'CMIP7',
                'model_id': 'UKCM2-0-LL',
                'parent_experiment_id': 'piControl',
                'parent_mip': 'CMIP',
                'parent_mip_era': 'CMIP7',
                'parent_model_id': 'UKCM2-0-LL',
                'parent_time_units': 'days since 1850-01-01',
                'parent_variant_label': 'r1i1p1f1',
                'variant_label': 'r1i1p1f1'},
            'common': {
                'external_plugin': '',
                'external_plugin_location': '',
                'log_level': 'INFO',
                'mip_table_dir': '$CDDS_ETC/mip_tables/CMIP7/DR-1.2.2.5-v1.0.2',
                'mode': 'strict',
                'package': 'round-1',
                'root_ancil_dir': '$CDDS_ETC/ancil/',
                'root_data_dir': '$CDDS_DATA/$USER/data',
                'root_hybrid_heights_dir': '$CDDS_ETC/vertical_coordinates/',
                'root_proc_dir': '$CDDS_DATA/$USER/proc',
                'root_replacement_coordinates_dir': '$CDDS_ETC/horizontal_coordinates/',
                'sites_file': '$CDDS_ETC/cfmip2/cfmip2-sites-orog.txt',
                'standard_names_dir': '$CDDS_ETC/standard_names/',
                'standard_names_version': '93',
                'workflow_basename': 'UKCM2-0-LL_1pctCO2_r1i1p1f1_round-1'},
            'conversion': {
                'continue_if_mip_convert_failed': 'False',
                'cylc_args': '-v',
                'mip_convert_plugin': 'UKCM2',
                'skip_archive': 'False',
                'skip_configure': 'False',
                'skip_extract': 'False',
                'skip_extract_validation': 'False',
                'skip_qc': 'False'},
            'data': {
                'data_version': 'v20261102',
                'end_date': '2100',
                'mass_data_class': 'crum',
                'mass_ensemble_member': '',
                'model_workflow_id': 'a-bc123',
                'output_mass_root': 'moose:/adhoc/projects/cdds',
                'output_mass_suffix': 'production',
                'start_date': '1850',
                'streams': 'ap4',
                'variable_list_file': '<UPDATE_WITH_PATH>/variables/v1.2.2.5/a-bc123_1pctCO2_UKCM2-0-LL.txt'},
            'inventory': {'inventory_check': ''},
            'misc': {'atmos_timestep': '1200'},
            'netcdf_global_attributes': {
                'data_specs_version': 'MIP-DS7.1.0.0',
                'drs_specs': 'MIP-DRS7',
                'region': 'glb'}
        }
        self.errors = []

        return self

    def test_validate_request_success(self):
        validate_request(self.request, self.errors)
        self.assertEqual(self.errors, [], msg="Incorrectly flagged valid request as invalid")

    def test_validate_request_experiment_failure(self):
        # Tests for invalid institution, license and experiment id.
        self.request["metadata"]["institution_id"] = "foo"
        self.request["metadata"]["license"] = "bar"
        self.request["metadata"]["experiment_id"] = "baz"
        expected_err_msg = ("Unable to locate experiment id against cvs, unable to continue validation:\n"
                            "['institution_id could not be found in the cvs', 'license does not match one of the "
                            "expected values given in the cvs', 'experiment id could not be found in the cvs']")
        with self.assertRaises(RuntimeError) as context:
            validate_request(self.request, [])
        self.assertEqual(str(context.exception), expected_err_msg)

    def test_validate_request_mip_failure(self):
        # Tests for invalid mip on a no parent branching method
        self.request["metadata"]["mip"] = "foo"
        expected_err_msg = "mip does not match one of the expected values given in the cvs"

        validate_request(self.request, self.errors)
        self.assertEqual(self.errors, [expected_err_msg], msg="Failed to flag invalid mip")

    def test_validate_request_no_parent_failure(self):
        # Tests for invalid parent branching information
        self.request["metadata"]["parent_experiment_id"] = "foo"
        self.request["metadata"]["parent_mip"] = "bar"
        expected_err_msg = ["parent experiment id does not match one of the expected values given in the cvs",
                            "parent mip does not match one of the expected values given in the cvs"]

        validate_request(self.request, self.errors)
        self.assertEqual(self.errors, expected_err_msg, "Failed to flag invalid parent info")


class TestWriteRequest(unittest.TestCase):
    def setUp(self):
        self.config = configparser.ConfigParser()
        self.config["data"] = {"mass_ensemble_member": "", "model_workflow_id": "u-ab123"}
        self.request = {"common": {"package": "round-1"}, "metadata": {"experiment_id": "1pctCO2"}}
        self.release = "v4.0.8"

        return self

    def test_write_request_crum(self):
        mocked_open = mock_open()
        with patch("builtins.open", mocked_open):
            filename = write_request("mo", self.config["data"], self.request, [], self.release)

        # Confirm that the expected filename is returned.
        self.assertEqual(filename, "mo_request_u-ab123_round-1.cfg")

        # Confirm that the file was opened and written.
        mocked_open.assert_called_once_with(Path("requests") / filename, "w")
        self.assertTrue(mocked_open().write.called)

    def test_write_request_ens(self):
        self.config["data"]["mass_ensemble_member"] = "an-id"
        mocked_open = mock_open()
        with patch("builtins.open", mocked_open):
            filename = write_request("mo", self.config["data"], self.request, [], self.release)

        # Confirm that the expected filename is returned.
        self.assertEqual(filename, "mo_request_u-ab123_an-id_round-1.cfg")

        # Confirm that the file was opened and written.
        mocked_open.assert_called_once_with(Path("requests") / filename, "w")
        self.assertTrue(mocked_open().write.called)

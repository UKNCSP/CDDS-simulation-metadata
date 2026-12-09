# (C) British Crown Copyright 2026, Met Office.
# Please see LICENSE.md for license details.
"""Command line tool to append or remove an item to/from the known issues dictionary used for CMIP7 variables. The use
of this tool can be requested by a user through filling out the issue form
'.github/ISSUE_TEMPLATE/request_change_to_known_issues.yml'.

Note that input is taken from the user during script execution to confirm if the selection is to be added or removed
from the known issues dictionary.

Example command line usage: 'python scripts/edit_known_issues.py --instruction append --source-id UKESM1
--experiment-id 1pctCO2 --variant-label "*" --variable atmos/tas_tavg-h2m-hxy-u@day --comment "Garbled data"'.

Here, "*" is used as a wildcard indicator meaning all. This is explained more carefully in arg_parser().
"""

import argparse
import json
import sys
import re

from difflib import get_close_matches

from common import read_json, get_issue
from constants import MAPPINGS_FILE_LOCATION, DR_FILE_LOCATION, KNOWN_ISSUES_DICT_FILE_LOCATION


def arg_parser() -> argparse.Namespace:
    """Creates an argument parser to take user inputs from the command line.

    Returns
    -------
    argparse.Namespace
        The argument parser to handle source file paths.
    """
    parser = argparse.ArgumentParser(description=("This is a command line tool to append or remove an item from the "
                                                  "known_issues.json file."))

    parser.add_argument("--instruction", choices=("append", "remove"),
                        help="Append or remove the variable from the known issues.")
    parser.add_argument("--source-id", help="The source id.")
    parser.add_argument("--experiment-id", help=("The experiment id. To append to ALL experiment IDs, input '*' upon "
                                                 "triggering the script."))
    parser.add_argument("--variant-label", help=("The variant_label. To append to ALL variant labels, input '*' upon "
                                                 "triggering the script."))
    parser.add_argument("--variable", help="The variable.")
    parser.add_argument("--comment", help="A brief explanation of the issue with the variable.")

    if len(sys.argv) == 1:
        return None
    elif len(sys.argv) < 7:
        raise ValueError("Missing required arguments. Expected --instruction, --source-id, --experiment-id, "
                         "--variant-label, --variable and --comment.")

    return parser.parse_args()


def get_valid_source_ids() -> set:
    """Returns a set of all valid source IDs (also known as models) from the mappings file in reference information.

    Returns
    -------
    set
        A unique set of all valid source IDs.
    """
    valid_source_ids = set()
    mappings = read_json(MAPPINGS_FILE_LOCATION)
    for dictionary in mappings:
        for model in dictionary["models_in_stash"]:
            valid_source_ids.add(model)
    return valid_source_ids


def get_valid_experiment_ids() -> list:
    """ Returns a list of all valid experiment IDs from the data request information file in reference information.

    Returns
    -------
    list
        A list of all valid experiment IDs.
    """
    data_req_info = read_json(DR_FILE_LOCATION)
    valid_experiment_ids = data_req_info["Header"]["Experiments included"]

    return valid_experiment_ids


def verify_user_input(args: argparse.Namespace) -> None:
    """Verifies the user input for source id, experiment id and variant label against a list of valid values or regular
    expressions. If an exact match is not found then a closest match suggestion is given to the user.

    Parameters
    ----------
    args: argparse.Namespace
        The argument parser.

    Raises
    ------
    ValueError
        If an invalid entry is provided as an argument by the user.
    """
    user_inputs = [args.source_id, args.experiment_id]
    valid_inputs = get_valid_experiment_ids() + list(get_valid_source_ids())

    # Confirm that source id and experiment id are recognised and valid
    for user_input in user_inputs:
        if user_input not in valid_inputs:
            guess = get_close_matches(user_input, valid_inputs)
            std_msg = f"'{user_input}' not recognised."
            msg = f"'{user_input}' not recognised, did you mean '{guess[0]}'?" if guess else std_msg
            raise ValueError(f"Invalid input value. {msg}")

    # Confirm that the variant label matches the expected regular expression
    regex_check = re.search(r"^(r\d+)(i\d+[a-e]{0,1})(p\d+)(f\d+)$", args.variant_label)
    if args.variant_label != "*" and regex_check is None:
        raise ValueError(f"Invalid input value. Variant label '{args.variant_label}' does not follow the expected "
                         "format.")


def check_if_input_already_exists(source_dict: dict, args: argparse.Namespace) -> int:
    """Checks if the entry already exists and hence is a known issue. If the entry already exists the script returns an
    exit code 1 and 0 if it does not. This is used later to determine if the requested add or remove action is possible.

    Parameters
    ----------
    source_dict: dict
        The dictionary of known issues.
    args: argparse.Namespace
        The argument parser.

    Returns
    -------
    int:
        Returns 1 if the entry already exists and 0 if it does not.
    """
    if args.source_id in source_dict.keys():
        source_id_dict = source_dict[args.source_id]
        if args.experiment_id in source_id_dict.keys():
            exp_dict = source_id_dict[args.experiment_id]
            if args.variant_label in exp_dict.keys() and args.variable in exp_dict[args.variant_label]:
                return 1

    return 0


def append_to_issues_dict(source_dict: dict, args: argparse.Namespace) -> dict:
    """Adds the new entry to the issues dictionary.

    Parameters
    ----------
    source_dict: dict
        The dictionary of known issues.
    args: argparse.Namespace
        The argument parser.

    Returns
    -------
    dict
        The updated dictionary with the new entry.
    """
    if args.source_id not in source_dict.keys():
        source_dict[args.source_id] = {}
    if args.experiment_id not in source_dict[args.source_id].keys():
        source_dict[args.source_id][args.experiment_id] = {}
    if args.variant_label not in source_dict[args.source_id][args.experiment_id].keys():
        source_dict[args.source_id][args.experiment_id][args.variant_label] = {}

    variable_list = source_dict[args.source_id][args.experiment_id][args.variant_label]
    variable_list[args.variable] = args.comment

    return source_dict


def remove_from_issues_dict(source_dict: dict, args: argparse.Namespace) -> dict:
    """Deletes the input entry from the known issues JSON.

    Parameters
    ----------
    source_dict: dict
        The dictionary of known issues.
    args: argparse.Namespace
        The argument parser.

    Returns
    -------
    dict
        The updated dictionary after removing the entry.
    """
    source_dict[args.source_id][args.experiment_id][args.variant_label].remove(args.variable)

    return source_dict


def main():
    """Holds the main body of the script"""
    args = arg_parser()
    if not args:
        print("No command line arguments provided, using issue body...")
        # issue_body = get_issue()['body']
        with open("issue.txt", "r") as f:
            issue_body = f.read()
        if not issue_body:
            raise RuntimeError("No command line arguments or issue body found.")

        try:
            changes_dict = json.loads(issue_body)
        except json.JSONDecodeError:
            raise RuntimeError("Issue body is not valid JSON.")
    else:
        verify_user_input(args)

    source_dict = read_json(KNOWN_ISSUES_DICT_FILE_LOCATION)
    existance = check_if_input_already_exists(source_dict, args)

    if args.instruction == "append":
        if existance == 0:
            updated_dict = append_to_issues_dict(source_dict, args)
            print("\nEntry successfully added")
        elif existance == 1:
            print("\nThis entry does not exist and hence cannot be deleted.")
            sys.exit()

    elif args.instruction == "remove":
        if existance == 1:
            updated_dict = remove_from_issues_dict(source_dict, args)
            print("\nEntry successfully deleted")
        elif existance == 0:
            print("\nThis entry does not exist and hence cannot be deleted.")
            sys.exit()

    with open(KNOWN_ISSUES_DICT_FILE_LOCATION, "w") as outfile:
        json.dump(updated_dict, outfile, indent=4)


if __name__ == "__main__":
    main()

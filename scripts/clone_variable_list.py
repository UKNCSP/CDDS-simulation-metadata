# (C) British Crown Copyright 2026, Met Office.
# Please see LICENSE.md for license details.
"""This script takes the body of the issue form 'Clone Variable List' and uses its content to generate a
 Copy the variable list from a source workflow to a target workflow, or remove an existing clone.

 NOTE: This script is the backbone of '.github/workflows/clone_variable_list.yml' and relies upon
'.github/ISSUE_TEMPLATE/clone_variable_list.yml'. Changes to any of these files may result in errors in the others.
"""

import re
import glob
import configparser

from pathlib import Path
from datetime import datetime

from common import get_issue
from constants import WORKFLOW_METADATA_DIR, VARIABLE_LIST_DIR

CLONE_REMOVAL_HEADER = [
    "# NOTE: This variable list was previously cloned from another workflow. This clone has since been removed.\n",
    "# To add a new clone, please fill out the issue form here "
    "https://github.com/UKNCSP/CDDS-simulation-metadata/issues/new?template=clone_variable_list.yml \n",
    "# To attempt to generate a variable list from the current data request, please ask a member of the CDDS team to "
    "trigger the `update_all_variable_lists` action.\n"
]


def process_issue_form(issue_body: str) -> tuple:
    """Process the issue form content to extract the action, target workflow ID and source workflow ID.

    Parameters
    ----------
    issue_body : str
        The body of the issue form.

    Returns
    -------
    tuple
        action (`clone` or `remove_clone`), target workflow id, source workflow id
    """
    form_content = {}
    # Process and clean the issue body into a dictionary of field and input
    match = re.findall(r"### (.+?)\n\s*\n?(.+)", issue_body)
    for field, value in set(match):
        clean = field.strip().lower().replace(" ", "_")
        value = value.strip()
        form_content[clean] = None if value in ("", "_No response_") else value

    action = form_content.get("action")
    target = form_content.get("target_model_workflow_id")
    source = form_content.get("source_model_workflow_id")

    return action, target, source


def validate_workflow_id(target, source):
    for workflow_id in (target, source):
        if workflow_id in ("", None, "_No response_"):
            continue
        if not re.fullmatch(r"[a-z]-[a-z]{2}\d{3}", workflow_id):
            raise ValueError(
                f"Invalid workflow ID structure for {workflow_id}: expected u-ab123 format. Please edit the issue body "
                "to correct this. If you believe this is an error, or need further support, please contact a member of "
                "the CDDS team."
            )


def identify_variable_list(workflow_id: str) -> str:
    """Identifies the variable list for a given workflow ID.

    Parameters
    ----------
    workflow_id : str
        The workflow ID.

    Returns
    -------
    str
        The path to the variable list.

    Raises
    ------
    ValueError
        If no variable list is found or multiple lists for a given workflow ID are found.
    """
    variable_list = glob.glob(str(VARIABLE_LIST_DIR / f"{workflow_id}*.txt"))
    if len(variable_list) == 0:
        raise ValueError(
            f"Unable to find a variable list for {workflow_id}. This means that the workflow id has not been "
            "registered. Please register any workflows here: "
            "https://github.com/UKNCSP/CDDS-simulation-metadata/issues/new?template=add_workflow_metadata.yml"
            "If you believe this is an error, or need further support, please contact a member of the CDDS team."
    )
    if len(variable_list) > 1:  # Each workflow should only have one variable list associated with it.
        raise ValueError(
            f"{len(variable_list)} variable lists have been found for {workflow_id}. Each workflow should have only "
            "one associated variable list. Please contact a member of the CDDS team so that we can investigate and "
            "remove the extra list(s)."
    )

    return variable_list[0]


def construct_target_variable_list_path(target: str) -> Path:
    """Construct the path for the target variable list using the target workflow ID and the experiment and model listed
    in its metadata configuration file.

    Parameters
    ----------
    target : str
        The target model workflow ID.

    Returns
    -------
    Path
        The path to the target variable list.

    Raises
    ------
    ValueError
        If the corresponding metadata file cannot be found or has no experiment_id or model_id.
    """
    target_metadata_config = WORKFLOW_METADATA_DIR / f"{target}.cfg"
    if not Path.exists(target_metadata_config):
        raise ValueError(
            f"The metadata configuration file for the target workflow {target} could not be found. This means that the "
            "workflow id has not been registered. Please register any workflows here: "
            "https://github.com/UKNCSP/CDDS-simulation-metadata/issues/new?template=add_workflow_metadata.yml"
            "If you believe this is an error, or need further support, please contact a member of the CDDS team."
        )

    config = configparser.ConfigParser()
    config.read(target_metadata_config)
    model = config.get("metadata", "model_id", fallback=None)
    experiment = config.get("metadata", "experiment_id", fallback=None)
    if not model or not experiment:
        raise ValueError(
            f"Unable to identify the model or experiment for {target} from {target_metadata_config}. This likely means "
            "that this metadata has bypassed validation during registration and is missing key information. Please "
            "contact the CDDS team for support."
        )

    return VARIABLE_LIST_DIR / f"{target}_{experiment}_{model}.txt"


def construct_target_variable_list(source_variable_list: str, source: str, number: int) -> list[str]:
    """Uses the source variable list to create the target variable list. The source varaible list is coppied and the
    header is replaced with a clone warning.

    Parameters
    ----------
    source_variable_list: str
        The path to the source variable list.
    source: str
        The source workflow ID.
    number: int
        The issue number.

    Returns
    -------
    list[str]
        The target variable list content.

    Raises
    ------
    RuntimeError
        If the source variable list is empty and does not contain any variables.
    """
    source_lines = []
    clone_header = [
        "# WARNING: This variable list was cloned from {} on {} at the request of CDDS-simulation-metadata issue #{}\n"
        "".format(source, datetime.today().strftime('%Y-%m-%d'), number),
        "# WARNING: This variable list may not accurately reperesent the variables present in the data request.\n",
        "# Note: only global variables are currently producible by CDDS\n"
    ]

    with open(source_variable_list, "r") as f:
        source_lines = f.readlines()

    # Ignore the existing header. The space after the # is important to ensure we don't remove comments in the list
    # itself.
    if any(line.startswith("# WARNING: This variable list was cloned from") for line in source_lines):
        raise RuntimeError(
            f"The requested source variable list {source} is a clone of another list. The original source can be "
            "found in the header of the given source variable list: "
            f"https://github.com/UKNCSP/CDDS-simulation-metadata/blob/main/{source_variable_list}."
            "Please choose another source workflow to clone from that is not a clone. If you believe this is an "
            "error, or need further support, please contact a member of the CDDS team.")

    source_lines = [line for line in source_lines if not line.startswith("# ")]

    if not any(line.strip() and not line.lstrip().startswith("#") for line in source_lines):
        raise RuntimeError(
            f"The requested source variable list {source} is empty and does not contain any variables. You can confirm "
            "this by viewing the file here: "
            f"https://github.com/UKNCSP/CDDS-simulation-metadata/blob/main/{source_variable_list} "
            "Please edit the issue body and select a different workflow to clone from. If you believe this is an "
            "error, or need further support, please contact a member of the CDDS team."
        )

    return clone_header + source_lines


def main():
    """Main."""
    issue = get_issue()
    issue_body = issue.get("body")
    issue_number = issue.get("number")

    action, target, source = process_issue_form(issue_body)
    validate_workflow_id(target, source)

    if action == "clone":
        # Confirm that the appropriate inputs have been provided.
        if not target or not source:
            raise ValueError(
                "In order to clone a variable list, both a target workflow ID and source ID are required. Please edit "
                "the issue body provide a target and source. If you believe this is an error, or need further support, "
                "please contact a member of the CDDS team."
            )

        source_variable_list = identify_variable_list(source)
        target_variable_list_path = construct_target_variable_list_path(target)

        old_target_list = target_variable_list_path.read_text().splitlines()
        has_variables = any(line.strip() and not line.startswith("# ") for line in old_target_list)
        is_clone = any(line.startswith("# WARNING: This variable list was cloned from") for line in old_target_list)
        if has_variables and not is_clone:
            raise RuntimeError(
                f"The variable list for {target} already contains variables and is not a clone. We do not override "
                "variable lists  that are already generated from the data request. If you need further support, please "
                "contact a member of the CDDS team. Please close this issue if support is not required."
            )

        new_target_variable_list_content = construct_target_variable_list(source_variable_list, source, issue_number)

        # Write the cloned variable list to the target path.
        with open(target_variable_list_path, "w") as f:
            f.writelines(new_target_variable_list_content)

    elif action == "remove clone":
        # A source is not needed for removal. If one is given, raise an error since the input has become ambiguous and
        # suggests that the user may have selected the incorrect action.
        if source or not target:
            raise ValueError(
                "To remove a clone, only the target workflow ID is needed. If you wish to clone, update the action in "
                "the issue body to 'clone'. Otherwise, please remove the input for the source workflow ID. If you "
                "believe this is an error, or need further support, please contact a member of the CDDS team."
            )

        target_variable_list = identify_variable_list(target)
        old_target_list_content = Path(target_variable_list).read_text().splitlines()
        clone_str = "# WARNING: This variable list was cloned from"
        is_clone = any(line.startswith(clone_str) for line in old_target_list_content)
        if not is_clone:
            raise RuntimeError(
                f"The target variable list {target} is not a clone. Please check the targetworkflow ID provided. If "
                "you believe this is an error, or need further support, please contact a member of the CDDS team. If "
                "support is not required, please close this issue"
            )

        # Override the cloned variable list with the cloned removal header. All variables will be removed from the list.
        with open(target_variable_list, "w") as f:
            f.writelines(CLONE_REMOVAL_HEADER)

    # Raise an error if no action is taken to avoid silent failures.
    else:
        raise RuntimeError(
            f"Unrecognised action given. Expected 'clone' or 'remove clone', got {action}. Please update the issue "
            "body to give a valid action instruction. If you believe this is an error, or need further support, please "
            "contact a member of the CDDS team."
        )


if __name__ == "__main__":
    main()

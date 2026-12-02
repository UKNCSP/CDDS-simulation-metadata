<!--(C) British Crown Copyright 2026, Met Office. Please see LICENSE.md for license details.--> 
# [clone_variable_list.yml](https://github.com/UKNCSP/CDDS-simulation-metadata/blob/main/.github/workflows/clone_variable_list.yml)

## Overview

The [clone_variable_list.yml](https://github.com/UKNCSP/CDDS-simulation-metadata/blob/main/.github/workflows/clone_variable_list.yml) workflow automates the processing of clone requests. If an experiment is not listed in the current data request version, it will be created with a blank variable list. This workflow allows users to take a variable list from a different workflow (the source) and populate the blank list (the target) with it. Users can use this workflow to either clone a list or remove the clone from the list, meaning this is easily reversible.

When a user submits the [Clone variable list](https://github.com/UKNCSP/CDDS-simulation-metadata/blob/main/.github/ISSUE_TEMPLATE/clone_variable_list.yml) issue form to request a clone, this workflow performs the clone/removal along with various sanity checks listed below.

- Confirms that the correct inputs are given. To clone, a target and source are required. To remove a clone, only a target workflow ID is expected.
- Confirms that the source variable list exists and has only a single instance.
- Confirms that a metadata configuration file exists for the target workflow ID which contains an experiment and model ID.
- Confirms that the target variable list does not already contain variables generated through the data request. These should not be overriden.
- Confirms that the source variable list contains a variable list and is not a clone itself. Preventing users from cloning from a clone will help to keep clones neater and tracable.
- When removing a clone, confirms that the target is a cloned list. We cannot remove a clone from an uncloned list.

This workflow is triggered when any issue with the label `clone_variable_list` is created or editted. This label is automatically applied when users fill out the [Clone variable list](https://github.com/UKNCSP/CDDS-simulation-metadata/blob/main/.github/ISSUE_TEMPLATE/clone_variable_list.yml) issue form.

> ** NOTE **
> CLoned variable lists are ignored during the [update_all_variable_lists](https://github.com/UKNCSP/CDDS-simulation-metadata/blob/main/developer_documentation/workflows/update_all_variable_lists.md) workflow. The clone will persist unless explicitly removed.


## Connected workflows

None.
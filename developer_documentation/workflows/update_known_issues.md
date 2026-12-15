<!--(C) British Crown Copyright 2026, Met Office. Please see LICENSE.md for license details.--> 
# [update_known_issues.yml](https://github.com/UKNCSP/CDDS-simulation-metadata/blob/main/.github/workflows/update_known_issues.yml)

## Overview

This workflow is triggered by on the creation of an issue that holds the label `update_known_issues_auto`. The workflow triggers [edit_known_issues.py](https://github.com/UKNCSP/CDDS-simulation-metadata/blob/main/scripts/edit_known_issues.py) which then uses the issue form content to append variables to the [known_issues.json](https://github.com/UKNCSP/CDDS-simulation-metadata/blob/main/reference_information/known_issues.json).

Note that for this action to work, the issue body must be in a valid JSON format with the expected structure. Any deviation from this will result in script failure.

This issues which trigger this action are automatically generated and opened when CDDS users run `cdds_remove_failed_variables <reqeust.cfg> -i`. If the command line tool is unable to automatically open the issue (usually due to authentication issues), they will be provided with a dictionary and asked to copy and paste it into an issue. It is then up to a CDDS team member to either:
1. apply the `update_known_issues_auto` label and create some whitespace in the issue body to trigger the action
OR
2. manually conduct the updates through the command line.

Note that this workflow can only **append** to the known issues dictionary. In order to remove items from the known issues, users must fill out the [request a change to the known issues](https://github.com/UKNCSP/CDDS-simulation-metadata/issues/new?template=request_change_to_known_issues.yml) form. These requests are handled manually or through the command line by a CDDS team member. Users should never remove items from the known issues themselves.

The updated file is then automatically committed and pushed to main by the workflow. If there are no new changes to commit, the phrase "No new changes to commit" will be printed to the action logs. Any errors encountered during processing are printed back to the user as a comment on the issue. On a successful change and commit, the issue will automatically close itself on completion.

## Connected workflows

None.
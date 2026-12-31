# For any AI that works in this repository

Read this table, not a longer text. Each rule is held by a test; the test says what is wrong and what to do.

| Rule | What it says | Held by |
|---|---|---|
| R1 | Only `gate.close` writes "done", on a work reviewed by another family | `test_R1_only_the_gate_writes_done` `test_same_family_is_refused` `test_R1_a_job_nobody_reviewed_is_not_done` |
| R2 | A member is called only if it proved less than 7 days ago that it answers | `test_unproven_failed_or_stale_members_are_skipped` `test_R2_a_member_never_probed_is_not_trusted` |
| R3 | A review is a form; a remark written beside it sends it back | `test_no_remark_can_hide` `test_R3_an_unusable_form_is_a_refusal` |
| R4 | A snag closes when the reviewer closes it and the wrong words are gone | `test_a_closed_snag_stays_while_the_words_stay` `test_R4_an_empty_quote_is_never_found` |
| R5 | A reviewer that accepts is drilled at once | `test_a_blind_reviewer_opens_nothing` `test_no_done_while_the_drill_is_missing` |
| R6 | No model behind the gate; what the person asked for is checked by the program | `test_R6_the_gate_never_imports_what_calls_a_model` `test_R6_a_missing_fact_is_a_refusal` `test_R6_a_test_that_cannot_start_or_never_ends_is_a_failure` |
| R7 | "Done" is lost when a file it relied on changes | `test_done_falls_when_anything_changes` `test_R7_done_is_lost_when_a_test_file_changes` |
| R8 | The author is never told the expected words | `test_expected_words_are_never_told_to_the_author` |
| R9 | Python standard library only | `test_R9_standard_library_only` |
| R10 | Every text is opened as utf-8, or Windows breaks it | `test_R10_every_text_is_opened_as_utf8` `test_R10_the_demo_runs_on_a_windows_console` |
| R11 | The README gives the real number of tests | `test_R11_the_readme_counts_the_tests_right` |
| R12 | A rule in this table has a test, or it goes | `test_R12_every_rule_names_a_test_that_exists` |
| R13 | A reservation given before the work is a snag, and the gate waits for it | `test_R13_a_reservation_is_a_snag_before_the_work` `test_R13_no_done_when_the_opinions_disappear` |
| R14 | The lead does none of the work | `test_R14_the_lead_does_none_of_the_work` |
| R15 | No course can end without a review and the gate | `test_R15_a_course_cannot_skip_the_review_or_the_gate` |
| R16 | The night check sees a gate that opens too easily, and a done that no longer holds | `test_R16_a_gate_that_opens_too_easily_is_seen` `test_R16_a_done_that_no_longer_holds_is_seen` |
| R17 | A test on delivered code runs in the fence, or not at all, and counts only if the delivered file did not end it early | `test_R17_it_sees_no_file_no_key_and_no_network` `test_R17_a_test_never_runs_bare_unless_asked` `test_R17_delivered_code_cannot_cut_the_test_short` |
| R18 | A reason of refusal that comes back is named | `test_R18_a_reason_that_comes_back_is_named` |
| R19 | A job never runs twice at once | `test_R19_a_job_never_runs_twice_at_once` |
| R20 | A goal is done only with a job the gate accepts today; a request changed without a yes goes back to the person | `test_R20_a_goal_is_done_only_with_a_job_the_gate_accepts_today` `test_R20_a_change_without_a_yes_goes_to_the_person` |
| R21 | The instructions the AIs read name nothing that is gone | `test_R21_a_path_that_does_not_exist_is_seen_in_the_morning` |
| R22 | Code taken from another project stays as it was; what we change is in a patch beside it | `test_R22_code_taken_as_it_was_stays_as_it_was` |
| R23 | The live map answers this computer only, and shows as working only who is | `test_R23_the_live_map_answers_this_computer_only` `test_R23_a_member_is_at_work_only_while_it_is_called` |

## Before you say a change is ready

- `python3 -m unittest`
- `python3 tests/sabotage.py`: a new rule comes with a bug that breaks it, and a test that sees it.
- `main` moves only when GitHub's own runs of that commit are green.

## Three things no test can hold

- No real job, client, address or key in this repository, even as an example.
- A person decides when it becomes public.
- When a rule here annoys you, change one, and compare both versions on the same cases without telling the judge which is which. Keep it only if it wins.

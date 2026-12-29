r"""
Local tests for the core logic in observability.py.

Run with: .venv\Scripts\python.exe -m unittest test_observability
"""

import unittest

from observability import (
    NO_SCREENSHOT_TEXT,
    Observation,
    add_observation,
    find_interval,
    find_adjacent_pair,
    next_suggested_width,
    compare_observations,
    format_browser_details,
    format_screenshots,
    record_confirmation,
    current_confirmation,
    previous_confirmation_results,
    confirmation_statuses,
    overall_confirmation_status,
    generate_github_report,
    generate_retest_card,
    validate_observation,
)


def make_obs(attempt, width, status="Visible", device="Chrome DevTools device mode",
             screenshots=("shot.png",), expected="", actual="", url="https://example.com"):
    return Observation(attempt=attempt, width=width, status=status, device=device,
                       screenshots=list(screenshots), expected=expected,
                       actual=actual, url=url)


class TestValidation(unittest.TestCase):
    def test_valid_inputs_pass(self):
        err = validate_observation("https://example.com", 375, ["a.png"], "Visible")
        self.assertIsNone(err)

    def test_invalid_url(self):
        err = validate_observation("example.com", 375, ["a.png"], "Visible")
        self.assertIsNotNone(err)

    def test_url_without_host_is_rejected(self):
        err = validate_observation("https://", 375, ["a.png"], "Visible")
        self.assertIsNotNone(err)

    def test_zero_width(self):
        err = validate_observation("https://example.com", 0, ["a.png"], "Visible")
        self.assertIsNotNone(err)

    def test_negative_width(self):
        err = validate_observation("https://example.com", -5, ["a.png"], "Visible")
        self.assertIsNotNone(err)

    def test_screenshots_are_optional(self):
        err = validate_observation("https://example.com", 375, [], "Visible")
        self.assertIsNone(err)

    def test_invalid_status(self):
        err = validate_observation("https://example.com", 375, ["a.png"], "Maybe")
        self.assertIsNotNone(err)


class TestAddObservation(unittest.TestCase):
    def test_add_success(self):
        obs_list = []
        ok, msg, obs = add_observation(obs_list, "https://example.com", 375,
                                       "Chrome DevTools device mode", ["a.png"],
                                       status="Visible")
        self.assertTrue(ok)
        self.assertEqual(len(obs_list), 1)
        self.assertEqual(obs.width, 375)
        self.assertEqual(obs.status, "Visible")
        self.assertEqual(obs.url, "https://example.com")

    def test_duplicate_width_rejected(self):
        obs_list = []
        add_observation(obs_list, "https://example.com", 375, "d", ["a.png"], status="Visible")
        ok, msg, obs = add_observation(obs_list, "https://example.com", 375, "d", ["b.png"], status="Visible")
        self.assertFalse(ok)
        self.assertIn("already recorded", msg)
        self.assertEqual(len(obs_list), 1)

    def test_invalid_input_rejected(self):
        obs_list = []
        ok, msg, obs = add_observation(obs_list, "not a url", 375, "d", ["a.png"], status="Visible")
        self.assertFalse(ok)
        self.assertIsNone(obs)
        self.assertEqual(obs_list, [])

    def test_device_whitespace_is_trimmed_and_screenshots_are_optional(self):
        obs_list = []
        ok, msg, obs = add_observation(
            obs_list, "https://example.com", 375, "  Google Chrome  ", [],
            status="Missing",
        )
        self.assertTrue(ok, msg)
        self.assertEqual(obs.device, "Google Chrome")
        self.assertEqual(obs.screenshots, [])

    def test_each_observation_keeps_its_own_screenshots(self):
        obs_list = []
        ok1, msg1, obs1 = add_observation(
            obs_list, "https://example.com", 360, "Google Chrome", ["broken-360.png"],
            status="Missing",
        )
        ok2, msg2, obs2 = add_observation(
            obs_list, "https://example.com", 424, "Google Chrome", [],
            status="Visible",
        )
        self.assertTrue(ok1 and ok2, (msg1, msg2))
        self.assertEqual(obs1.screenshots, ["broken-360.png"])
        self.assertEqual(obs2.screenshots, [])


class TestNarrowing(unittest.TestCase):
    def test_find_interval(self):
        obs_list = [
            make_obs(1, 320, status="Missing", actual="ok"),
            make_obs(2, 700, status="Visible", actual="broken"),
            make_obs(3, 1024, status="Visible", actual="broken"),
        ]
        interval = find_interval(obs_list)
        self.assertEqual(interval, (320, 700))

    def test_next_suggested_width(self):
        obs_list = [
            make_obs(1, 320, status="Missing", actual="ok"),
            make_obs(2, 700, status="Visible", actual="broken"),
        ]
        suggested = next_suggested_width(obs_list)
        self.assertEqual(suggested, (320 + 700) // 2)  # 510

    def test_find_adjacent_pair(self):
        obs_list = [
            make_obs(1, 320, status="Missing"),
            make_obs(2, 321, status="Visible"),
        ]
        pair = find_adjacent_pair(obs_list)
        self.assertEqual(pair, (320, 321))
        # Once the interval is 1px wide no further width is suggested.
        self.assertIsNone(next_suggested_width(obs_list))

    def test_find_adjacent_pair_none(self):
        obs_list = [
            make_obs(1, 320, status="Missing"),
            make_obs(2, 700, status="Visible"),
        ]
        self.assertIsNone(find_adjacent_pair(obs_list))

    def test_unsure_observations_do_not_narrow_interval(self):
        obs_list = [
            make_obs(1, 360, status="Missing"),
            make_obs(2, 424, status="Visible"),
            make_obs(3, 392, status="Unsure"),
        ]
        # Unsure at 392 is ignored, so the bracket is still 360-424.
        self.assertEqual(find_interval(obs_list), (360, 424))
        # The next suggestion must not repeat the already-tested 392px.
        suggested = next_suggested_width(obs_list)
        self.assertIsNotNone(suggested)
        self.assertNotEqual(suggested, 392)
        self.assertTrue(360 < suggested < 424)

    def test_unsure_between_decisive_widths_keeps_bracket(self):
        obs_list = [
            make_obs(1, 360, status="Missing"),
            make_obs(2, 368, status="Unsure"),
            make_obs(3, 376, status="Visible"),
        ]
        self.assertEqual(find_interval(obs_list), (360, 376))
        # Midpoint 368 is already recorded as Unsure, so 367 (nearest untested) is suggested.
        self.assertEqual(next_suggested_width(obs_list), 367)

    def test_adjacent_pair_ignores_unsure(self):
        obs_list = [
            make_obs(1, 374, status="Missing"),
            make_obs(2, 375, status="Unsure"),
            make_obs(3, 376, status="Visible"),
        ]
        # 374 Missing and 376 Visible are 2px apart, so not confirmed yet.
        self.assertIsNone(find_adjacent_pair(obs_list))

    def test_only_unsure_has_no_interval(self):
        obs_list = [
            make_obs(1, 360, status="Unsure"),
            make_obs(2, 500, status="Unsure"),
        ]
        self.assertIsNone(find_interval(obs_list))
        self.assertIsNone(next_suggested_width(obs_list))


class TestNarrowingScenario(unittest.TestCase):
    """Simulated case: broken=360px (Missing), working=424px (Visible).
    Element is missing at widths <= 375 and visible at widths >= 376.
    First midpoint must be 392px; final pair must be (375, 376) after
    6 additional measurements.
    """

    def test_narrowing_to_adjacent_pair(self):
        obs_list = []
        add_observation(obs_list, "https://example.com", 360, "d", ["s1.png"], status="Missing")
        add_observation(obs_list, "https://example.com", 424, "d", ["s2.png"], status="Visible")

        # First suggested midpoint.
        self.assertEqual(next_suggested_width(obs_list), 392)

        additional_measurements = 0
        while find_adjacent_pair(obs_list) is None:
            width = next_suggested_width(obs_list)
            self.assertIsNotNone(width, "Narrowing got stuck without reaching a 1px interval")
            status = "Missing" if width <= 375 else "Visible"
            ok, msg, _ = add_observation(
                obs_list, "https://example.com", width, "d", ["s.png"], status=status
            )
            self.assertTrue(ok, msg)
            additional_measurements += 1
            self.assertLessEqual(additional_measurements, 20, "Narrowing took too many steps")

        pair = find_adjacent_pair(obs_list)
        self.assertEqual(pair, (375, 376))
        self.assertEqual(pair[1] - pair[0], 1)
        self.assertEqual(additional_measurements, 6)
        self.assertEqual(next_suggested_width(obs_list), None)


class TestCompare(unittest.TestCase):
    def test_all_status_combinations(self):
        cases = [
            ("Missing", "Missing", "consistent"),
            ("Visible", "Visible", "consistent"),
            ("Missing", "Visible", "inconsistent"),
            ("Visible", "Missing", "inconsistent"),
            ("Unsure", "Missing", "incomplete"),
            ("Unsure", "Visible", "incomplete"),
            ("Missing", "Unsure", "incomplete"),
            ("Visible", "Unsure", "incomplete"),
            ("Unsure", "Unsure", "incomplete"),
        ]
        for original_status, retest_status, expected in cases:
            with self.subTest(original=original_status, retest=retest_status):
                a = make_obs(1, 375, status=original_status)
                b = make_obs(1, 375, status=retest_status)
                self.assertEqual(compare_observations(a, b), expected)

    def test_different_wording_does_not_make_retest_inconsistent(self):
        a = make_obs(1, 375, status="Missing",
                     expected="Navigation menu should be hidden",
                     actual="The navigation menu is missing")
        b = make_obs(1, 375, status="Missing",
                     expected="Nav should collapse",
                     actual="No nav items shown")
        self.assertEqual(compare_observations(a, b), "consistent")

    def test_blank_retest_description_does_not_make_it_inconsistent(self):
        a = make_obs(1, 375, status="Missing", expected="e", actual="a")
        b = make_obs(1, 375, status="Missing", expected="e", actual="")
        self.assertEqual(compare_observations(a, b), "consistent")

    def test_visible_vs_missing_in_both_directions_is_inconsistent(self):
        a = make_obs(1, 376, status="Visible")
        b = make_obs(1, 376, status="Missing")
        self.assertEqual(compare_observations(a, b), "inconsistent")
        self.assertEqual(compare_observations(b, a), "inconsistent")

    def test_different_width_is_incomplete(self):
        a = make_obs(1, 375, status="Missing")
        b = make_obs(2, 376, status="Missing")
        self.assertEqual(compare_observations(a, b), "incomplete")

    def test_device_and_screenshot_names_do_not_affect_result(self):
        a = make_obs(1, 375, status="Missing", device="Chrome", screenshots=("old.png",))
        b = make_obs(1, 375, status="Missing", device="Firefox", screenshots=("new.png",))
        self.assertEqual(compare_observations(a, b), "consistent")


class TestBrowserDetails(unittest.TestCase):
    def test_standard_browser_and_extra_are_trimmed(self):
        self.assertEqual(
            format_browser_details("  Google Chrome  ", "ignored", "  DevTools device mode  "),
            "Google Chrome, DevTools device mode",
        )

    def test_browser_without_extra(self):
        self.assertEqual(format_browser_details("Safari", "", ""), "Safari")

    def test_other_uses_custom_browser_name(self):
        self.assertEqual(
            format_browser_details("Other", "  Brave Browser  ", "  Linux  "),
            "Brave Browser, Linux",
        )

    def test_custom_browser_name_is_preserved_except_outer_whitespace(self):
        self.assertEqual(
            format_browser_details("Other", "  CGoogle Chrome  ", ""),
            "CGoogle Chrome",
        )

    def test_format_screenshots(self):
        self.assertEqual(format_screenshots([]), NO_SCREENSHOT_TEXT)
        self.assertEqual(format_screenshots([" a.png "]), "a.png")


class TestConfirmationStatuses(unittest.TestCase):
    def setUp(self):
        self.obs = [
            make_obs(1, 375, status="Missing"),
            make_obs(2, 376, status="Visible"),
        ]
        self.orig_375 = self.obs[0]
        self.orig_376 = self.obs[1]

    def test_incomplete_without_confirmations(self):
        self.assertEqual(
            confirmation_statuses(self.obs, []),
            {375: "incomplete", 376: "incomplete"},
        )
        self.assertEqual(overall_confirmation_status(self.obs, []), "incomplete")

    def test_incomplete_with_only_one_width_confirmed(self):
        retest = make_obs(1, 375, status="Missing")
        confirmations = [(self.orig_375, retest, "consistent")]
        self.assertEqual(
            confirmation_statuses(self.obs, confirmations),
            {375: "consistent", 376: "incomplete"},
        )
        self.assertEqual(overall_confirmation_status(self.obs, confirmations), "incomplete")

    def test_consistent_when_both_match(self):
        confirmations = [
            (self.orig_375, make_obs(1, 375, status="Missing"), "consistent"),
            (self.orig_376, make_obs(2, 376, status="Visible"), "consistent"),
        ]
        self.assertEqual(
            confirmation_statuses(self.obs, confirmations),
            {375: "consistent", 376: "consistent"},
        )
        self.assertEqual(overall_confirmation_status(self.obs, confirmations), "consistent")

    def test_inconsistent_when_one_differs(self):
        confirmations = [
            (self.orig_375, make_obs(1, 375, status="Missing"), "consistent"),
            (self.orig_376, make_obs(2, 376, status="Missing"), "inconsistent"),
        ]
        self.assertEqual(overall_confirmation_status(self.obs, confirmations), "inconsistent")

    def test_unsure_retest_stays_incomplete(self):
        retest_375 = make_obs(1, 375, status="Unsure")
        result = compare_observations(self.orig_375, retest_375)
        confirmations = [
            (self.orig_375, retest_375, result),
            (self.orig_376, make_obs(2, 376, status="Visible"), "consistent"),
        ]
        self.assertEqual(result, "incomplete")
        self.assertEqual(
            confirmation_statuses(self.obs, confirmations),
            {375: "incomplete", 376: "consistent"},
        )
        self.assertEqual(overall_confirmation_status(self.obs, confirmations), "incomplete")

    def test_latest_retest_replaces_earlier_incomplete(self):
        earlier_unsure = make_obs(1, 375, status="Unsure")
        later_missing = make_obs(1, 375, status="Missing")
        confirmations = [
            (self.orig_375, earlier_unsure, "incomplete"),
            (self.orig_375, later_missing, "consistent"),
            (self.orig_376, make_obs(2, 376, status="Visible"), "consistent"),
        ]
        self.assertEqual(
            confirmation_statuses(self.obs, confirmations),
            {375: "consistent", 376: "consistent"},
        )
        self.assertEqual(overall_confirmation_status(self.obs, confirmations), "consistent")

    def test_no_confirmation_before_narrowing_complete(self):
        obs = [make_obs(1, 375, status="Missing")]
        self.assertEqual(confirmation_statuses(obs, []), {})
        self.assertEqual(overall_confirmation_status(obs, []), "incomplete")

    def test_stale_stored_result_is_recomputed_from_statuses(self):
        confirmations = [
            (self.orig_375, make_obs(1, 375, status="Missing"), "inconsistent"),
            (self.orig_376, make_obs(2, 376, status="Visible"), "inconsistent"),
        ]
        self.assertEqual(
            confirmation_statuses(self.obs, confirmations),
            {375: "consistent", 376: "consistent"},
        )
        self.assertEqual(overall_confirmation_status(self.obs, confirmations), "consistent")


class TestConfirmationHistory(unittest.TestCase):
    def setUp(self):
        self.obs = [
            make_obs(1, 375, status="Missing"),
            make_obs(2, 376, status="Visible"),
        ]
        self.orig_375 = self.obs[0]
        self.orig_376 = self.obs[1]

    def test_repeated_identical_comparison_is_not_duplicated(self):
        confirmations = []
        for _ in range(3):
            result = record_confirmation(
                confirmations, self.orig_375,
                make_obs(1, 375, status="Missing", actual="same wording"),
            )
            self.assertEqual(result, "consistent")
        self.assertEqual(len(confirmations), 1)
        self.assertEqual(previous_confirmation_results(confirmations, 375), [])

    def test_genuine_previous_disagreement_is_kept_separately(self):
        confirmations = []
        first = record_confirmation(
            confirmations, self.orig_375, make_obs(1, 375, status="Visible")
        )
        second = record_confirmation(
            confirmations, self.orig_375, make_obs(1, 375, status="Missing")
        )
        self.assertEqual(first, "inconsistent")
        self.assertEqual(second, "consistent")
        self.assertEqual(len(confirmations), 2)
        self.assertEqual(current_confirmation(confirmations, 375)[2], "consistent")

        previous = previous_confirmation_results(confirmations, 375)
        self.assertEqual(len(previous), 1)
        self.assertEqual(previous[0][2], "inconsistent")
        self.assertEqual(previous[0][1].status, "Visible")

        # Repeating the current comparison must not add another history entry.
        record_confirmation(confirmations, self.orig_375, make_obs(1, 375, status="Missing"))
        self.assertEqual(len(confirmations), 2)
        self.assertEqual(len(previous_confirmation_results(confirmations, 375)), 1)

    def test_legacy_contradictory_entries_are_normalised(self):
        confirmations = [
            (self.orig_375, make_obs(1, 375, status="Missing"), "inconsistent"),
            (self.orig_375, make_obs(1, 375, status="Missing"), "consistent"),
            (self.orig_376, make_obs(2, 376, status="Visible"), "inconsistent"),
            (self.orig_376, make_obs(2, 376, status="Visible"), "consistent"),
        ]
        self.assertEqual(
            confirmation_statuses(self.obs, confirmations),
            {375: "consistent", 376: "consistent"},
        )
        self.assertEqual(overall_confirmation_status(self.obs, confirmations), "consistent")
        self.assertEqual(previous_confirmation_results(confirmations, 375), [])
        self.assertEqual(previous_confirmation_results(confirmations, 376), [])


class TestReports(unittest.TestCase):
    def test_github_report_contains_dynamic_sections(self):
        obs_list = [
            make_obs(1, 375, status="Missing", expected="Nav collapses",
                     actual="Nav overlaps", url="https://example.com/pricing"),
        ]
        report = generate_github_report(obs_list, [])
        for section in [
            "## Website URL",
            "## Problem description",
            "## Expected behaviour",
            "## Actual behaviour",
            "## Browser details",
            "## Tested screen widths",
            "## Reproduction steps",
            "## Observation history",
            "## Confirmation results",
        ]:
            self.assertIn(section, report)
        # Dynamic content from the observation.
        self.assertIn("https://example.com/pricing", report)
        self.assertIn("example.com", report)  # used in the title
        self.assertIn("375px", report)
        self.assertIn("Nav overlaps", report)
        self.assertIn("Nav collapses", report)

    def test_report_after_one_observation_is_preliminary(self):
        obs_list = [
            make_obs(1, 360, status="Missing", expected="Menu visible",
                     actual="Menu missing"),
        ]
        report = generate_github_report(obs_list, [])
        # Must clearly state that narrowing / confirmation is not done.
        self.assertIn("Preliminary report", report)
        self.assertIn("preliminary", report.lower())
        self.assertIn("have not been narrowed", report)
        self.assertIn("Overall confirmation status: **incomplete**", report)
        self.assertIn("## Confirmation results", report)
        # Must not claim success anywhere.
        self.assertNotIn("Narrowing complete", report)
        self.assertNotIn("Both final widths were retested", report)
        self.assertNotIn("were consistent", report)

    def test_report_with_complete_pair_but_no_retest_is_preliminary(self):
        obs_list = [
            make_obs(1, 375, status="Missing"),
            make_obs(2, 376, status="Visible"),
        ]
        report = generate_github_report(obs_list, [])
        self.assertIn("The behaviour changes between 375px and 376px", report)
        self.assertIn("Preliminary report", report)
        self.assertIn("final confirmation retest is incomplete", report)
        self.assertEqual(report.count("current confirmation result **incomplete**"), 2)
        self.assertIn("Overall confirmation status: **incomplete**", report)

    def test_report_complete_and_consistent_is_not_preliminary(self):
        obs_list = [
            make_obs(1, 375, status="Missing"),
            make_obs(2, 376, status="Visible"),
        ]
        confirmations = [
            (obs_list[0], make_obs(1, 375, status="Missing"), "consistent"),
            (obs_list[1], make_obs(2, 376, status="Visible"), "consistent"),
        ]
        report = generate_github_report(obs_list, confirmations)
        self.assertNotIn("Preliminary report", report)
        self.assertEqual(report.count("current confirmation result **consistent**"), 2)
        self.assertIn("Overall confirmation status: **consistent**", report)
        self.assertIn("Both final widths were retested and the results were consistent.", report)

    def test_report_inconsistent_confirmation(self):
        obs_list = [
            make_obs(1, 375, status="Missing"),
            make_obs(2, 376, status="Visible"),
        ]
        confirmations = [
            (obs_list[0], make_obs(1, 375, status="Visible"), "inconsistent"),
            (obs_list[1], make_obs(2, 376, status="Visible"), "consistent"),
        ]
        report = generate_github_report(obs_list, confirmations)
        self.assertIn("Overall confirmation status: **inconsistent**", report)
        self.assertIn("final confirmation retest was inconsistent", report)
        self.assertIn("Preliminary report", report)

    def test_report_status_comparison_ignores_description_wording(self):
        obs_list = [
            make_obs(1, 375, status="Missing", expected="Element should be shown",
                     actual="Element is missing"),
            make_obs(2, 376, status="Visible", expected="Element should be shown",
                     actual="Element is visible"),
        ]
        retest_375 = make_obs(1, 375, status="Missing", expected="Element should be shown",
                              actual="Still missing on retest")
        retest_376 = make_obs(2, 376, status="Visible", expected="Element should be shown",
                              actual="Still visible on retest")
        confirmations = [
            (obs_list[0], retest_375, compare_observations(obs_list[0], retest_375)),
            (obs_list[1], retest_376, compare_observations(obs_list[1], retest_376)),
        ]
        report = generate_github_report(obs_list, confirmations)
        self.assertNotIn("Preliminary report", report)
        self.assertIn("At width 375px: current confirmation result **consistent**", report)
        self.assertIn("At width 376px: current confirmation result **consistent**", report)
        self.assertIn("Overall confirmation status: **consistent**", report)
        # Retest descriptions are preserved as supporting information.
        self.assertIn(
            "Retest supporting details: expected: Element should be shown; "
            "actual: Still missing on retest.",
            report,
        )

    def test_report_unsure_retest_is_incomplete_and_preliminary(self):
        obs_list = [
            make_obs(1, 375, status="Missing"),
            make_obs(2, 376, status="Visible"),
        ]
        retest_375 = make_obs(1, 375, status="Unsure")
        confirmations = [
            (obs_list[0], retest_375, compare_observations(obs_list[0], retest_375)),
            (obs_list[1], make_obs(2, 376, status="Visible"), "consistent"),
        ]
        report = generate_github_report(obs_list, confirmations)
        self.assertIn("Preliminary report", report)
        self.assertIn("At width 375px: current confirmation result **incomplete**", report)
        self.assertEqual(report.count("current confirmation result **incomplete**"), 1)
        self.assertIn("Overall confirmation status: **incomplete**", report)

    def test_report_has_one_current_confirmation_line_per_width(self):
        obs_list = [
            make_obs(1, 375, status="Missing"),
            make_obs(2, 376, status="Visible"),
        ]
        confirmations = []
        # Genuine earlier disagreement at 375px, then matching retest.
        record_confirmation(confirmations, obs_list[0], make_obs(1, 375, status="Visible"))
        record_confirmation(confirmations, obs_list[0], make_obs(1, 375, status="Missing"))
        # Repeated matching retests at 376px should not duplicate the result.
        record_confirmation(confirmations, obs_list[1], make_obs(2, 376, status="Visible"))
        record_confirmation(confirmations, obs_list[1], make_obs(2, 376, status="Visible"))

        report = generate_github_report(obs_list, confirmations)
        self.assertEqual(report.count("current confirmation result **consistent**"), 2)
        self.assertIn("Overall confirmation status: **consistent**", report)
        self.assertIn("### Previous retest history", report)
        self.assertIn(
            "- At width 375px: previous retest result **inconsistent** "
            "(original status: Missing, retest status: Visible).",
            report,
        )
        # The current 376px result appears only once in Confirmation results.
        confirmation_part = report.split("## Confirmation results", 1)[1]
        self.assertEqual(confirmation_part.count("At width 376px: current confirmation result"), 1)

    def test_report_legacy_contradictory_entries_show_only_current_result(self):
        obs_list = [
            make_obs(1, 375, status="Missing"),
            make_obs(2, 376, status="Visible"),
        ]
        # Old buggy entries stored "inconsistent" even when statuses matched.
        confirmations = [
            (obs_list[0], make_obs(1, 375, status="Missing"), "inconsistent"),
            (obs_list[0], make_obs(1, 375, status="Missing"), "consistent"),
            (obs_list[1], make_obs(2, 376, status="Visible"), "inconsistent"),
            (obs_list[1], make_obs(2, 376, status="Visible"), "consistent"),
        ]
        report = generate_github_report(obs_list, confirmations)
        self.assertEqual(report.count("current confirmation result **consistent**"), 2)
        self.assertNotIn("retest result **inconsistent**", report)
        self.assertNotIn("Previous retest history", report)
        self.assertIn("Overall confirmation status: **consistent**", report)
        self.assertNotIn("Preliminary report", report)

    def test_report_associates_each_screenshot_with_its_width(self):
        obs_list = [
            make_obs(1, 360, status="Missing", screenshots=("broken-360.png",)),
            make_obs(2, 424, status="Visible", screenshots=("working-424.png",)),
            make_obs(3, 392, status="Visible", screenshots=()),
        ]
        report = generate_github_report(obs_list, [])
        lines = report.splitlines()

        # Each screenshot filename belongs only to its own observation:
        # once in reproduction steps and once in the history table.
        self.assertEqual(report.count("broken-360.png"), 2)
        self.assertEqual(report.count("working-424.png"), 2)
        self.assertIn("No screenshot provided", report)

        for i, line in enumerate(lines):
            if line.startswith("1. Set the viewport width to 360px"):
                self.assertEqual(lines[i + 1], "   - Screenshot: broken-360.png")
            if line.startswith("2. Set the viewport width to 392px"):
                self.assertEqual(lines[i + 1], "   - Screenshot: No screenshot provided")
            if line.startswith("3. Set the viewport width to 424px"):
                self.assertEqual(lines[i + 1], "   - Screenshot: working-424.png")

        row_360 = next(l for l in lines if l.startswith("| 1 | 360px"))
        row_392 = next(l for l in lines if l.startswith("| 3 | 392px"))
        row_424 = next(l for l in lines if l.startswith("| 2 | 424px"))
        self.assertIn("broken-360.png", row_360)
        self.assertNotIn("working-424.png", row_360)
        self.assertIn("No screenshot provided", row_392)
        self.assertNotIn("broken-360.png", row_392)
        self.assertNotIn("working-424.png", row_392)
        self.assertIn("working-424.png", row_424)
        self.assertNotIn("broken-360.png", row_424)

    def test_browser_details_match_in_report_and_retest_card(self):
        device = format_browser_details("Google Chrome", "", "  DevTools device mode  ")
        self.assertEqual(device, "Google Chrome, DevTools device mode")
        obs_list = [make_obs(1, 375, status="Missing", device=device)]
        report = generate_github_report(obs_list, [])
        card = generate_retest_card([375], url="https://example.com", device=device)
        self.assertIn(device, report)
        self.assertIn(device, card)
        self.assertNotIn("CGoogle Chrome", report)
        self.assertNotIn("CGoogle Chrome", card)

    def test_report_with_no_observations(self):
        report = generate_github_report([], [])
        self.assertIn("No observations have been recorded yet.", report)
        self.assertIn("Preliminary report", report)
        self.assertIn("- Not specified", report)

    def test_retest_card_contains_website_environment_and_widths(self):
        card = generate_retest_card(
            [375, 768],
            url="https://example.com",
            device="Firefox 120 on Linux",
        )
        self.assertIn("https://example.com", card)
        self.assertIn("Firefox 120 on Linux", card)
        self.assertIn("375px", card)
        self.assertIn("768px", card)
        self.assertIn("## Instructions", card)

    def test_retest_card_hides_original_observation_results(self):
        card = generate_retest_card(
            [375, 376],
            url="https://example.com",
            device="Chrome DevTools device mode",
        )
        self.assertNotIn("Attempt", card)
        self.assertNotIn("Problem description", card)
        self.assertNotIn("Missing", card)
        self.assertNotIn("Visible", card)
        self.assertNotIn("Observation history", card)

    def test_retest_card_with_no_widths(self):
        card = generate_retest_card([])
        self.assertIn("No target widths specified", card)
        self.assertIn("To be specified", card)


if __name__ == "__main__":
    unittest.main()

"""
Core logic for "One Pixel Apart".

This module contains the data model (Observation), input validation,
the screen-width narrowing algorithm, observation comparison,
and the GitHub Markdown / retest-card report builders.

It is intentionally free of Streamlit imports so it can be unit-tested
without running the app.
"""

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlparse

# Allowed statuses for an observation.
VALID_STATUSES = ("Visible", "Missing", "Unsure")

# Only these statuses can narrow the interval. "Unsure" is kept in the
# history but must never be used as evidence that the behaviour changed.
DECISIVE_STATUSES = ("Visible", "Missing")

# Browser choices offered by the UI. "Other" lets the user type a custom name.
VALID_BROWSERS = ("Google Chrome", "Mozilla Firefox", "Microsoft Edge", "Safari", "Other")

# Text shown whenever an observation has no uploaded screenshot.
NO_SCREENSHOT_TEXT = "No screenshot provided"


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------

@dataclass
class Observation:
    """A single recorded observation of a website at a given width."""
    attempt: int            # 1-based attempt number
    width: int              # screen width in pixels
    status: str             # "Visible", "Missing" or "Unsure"
    device: str             # how the width was produced (e.g., "Chrome DevTools device mode")
    screenshots: List[str]  # names of uploaded screenshot files
    expected: str = ""      # user-provided expected behaviour
    actual: str = ""        # user-provided actual behaviour
    url: str = ""           # website address being tested


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------

def is_valid_url(url: str) -> bool:
    """Return True if url is a non-empty http(s) URL with a host name."""
    if not url or not isinstance(url, str):
        return False
    url = url.strip()
    if not (url.startswith("http://") or url.startswith("https://")):
        return False
    parsed = urlparse(url)
    return bool(parsed.netloc)


def is_valid_status(status: str) -> bool:
    """Return True if status is one of the allowed values."""
    return status in VALID_STATUSES


def format_browser_details(browser: str, custom_browser: str = "",
                           extra_details: str = "") -> str:
    """
    Build a clean browser description from the dropdown and optional fields.

    Only leading/trailing whitespace is removed; custom browser names are
    preserved exactly as typed. When "Other" is selected, the custom name
    is used instead of the word "Other".
    """
    browser_clean = (browser or "").strip()
    if browser_clean.lower() == "other":
        browser_name = (custom_browser or "").strip()
    else:
        browser_name = browser_clean

    extra_clean = (extra_details or "").strip()
    if browser_name and extra_clean:
        return f"{browser_name}, {extra_clean}"
    return browser_name or extra_clean


def format_screenshots(screenshots: List[str]) -> str:
    """Return screenshot filename(s) or 'No screenshot provided' when empty."""
    names = [s.strip() for s in (screenshots or []) if isinstance(s, str) and s.strip()]
    return ", ".join(names) if names else NO_SCREENSHOT_TEXT


def validate_observation(url: str, width: int, screenshots: List[str],
                         status: str) -> Optional[str]:
    """
    Validate the inputs for one observation.

    Screenshots are optional, so an empty list is valid.
    Returns an error message string, or None if the inputs are valid.
    """
    if not url or not is_valid_url(url):
        return "Please enter a valid URL (e.g., https://example.com)."
    if not isinstance(width, int) or isinstance(width, bool) or width <= 0:
        return "Please enter a positive whole number width in pixels."
    if not is_valid_status(status):
        return f"Please choose a status: {', '.join(VALID_STATUSES)}."
    return None


def observations_differ(a: Observation, b: Observation) -> bool:
    """
    Return True if two observations appear to describe different results.

    Used for general comparison only. Narrowing uses statuses directly
    (see find_interval) so that uncertain observations cannot narrow it.
    """
    return (
        a.status != b.status
        or a.device != b.device
        or a.screenshots != b.screenshots
        or a.expected.strip() != b.expected.strip()
        or a.actual.strip() != b.actual.strip()
    )


# ---------------------------------------------------------------------------
# Observation history management
# ---------------------------------------------------------------------------

def add_observation(observations: List[Observation], url: str, width: int,
                    device: str, screenshots: List[str], status: str,
                    expected: str = "", actual: str = ""
                    ) -> Tuple[bool, str, Optional[Observation]]:
    """
    Validate and append a new observation.

    Returns (success, message, observation_or_None).
    On success the observation is appended to `observations` (the list is
    modified in place).
    """
    error = validate_observation(url, width, screenshots, status)
    if error is not None:
        return (False, error, None)

    # Duplicate width check: each width may only have one recorded
    # observation, to avoid accidental double entries. (The final
    # confirmation retest is stored separately in `confirmations`.)
    if any(o.width == width for o in observations):
        return (False, f"Width {width}px is already recorded. Each width can have only one observation. Use Undo if you want to correct it.", None)

    attempt = len(observations) + 1
    device_clean = (device or "").strip() if isinstance(device, str) else ""
    # Keep only this observation's own screenshot names; never share a list
    # object between observations.
    clean_screenshots = [
        name.strip() for name in (screenshots or [])
        if isinstance(name, str) and name.strip()
    ]
    obs = Observation(attempt=attempt, width=width, status=status,
                      device=device_clean, screenshots=clean_screenshots,
                      expected=expected, actual=actual, url=url.strip())
    observations.append(obs)
    return (True, f"Observation {attempt} added at {width}px.", obs)


def undo_last(observations: List[Observation]) -> bool:
    """Remove the last observation. Returns True if something was removed."""
    if observations:
        observations.pop()
        return True
    return False


def restart(observations: List[Observation]) -> None:
    """Clear all observations (used by the 'Restart Test' button)."""
    observations.clear()


# ---------------------------------------------------------------------------
# Screen width narrowing algorithm (binary search style)
# ---------------------------------------------------------------------------

def sorted_observations(observations: List[Observation]) -> List[Observation]:
    """Return observations sorted by width."""
    return sorted(observations, key=lambda o: o.width)


def _decisive_observations(observations: List[Observation]) -> List[Observation]:
    """
    Return only Visible/Missing observations, sorted by width.

    "Unsure" observations are intentionally left out: they do not prove
    that the behaviour is present or absent, so they cannot narrow the
    interval.
    """
    return sorted(
        (o for o in observations if o.status in DECISIVE_STATUSES),
        key=lambda o: o.width,
    )


def find_interval(observations: List[Observation]) -> Optional[Tuple[int, int]]:
    """
    Find an interval (lo, hi) such that:
      - lo < hi
      - the decisive observation at lo differs in status from the one at hi
      - no decisive observation lies strictly between lo and hi

    Returns None if no such interval exists.
    """
    decisive = _decisive_observations(observations)
    for i in range(len(decisive) - 1):
        a, b = decisive[i], decisive[i + 1]
        if a.status != b.status:
            return (a.width, b.width)
    return None


def next_suggested_width(observations: List[Observation]) -> Optional[int]:
    """
    Suggest the midpoint (lo + hi) // 2 of the current interval.

    Returns None when the interval is already 1px wide (nothing left to
    narrow) or when no valid interval exists. If the exact midpoint was
    already tested and recorded as "Unsure", the closest untested width
    inside the interval is suggested instead, so the app never gets stuck
    suggesting the same width forever.
    """
    interval = find_interval(observations)
    if interval is None:
        return None

    lo, hi = interval
    if hi - lo <= 1:
        return None

    recorded = {o.width for o in observations}
    mid = (lo + hi) // 2

    # Look at the midpoint first, then at widths just to the left/right
    # of it, until we find an interior width that has not been tested.
    max_offset = (hi - lo) // 2 + 1
    for offset in range(max_offset + 1):
        for width in (mid - offset, mid + offset):
            if lo < width < hi and width not in recorded:
                return width
    return None


def find_adjacent_pair(observations: List[Observation]) -> Optional[Tuple[int, int]]:
    """
    Return (w, w+1) if there are two decisive observations at adjacent
    widths (difference of exactly 1) with different statuses, else None.
    """
    decisive = _decisive_observations(observations)
    for i in range(len(decisive) - 1):
        a, b = decisive[i], decisive[i + 1]
        if b.width - a.width == 1 and a.status != b.status:
            return (a.width, b.width)
    return None


# ---------------------------------------------------------------------------
# Final confirmation: compare original vs retest observations
# ---------------------------------------------------------------------------

def compare_observations(original: Observation, retest: Observation) -> str:
    """
    Compare an original observation with its retest at the same width.

    Only the observed status decides the result:
      - Missing vs Missing, or Visible vs Visible -> "consistent"
      - Missing vs Visible, or Visible vs Missing -> "inconsistent"
      - either status is "Unsure" (or the widths differ) -> "incomplete"

    Expected/actual descriptions, device details and screenshot names are
    supporting information only. Different wording never makes a retest
    inconsistent, and contradictory statuses are never merged or hidden.
    """
    if original.width != retest.width:
        return "incomplete"
    if original.status not in DECISIVE_STATUSES or retest.status not in DECISIVE_STATUSES:
        return "incomplete"
    if original.status == retest.status:
        return "consistent"
    return "inconsistent"


def _normalised_entries(
    confirmations: List[Tuple[Observation, Observation, str]],
    width: int,
) -> List[Tuple[Observation, Observation, str]]:
    """
    Return confirmation entries for one width with results recomputed from
    the statuses. This prevents stale stored results from an older app
    version from contradicting the current comparison rule.
    """
    entries = []
    for original, retest, _stored_result in confirmations:
        if original.width != width:
            continue
        result = compare_observations(original, retest)
        entries.append((original, retest, result))
    return entries


def record_confirmation(
    confirmations: List[Tuple[Observation, Observation, str]],
    original: Observation,
    retest: Observation,
) -> str:
    """
    Record a retest comparison and return its result.

    Repeated comparisons that have the same original status, retest status
    and result replace the existing matching entry instead of creating a
    duplicate. A genuine change in result is appended so earlier
    disagreements stay in the history.
    """
    result = compare_observations(original, retest)

    kept = []
    for entry in confirmations:
        entry_original, entry_retest, _stored_result = entry
        if entry_original.width == original.width:
            entry_result = compare_observations(entry_original, entry_retest)
            if (entry_original.status == original.status
                    and entry_retest.status == retest.status
                    and entry_result == result):
                # Drop this duplicate; the fresh comparison is appended below.
                continue
        kept.append(entry)
    kept.append((original, retest, result))
    confirmations[:] = kept
    return result


def current_confirmation(
    confirmations: List[Tuple[Observation, Observation, str]],
    width: int,
) -> Optional[Tuple[Observation, Observation, str]]:
    """Return the latest recomputed (original, retest, result) for width."""
    entries = _normalised_entries(confirmations, width)
    return entries[-1] if entries else None


def previous_confirmation_results(
    confirmations: List[Tuple[Observation, Observation, str]],
    width: int,
) -> List[Tuple[Observation, Observation, str]]:
    """
    Return earlier, genuinely different retest results for `width`.

    Entries that match the current status pair and result (including old
    duplicates or stale-result entries) are omitted. Each distinct earlier
    status pair/result is returned once, in chronological order.
    """
    entries = _normalised_entries(confirmations, width)
    if len(entries) < 2:
        return []

    current_original, current_retest, current_result = entries[-1]
    current_key = (current_original.status, current_retest.status, current_result)
    seen = set()
    previous = []
    for original, retest, result in entries[:-1]:
        key = (original.status, retest.status, result)
        if key == current_key or key in seen:
            continue
        seen.add(key)
        previous.append((original, retest, result))
    return previous


def confirmation_statuses(
    observations: List[Observation],
    confirmations: List[Tuple[Observation, Observation, str]],
) -> Dict[int, str]:
    """
    Return a status per final width: "consistent", "inconsistent" or
    "incomplete". The latest retest for each final width is used, with its
    result recomputed from the original and retest statuses.

    If narrowing is not complete (no adjacent pair), returns an empty
    dict because there are no final widths to confirm yet.
    """
    pair = find_adjacent_pair(observations)
    if pair is None:
        return {}

    statuses: Dict[int, str] = {}
    for width in pair:
        current = current_confirmation(confirmations, width)
        statuses[width] = current[2] if current is not None else "incomplete"
    return statuses


def overall_confirmation_status(
    observations: List[Observation],
    confirmations: List[Tuple[Observation, Observation, str]],
) -> str:
    """
    Combine the per-width confirmation statuses into one overall status:
    "consistent" only when every final width has been retested and
    matched; "inconsistent" if any latest retest contradicted the
    original; otherwise "incomplete".
    """
    statuses = confirmation_statuses(observations, confirmations)
    if not statuses:
        return "incomplete"

    values = list(statuses.values())
    if "inconsistent" in values:
        return "inconsistent"
    if all(value == "consistent" for value in values):
        return "consistent"
    return "incomplete"


# ---------------------------------------------------------------------------
# Report generation
# ---------------------------------------------------------------------------

def _clean_text(text: str) -> str:
    """Make text safe for a single Markdown table cell."""
    return str(text).replace("|", "\\|").replace("\n", " ").strip()


def _unique_urls(observations: List[Observation]) -> List[str]:
    """Return distinct non-empty URLs in the order they were recorded."""
    urls: List[str] = []
    for o in observations:
        if o.url and o.url not in urls:
            urls.append(o.url)
    return urls


def _issue_title(observations: List[Observation]) -> str:
    """Build a descriptive issue title from the actual observations."""
    if not observations:
        return "# Responsive layout bug report (preliminary)"

    urls = _unique_urls(observations)
    host = urlparse(urls[0]).netloc if urls else ""
    ordered = sorted_observations(observations)
    first, last = ordered[0], ordered[-1]

    if first.width == last.width:
        detail = f"at {first.width}px ({first.status})"
    else:
        detail = (f"{first.width}px ({first.status}) to "
                  f"{last.width}px ({last.status})")
    place = f" on {host}" if host else ""
    return f"# Responsive layout bug{place}: {detail}"


def generate_github_report(
    observations: List[Observation],
    confirmations: List[Tuple[Observation, Observation, str]],
) -> str:
    """
    Generate a GitHub-compatible Markdown bug report using only the data
    actually recorded by the user.

    Includes: meaningful title, website URL, problem description, expected
    behaviour, actual behaviour, browser details, tested screen widths,
    reproduction steps, observation history and confirmation results.

    `confirmations` is a list of tuples (original, retest, result).

    If narrowing or confirmation is not complete, the report clearly says
    it is preliminary and never claims those steps were completed.
    """
    lines: List[str] = []
    lines.append(_issue_title(observations))
    lines.append("")

    urls = _unique_urls(observations)
    pair = find_adjacent_pair(observations)
    overall = overall_confirmation_status(observations, confirmations)

    # --- Website URL -------------------------------------------------------
    lines.append("## Website URL")
    lines.append("")
    if urls:
        for url in urls:
            lines.append(f"- {url}")
    else:
        lines.append("- Not specified")
    lines.append("")

    # --- Problem description ----------------------------------------------
    lines.append("## Problem description")
    lines.append("")
    if not observations:
        lines.append("No observations have been recorded yet.")
    else:
        if urls:
            lines.append(f"A responsive layout issue was investigated on {urls[0]}.")
            lines.append("")
        lines.append("Observations recorded so far:")
        for o in sorted_observations(observations):
            lines.append(f"- At {o.width}px the observed status was **{o.status}**.")
        lines.append("")
        if pair is not None:
            lines.append(f"The behaviour changes between {pair[0]}px and "
                         f"{pair[1]}px (a 1px difference).")
        else:
            lines.append("The exact neighbouring screen widths have not been "
                         "identified yet.")
        if overall == "consistent":
            lines.append("Both final widths were retested and the results were consistent.")
        elif overall == "inconsistent":
            lines.append("The final confirmation retest produced inconsistent results.")
        else:
            lines.append("The final widths have not been fully confirmed by a retest yet.")
    lines.append("")

    # Preliminary warning whenever any required step is unfinished/unclear.
    reasons: List[str] = []
    if pair is None:
        reasons.append("the screen widths have not been narrowed to two adjacent widths yet")
    if overall == "incomplete":
        reasons.append("the final confirmation retest is incomplete")
    elif overall == "inconsistent":
        reasons.append("the final confirmation retest was inconsistent")
    if reasons:
        lines.append("> **Preliminary report:** " + "; ".join(reasons) + ".")
        lines.append("> Treat this issue as unconfirmed until those steps are completed.")
        lines.append("")

    # --- Expected / Actual -------------------------------------------------
    lines.append("## Expected behaviour")
    lines.append("")
    expected_values = sorted({o.expected.strip() for o in observations if o.expected.strip()})
    if expected_values:
        for e in expected_values:
            lines.append(f"- {e}")
    else:
        lines.append("- Not specified")
    lines.append("")

    lines.append("## Actual behaviour")
    lines.append("")
    actual_values = sorted({o.actual.strip() for o in observations if o.actual.strip()})
    if actual_values:
        for a in actual_values:
            lines.append(f"- {a}")
    else:
        lines.append("- Not specified")
    lines.append("")

    # --- Browser details ---------------------------------------------------
    lines.append("## Browser details")
    lines.append("")
    devices = sorted({o.device.strip() for o in observations if o.device and o.device.strip()})
    if devices:
        for d in devices:
            lines.append(f"- {d}")
    else:
        lines.append("- Not specified")
    lines.append("")

    # --- Tested screen widths ---------------------------------------------
    lines.append("## Tested screen widths")
    lines.append("")
    if observations:
        for o in sorted_observations(observations):
            lines.append(f"- {o.width}px (status: {o.status})")
    else:
        lines.append("- No widths tested yet")
    lines.append("")

    # --- Reproduction steps ------------------------------------------------
    lines.append("## Reproduction steps")
    lines.append("")
    if observations:
        for index, o in enumerate(sorted_observations(observations), start=1):
            lines.append(f"{index}. Set the viewport width to {o.width}px "
                         f"and check the element (observed: **{o.status}**).")
            if o.screenshots:
                for screenshot in o.screenshots:
                    lines.append(f"   - Screenshot: {screenshot}")
            else:
                lines.append(f"   - Screenshot: {NO_SCREENSHOT_TEXT}")
    else:
        lines.append("1. No steps recorded yet.")
    lines.append("")

    # --- Observation history ----------------------------------------------
    lines.append("## Observation history")
    lines.append("")
    if observations:
        lines.append("| Attempt | Width | Status | Device | Screenshots | Expected | Actual |")
        lines.append("| --- | --- | --- | --- | --- | --- | --- |")
        for o in sorted_observations(observations):
            lines.append(
                f"| {o.attempt} | {o.width}px | {_clean_text(o.status)} | "
                f"{_clean_text(o.device)} | "
                f"{_clean_text(format_screenshots(o.screenshots))} | "
                f"{_clean_text(o.expected) or '-'} | "
                f"{_clean_text(o.actual) or '-'} |"
            )
    else:
        lines.append("No observations recorded.")
    lines.append("")

    # --- Confirmation results ---------------------------------------------
    lines.append("## Confirmation results")
    lines.append("")
    if pair is None:
        lines.append("- Current confirmation is unavailable because the screen "
                     "widths are not yet narrowed to two adjacent widths.")
        lines.append("- Overall confirmation status: **incomplete**.")
    else:
        # Exactly one clearly labelled current result per final width.
        for width in pair:
            current = current_confirmation(confirmations, width)
            if current is None:
                lines.append(f"- At width {width}px: current confirmation result "
                             "**incomplete** (no retest comparison performed yet).")
                continue

            original, retest, result = current
            lines.append(
                f"- At width {width}px: current confirmation result **{result}** "
                f"(original status: {original.status}, "
                f"retest status: {retest.status})."
            )
            # Descriptions are supporting notes only; they never change the
            # status comparison result.
            retest_notes = []
            if retest.expected.strip():
                retest_notes.append(f"expected: {retest.expected.strip()}")
            if retest.actual.strip():
                retest_notes.append(f"actual: {retest.actual.strip()}")
            if retest_notes:
                lines.append("  - Retest supporting details: "
                             + "; ".join(retest_notes) + ".")
        lines.append(f"- Overall confirmation status: **{overall}**.")

        # Keep genuine earlier disagreements separate from the current result.
        history_lines = []
        for width in pair:
            for original, retest, result in previous_confirmation_results(confirmations, width):
                history_lines.append(
                    f"- At width {width}px: previous retest result **{result}** "
                    f"(original status: {original.status}, "
                    f"retest status: {retest.status})."
                )
        if history_lines:
            lines.append("")
            lines.append("### Previous retest history")
            lines.append("")
            lines.extend(history_lines)
    lines.append("")
    return "\n".join(lines)


def generate_retest_card(widths: List[int], url: str = "", device: str = "") -> str:
    """
    Generate a separate retest card for an independent contributor.

    Includes the website address, testing environment, instructions and
    target screen widths. It intentionally omits the original observation
    results (statuses, expected/actual text, attempts, screenshots) so the
    second contributor is not influenced by the first result.
    """
    target_widths = sorted(set(widths))

    lines: List[str] = []
    lines.append("# Independent retest card")
    lines.append("")
    lines.append("## Website address")
    lines.append("")
    lines.append(f"- {url.strip() if url and url.strip() else 'To be specified'}")
    lines.append("")

    lines.append("## Testing environment")
    lines.append("")
    if device and device.strip():
        lines.append(f"- Browser / device: {device.strip()}")
    else:
        lines.append("- Browser / device: To be specified")
    lines.append("- Viewport: use the browser's responsive/device toolbar so "
                 "the page width can be set to each target value.")
    lines.append("")

    lines.append("## Target screen widths")
    lines.append("")
    if target_widths:
        for width in target_widths:
            lines.append(f"- {width}px")
    else:
        lines.append("- No target widths specified")
    lines.append("")

    lines.append("## Instructions")
    lines.append("")
    if target_widths:
        for index, width in enumerate(target_widths, start=1):
            lines.append(f"{index}. Open the website and set the viewport width to {width}px.")
            lines.append("   - Independently record what you observe at this width "
                         "(status, behaviour details and a screenshot).")
        lines.append(f"{len(target_widths) + 1}. Repeat the check for each target width "
                     "and report your own observations.")
    else:
        lines.append("1. No target widths are available yet.")
    lines.append("")
    lines.append("This card intentionally does not include the original "
                 "observation results, so your retest stays independent.")
    lines.append("")
    return "\n".join(lines)

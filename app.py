"""
One Pixel Apart - Streamlit UI.

This app helps first-time open-source contributors collect reliable
evidence about responsive website bugs and turn it into a GitHub-ready
Markdown report.

Run with: streamlit run app.py
"""

import streamlit as st
import pandas as pd

from observability import (
    VALID_STATUSES,
    VALID_BROWSERS,
    DECISIVE_STATUSES,
    Observation,
    add_observation,
    undo_last,
    restart,
    find_interval,
    next_suggested_width,
    find_adjacent_pair,
    format_browser_details,
    format_screenshots,
    record_confirmation,
    current_confirmation,
    previous_confirmation_results,
    confirmation_statuses,
    overall_confirmation_status,
    generate_github_report,
    generate_retest_card,
    is_valid_url,
)
from ai_reviewer import (
    AIReviewError,
    MISSING_API_KEY_MESSAGE,
    build_review_summary,
    clear_ai_review,
    format_review_summary,
    get_ai_review_state,
    get_api_key,
    handle_review_click,
    initialise_ai_review_state,
    make_review_signature,
    missing_review_sections,
)

# ---------------------------------------------------------------------------
# Page config and session state
# ---------------------------------------------------------------------------

st.set_page_config(page_title="One Pixel Apart", layout="wide")

st.title("One Pixel Apart")
st.caption("Find the exact screen width where a responsive website changes, "
           "confirm it, and write a clear GitHub report.")

# Session state persists across Streamlit reruns for the whole test session.
if "observations" not in st.session_state:
    st.session_state.observations = []
if "confirmations" not in st.session_state:
    st.session_state.confirmations = []
if "test_url" not in st.session_state:
    st.session_state.test_url = ""
if "test_browser" not in st.session_state:
    st.session_state.test_browser = "Google Chrome"
if "test_browser_custom" not in st.session_state:
    st.session_state.test_browser_custom = ""
if "test_browser_extra" not in st.session_state:
    st.session_state.test_browser_extra = ""
if "test_device" not in st.session_state:
    st.session_state.test_device = "Google Chrome"
if "test_expected" not in st.session_state:
    st.session_state.test_expected = ""
if "test_actual" not in st.session_state:
    st.session_state.test_actual = ""
if "initial_span" not in st.session_state:
    st.session_state.initial_span = None
if "form_nonce" not in st.session_state:
    # Changing the nonce gives the forms fresh widget keys, so inputs such
    # as status and screenshots reset cleanly after each action.
    st.session_state.form_nonce = 0

# Stores only the generated AI review and a fingerprint of the data it used.
initialise_ai_review_state(st.session_state)

observations = st.session_state.observations
confirmations = st.session_state.confirmations
nonce = st.session_state.form_nonce

# Show a one-time success / info / error message after an action rerun.
flash = st.session_state.pop("flash", None)
if flash is not None:
    kind, text = flash
    if kind == "success":
        st.success(text)
    elif kind == "error":
        st.error(text)
    elif kind == "warning":
        st.warning(text)
    else:
        st.info(text)

# ---------------------------------------------------------------------------
# Section 1: Initial details
# ---------------------------------------------------------------------------

st.header("1. Initial details")

if not observations:
    st.caption("Enter the website, how you are testing it, and two starting "
               "widths: one where the bug shows and one where the website works.")

    with st.form("initial_details_form"):
        url = st.text_input(
            "Website address",
            value=st.session_state.test_url,
            placeholder="https://example.com",
            key=f"init_url_{nonce}",
            help="Enter a full URL starting with http:// or https://.",
        )
        browser = st.selectbox(
            "Browser",
            options=list(VALID_BROWSERS),
            index=(list(VALID_BROWSERS).index(st.session_state.test_browser)
                   if st.session_state.test_browser in VALID_BROWSERS else 0),
            key=f"init_browser_{nonce}",
            help="Choose the browser used for testing.",
        )
        custom_browser = st.text_input(
            "Custom browser name (used only when 'Other' is selected)",
            value=st.session_state.test_browser_custom,
            placeholder="e.g., Brave Browser",
            key=f"init_browser_custom_{nonce}",
        )
        extra_details = st.text_input(
            "Additional browser / device information (optional)",
            value=st.session_state.test_browser_extra,
            placeholder="e.g., DevTools device mode, Windows 11",
            key=f"init_browser_extra_{nonce}",
            help="Stored with the browser name, e.g., 'Google Chrome, DevTools device mode'.",
        )
        expected = st.text_area(
            "Expected behaviour (optional)",
            value=st.session_state.test_expected,
            key=f"init_expected_{nonce}",
            help="What should happen at these widths?",
        )
        actual = st.text_area(
            "Actual behaviour (optional)",
            value=st.session_state.test_actual,
            key=f"init_actual_{nonce}",
            help="What actually happens when the bug appears?",
        )
        col_broken, col_working = st.columns(2)
        with col_broken:
            broken_width = st.number_input(
                "Broken screen width (pixels)",
                min_value=1,
                value=None,
                step=1,
                placeholder="e.g., 320",
                key=f"init_broken_width_{nonce}",
                help="The viewport width where the bug occurs.",
            )
            broken_status = st.selectbox(
                "Status at the broken width",
                options=list(VALID_STATUSES),
                index=1,  # Missing by default
                key=f"init_broken_status_{nonce}",
            )
            broken_file = st.file_uploader(
                "Screenshot for broken width (optional)",
                type=["png", "jpg"],
                accept_multiple_files=False,
                key=f"init_broken_file_{nonce}",
                help="Attached only to the broken-width observation.",
            )
        with col_working:
            working_width = st.number_input(
                "Working screen width (pixels)",
                min_value=1,
                value=None,
                step=1,
                placeholder="e.g., 1024",
                key=f"init_working_width_{nonce}",
                help="The viewport width where the website works correctly.",
            )
            working_status = st.selectbox(
                "Status at the working width",
                options=list(VALID_STATUSES),
                index=0,  # Visible by default
                key=f"init_working_status_{nonce}",
            )
            working_file = st.file_uploader(
                "Screenshot for working width (optional)",
                type=["png", "jpg"],
                accept_multiple_files=False,
                key=f"init_working_file_{nonce}",
                help="Attached only to the working-width observation.",
            )

        start_btn = st.form_submit_button("Start narrowing")

    if start_btn:
        # Validate every initial field before touching the observation list.
        url_clean = (url or "").strip()
        browser_clean = (browser or "").strip()
        custom_clean = (custom_browser or "").strip()
        extra_clean = (extra_details or "").strip()
        device_clean = format_browser_details(
            browser_clean, custom_clean, extra_clean
        ) or "Not specified"
        error = None

        if not url_clean or not is_valid_url(url_clean):
            error = "Please enter a valid website URL starting with http:// or https://."
        elif browser_clean == "Other" and not custom_clean:
            error = "Please enter the custom browser name because 'Other' was selected."
        elif broken_width is None or working_width is None:
            error = "Please enter both a broken screen width and a working screen width."
        elif broken_width <= 0 or working_width <= 0:
            error = "Screen widths must be positive whole numbers (pixels)."
        elif broken_width == working_width:
            error = ("The broken and working widths are identical. "
                     "Enter two different widths so narrowing can start.")
        elif broken_width > working_width:
            error = ("The working width must be larger than the broken width. "
                     "Check whether the two values were swapped.")
        elif broken_status not in DECISIVE_STATUSES or working_status not in DECISIVE_STATUSES:
            error = ("Choose 'Visible' or 'Missing' for both starting widths. "
                     "Use 'Unsure' only for later observations.")
        elif broken_status == working_status:
            error = ("The two starting widths need different statuses "
                     "(for example, Missing at the broken width and Visible at the working width).")

        if error is not None:
            st.error(error)
        else:
            broken_names = [broken_file.name] if broken_file else []
            working_names = [working_file.name] if working_file else []
            ok1, msg1, _ = add_observation(
                observations, url_clean, int(broken_width), device_clean, broken_names,
                status=broken_status, expected=expected, actual=actual,
            )
            if not ok1:
                st.error(msg1)
            else:
                ok2, msg2, _ = add_observation(
                    observations, url_clean, int(working_width), device_clean, working_names,
                    status=working_status, expected=expected, actual=actual,
                )
                if not ok2:
                    # Keep the history clean if the second anchor failed.
                    undo_last(observations)
                    st.error(msg2)
                else:
                    st.session_state.test_url = url_clean
                    st.session_state.test_browser = browser_clean
                    st.session_state.test_browser_custom = custom_clean
                    st.session_state.test_browser_extra = extra_clean
                    st.session_state.test_device = device_clean
                    st.session_state.test_expected = expected
                    st.session_state.test_actual = actual
                    st.session_state.initial_span = int(working_width) - int(broken_width)
                    st.session_state.confirmations.clear()
                    st.session_state.form_nonce += 1
                    st.session_state.flash = (
                        "success",
                        "Initial widths recorded. Test the next suggested width below.",
                    )
                    st.rerun()
else:
    st.info(
        f"**Website:** {st.session_state.test_url}  \n"
        f"**Browser details:** {st.session_state.test_device}"
    )
    st.caption("Use 'Restart Test' in the observation history section to begin a new test.")

# Derived values used by the following sections.
interval = find_interval(observations)
suggested = next_suggested_width(observations)
adjacent_pair = find_adjacent_pair(observations)

# ---------------------------------------------------------------------------
# Section 2: Width testing (binary-search style narrowing)
# ---------------------------------------------------------------------------

st.header("2. Width testing")

if not observations:
    st.info("Fill in the initial details above and click **Start narrowing** to begin.")
else:
    # Progress indicators: attempts, current interval and next width.
    interval_text = f"{interval[0]}px – {interval[1]}px" if interval else "Not found yet"
    next_text = f"{suggested}px" if suggested is not None else (
        "Complete" if adjacent_pair is not None else "—"
    )
    metric_attempts, metric_interval, metric_next = st.columns(3)
    metric_attempts.metric("Attempts so far", len(observations))
    metric_interval.metric("Current interval", interval_text)
    metric_next.metric("Next suggested width", next_text)

    # Progress bar based on how much the initial interval has shrunk.
    fraction = 0.0
    if adjacent_pair is not None:
        fraction = 1.0
    elif interval is not None and st.session_state.initial_span:
        span = st.session_state.initial_span
        if span > 1:
            fraction = (span - (interval[1] - interval[0])) / (span - 1)
            fraction = max(0.0, min(1.0, fraction))
    st.progress(fraction, text=f"Narrowing progress: {round(fraction * 100)}%")

    if adjacent_pair is not None:
        w1, w2 = adjacent_pair
        st.success(
            f"Narrowing complete. Final widths are **{w1}px** and **{w2}px** "
            f"(difference: {w2 - w1}px). Attempts used: {len(observations)}. "
            "Now retest both widths in section 4."
        )
    elif suggested is not None:
        st.info(
            f"Current interval: **{interval[0]}px – {interval[1]}px**. "
            f"Try testing **{suggested}px** next, then record the result below."
        )

        with st.form(f"observation_form_{nonce}"):
            st.caption(f"Website: {st.session_state.test_url}  \n"
                       f"Browser details: {st.session_state.test_device}")
            width_main = st.number_input(
                "Tested screen width (pixels)",
                min_value=1,
                value=int(suggested),
                step=1,
                key=f"obs_width_{nonce}",
                help="The viewport width you actually tested.",
            )
            status = st.selectbox(
                "Observation status",
                options=list(VALID_STATUSES),
                index=None,
                placeholder="Choose Visible, Missing or Unsure",
                key=f"obs_status_{nonce}",
                help="Pick Unsure if you cannot tell. Unsure observations are kept in "
                     "history but do not narrow the interval.",
            )
            files_main = st.file_uploader(
                "Screenshot for this measurement (optional)",
                type=["png", "jpg"],
                accept_multiple_files=False,
                key=f"obs_files_{nonce}",
                help="Optional. A screenshot is attached only to the width you enter here.",
            )
            expected_main = st.text_input(
                "Expected behaviour (optional)",
                value=st.session_state.test_expected,
                key=f"obs_expected_{nonce}",
            )
            actual_main = st.text_area(
                "What actually happened at this width? (optional)",
                key=f"obs_actual_{nonce}",
            )
            add_btn = st.form_submit_button("Add observation")

        if add_btn:
            if width_main is None or width_main <= 0:
                st.error("Please enter a positive whole number for the tested screen width.")
            elif status is None:
                st.error("Please choose the observation status: Visible, Missing or Unsure.")
            else:
                width_value = int(width_main)
                ok, msg, _ = add_observation(
                    observations,
                    st.session_state.test_url,
                    width_value,
                    st.session_state.test_device,
                    [files_main.name] if files_main else [],
                    status=status,
                    expected=expected_main,
                    actual=actual_main,
                )
                if ok:
                    # Any change to the originals invalidates old confirmation results.
                    st.session_state.confirmations.clear()
                    st.session_state.form_nonce += 1
                    nxt = next_suggested_width(observations)
                    if nxt is not None:
                        flash_text = f"{msg} Next suggested width: {nxt}px."
                    else:
                        flash_text = f"{msg} Narrowing complete — proceed to final confirmation."
                    st.session_state.flash = ("success", flash_text)
                    st.rerun()
                else:
                    st.error(msg)
    elif observations:
        # This can happen with a single observation or if no interval remains.
        st.warning(
            "No narrowing interval is available right now. "
            "Undo the last observation or restart the test."
        )

# ---------------------------------------------------------------------------
# Section 3: Observation history
# ---------------------------------------------------------------------------

st.header("3. Observation history")

if observations:
    history_rows = pd.DataFrame({
        "Attempt": [o.attempt for o in observations],
        "Width": [f"{o.width}px" for o in observations],
        "Status": [o.status for o in observations],
        "How it was tested": [o.device for o in observations],
        "Screenshots": [format_screenshots(o.screenshots) for o in observations],
        "Expected": [o.expected.strip() or "—" for o in observations],
        "Actual": [o.actual.strip() or "—" for o in observations],
    })
    st.dataframe(history_rows, width="stretch", hide_index=True)
    st.caption(f"Total attempts recorded: {len(observations)}")
else:
    st.info("No observations recorded yet.")

col_undo, col_restart = st.columns(2)
with col_undo:
    if st.button("Undo last observation", disabled=not observations):
        if undo_last(observations):
            # The previous interval is simply recomputed from the remaining list.
            st.session_state.confirmations.clear()
            st.session_state.form_nonce += 1
            st.session_state.flash = (
                "info",
                "Last observation removed. The previous interval has been restored.",
            )
        st.rerun()

with col_restart:
    if st.button("Restart test", disabled=not observations and not confirmations):
        restart(observations)
        st.session_state.confirmations.clear()
        st.session_state.initial_span = None
        st.session_state.test_url = ""
        st.session_state.test_browser = "Google Chrome"
        st.session_state.test_browser_custom = ""
        st.session_state.test_browser_extra = ""
        st.session_state.test_device = "Google Chrome"
        st.session_state.test_expected = ""
        st.session_state.test_actual = ""
        clear_ai_review(st.session_state)
        st.session_state.form_nonce += 1
        st.session_state.flash = (
            "info",
            "Test restarted. All observations, confirmation results, reports "
            "and AI review were cleared.",
        )
        st.rerun()

# ---------------------------------------------------------------------------
# Section 4: Final confirmation (retest both final screen widths)
# ---------------------------------------------------------------------------

st.header("4. Final confirmation")

if observations and adjacent_pair is None:
    st.info(
        "Final confirmation becomes available after narrowing reaches two "
        "adjacent widths (a 1px difference)."
    )
elif adjacent_pair is not None:
    w1, w2 = adjacent_pair
    statuses = confirmation_statuses(observations, confirmations)
    overall = overall_confirmation_status(observations, confirmations)

    st.caption(
        "Retest both final widths yourself. Only the observation status "
        "(Missing/Visible) is compared; expected/actual descriptions are kept "
        "as supporting notes and different wording does not affect the result. "
        "Unsure retests stay unconfirmed."
    )

    if overall == "consistent":
        st.success("Overall confirmation: **consistent** — both final widths "
                   "were retested and matched the original observations.")
    elif overall == "inconsistent":
        st.error("Overall confirmation: **inconsistent** — at least one retest "
                 "disagreed with the original observation.")
    else:
        st.warning("Overall confirmation: **incomplete** — one or both final "
                   "widths still need a decisive retest (Missing or Visible).")

    for column, width in zip(st.columns(2), adjacent_pair):
        with column:
            original = next(o for o in observations if o.width == width)
            current = statuses[width]
            latest_entry = current_confirmation(confirmations, width)
            previous_results = previous_confirmation_results(confirmations, width)

            st.subheader(f"{width}px")
            st.markdown(f"**Original observation:** {original.status}")

            if current == "consistent":
                st.success("Current confirmation result: **consistent**")
            elif current == "inconsistent":
                st.error("Current confirmation result: **inconsistent**")
            else:
                st.warning("Current confirmation result: **incomplete** — not "
                           "retested yet, or the retest was Unsure.")

            if latest_entry is not None:
                retest = latest_entry[1]
                st.caption(f"Latest retest status: {retest.status}")
            if previous_results:
                history_text = "; ".join(
                    f"{result} (original: {orig.status}, retest: {rt.status})"
                    for orig, rt, result in previous_results
                )
                st.caption(f"Previous retest history: {history_text}")

            with st.form(f"retest_form_{width}_{nonce}"):
                retest_status = st.selectbox(
                    "Status after retesting",
                    options=list(VALID_STATUSES),
                    index=None,
                    placeholder="Choose Visible, Missing or Unsure",
                    key=f"retest_status_{width}_{nonce}",
                )
                retest_expected = st.text_input(
                    "Expected behaviour (retest)",
                    value=original.expected,
                    key=f"retest_expected_{width}_{nonce}",
                )
                retest_actual = st.text_area(
                    "What did you observe during the retest?",
                    key=f"retest_actual_{width}_{nonce}",
                )
                compare_btn = st.form_submit_button(f"Compare retest at {width}px")

            if compare_btn:
                if retest_status is None:
                    st.error("Please choose Visible, Missing or Unsure for the retest.")
                else:
                    retest = Observation(
                        attempt=original.attempt,
                        width=original.width,
                        status=retest_status,
                        device=original.device,
                        screenshots=list(original.screenshots),
                        expected=retest_expected,
                        actual=retest_actual,
                        url=original.url,
                    )
                    # Recomputes the result and avoids duplicate entries for
                    # repeated identical comparisons.
                    result = record_confirmation(confirmations, original, retest)
                    if result == "consistent":
                        st.session_state.flash = (
                            "success",
                            f"Retest at {width}px is consistent with the original observation.",
                        )
                    elif result == "inconsistent":
                        st.session_state.flash = (
                            "error",
                            f"Retest at {width}px is inconsistent with the original observation.",
                        )
                    else:
                        st.session_state.flash = (
                            "warning",
                            f"Retest at {width}px is incomplete because an Unsure "
                            "status cannot confirm the observation.",
                        )
                    st.rerun()

# ---------------------------------------------------------------------------
# Section 5: GitHub issue report and independent retest card
# ---------------------------------------------------------------------------

st.header("5. Issue report and retest card")

col_report, col_card = st.columns(2)

with col_report:
    st.subheader("GitHub issue report")
    st.caption("Generated only from your recorded observations and comparisons.")
    if st.button("Generate issue report"):
        if not observations:
            st.warning("Add at least one observation before generating a report.")
        else:
            report = generate_github_report(observations, confirmations)
            st.markdown(report)
            st.download_button(
                "Download issue.md",
                data=report,
                file_name="issue.md",
                mime="text/markdown",
            )

with col_card:
    st.subheader("Independent retest card")
    st.caption("Contains only the website, environment, instructions and target "
               "widths — never the original results.")
    if st.button("Generate retest card"):
        if not observations:
            st.warning("Add observations before generating a retest card.")
        else:
            if adjacent_pair is not None:
                target_widths = list(adjacent_pair)
                st.caption("Targets: the final pair of adjacent widths.")
            else:
                target_widths = sorted({o.width for o in observations})
                st.caption("Narrowing is not complete, so all tested widths are listed.")
            card_url = st.session_state.test_url or next(
                (o.url for o in observations if o.url), ""
            )
            card_device = st.session_state.test_device or next(
                (o.device for o in observations if o.device), ""
            )
            card = generate_retest_card(
                target_widths,
                url=card_url,
                device=card_device,
            )
            st.markdown(card)
            st.download_button(
                "Download retest_card.md",
                data=card,
                file_name="retest_card.md",
                mime="text/markdown",
            )

# ---------------------------------------------------------------------------
# Section 6: AI Bug Report Reviewer (optional OpenRouter integration)
# ---------------------------------------------------------------------------

st.header("6. AI Bug Report Reviewer")

st.write(
    "Get constructive feedback from an AI reviewer acting like an experienced "
    "open-source maintainer. It can point out missing details and suggest how "
    "to make your bug report easier to reproduce before you submit it. The "
    "review is optional and never changes your recorded observations."
)

# Prepare the same minimal summary that is shown in the preview and sent to AI.
review_summary = build_review_summary(observations, confirmations)
review_preview = format_review_summary(review_summary)
review_signature = make_review_signature(review_summary)

with st.expander("Preview of the information that will be sent to the AI", expanded=True):
    st.code(review_preview, language="text")

st.caption(
    "Privacy: only the summary above is sent. Website URLs, the text of your "
    "expected/actual descriptions, screenshot files, raw logs, personal "
    "information and API keys are not included."
)

# The key is used locally for the request only; it is never shown or stored
# in session state. The rest of the app continues to work without it.
try:
    api_key = get_api_key()
except Exception:
    api_key = ""

if not api_key:
    st.info(MISSING_API_KEY_MESSAGE)
if not observations:
    st.info("Add at least one observation before requesting an AI review.")

current_review_state = get_ai_review_state(st.session_state, review_signature)
stored_review = st.session_state.ai_review
button_label = "Regenerate review" if stored_review else "Review with AI"
# A distinct widget key after the first review means an accidental double-click
# on the original button cannot trigger a second quota-consuming request.
button_key = "ai_review_regenerate_button" if stored_review else "ai_review_generate_button"
review_clicked = st.button(
    button_label,
    type="primary",
    disabled=(not observations or not api_key),
    key=button_key,
)

if review_clicked:
    with st.spinner("Reviewing your bug report with AI..."):
        try:
            handle_review_click(
                st.session_state,
                clicked=True,
                summary_text=review_preview,
                signature=review_signature,
                observation_count=len(observations),
                api_key=api_key,
            )
        except AIReviewError as exc:
            st.session_state.flash = ("error", str(exc))
        else:
            st.session_state.flash = (
                "success",
                "AI review generated. Review its suggestions carefully before "
                "using them to update your report.",
            )
    st.rerun()

if stored_review and current_review_state == "outdated":
    st.warning(
        "The existing AI review is outdated because the recorded observations "
        "or confirmation results changed. Regenerate it to review the current "
        "test data."
    )
    with st.expander("View outdated AI review (from earlier test data)", expanded=False):
        st.markdown(stored_review)
elif stored_review:
    st.subheader("AI-generated review")
    st.caption(
        "These are AI-generated suggestions, not recorded test results. Check "
        "them before changing your report or sharing it."
    )
    missing_sections = missing_review_sections(stored_review)
    if missing_sections:
        st.warning(
            "The AI response did not include all requested section headings: "
            + ", ".join(missing_sections)
            + ". The response is shown as returned."
        )
    st.markdown(stored_review)

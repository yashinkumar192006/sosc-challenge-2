# AI Development Log — One Pixel Apart

*AI-assisted reference draft. ChatGPT helped me plan prompts and tests. Codex corrected the documentation screenshots and wrote this draft from my OpenCode session and test results.*

## 1. Which tool and model did I use?

I used **OpenCode Desktop** with [Flint 1.1 Free](https://huggingface.co/RecursiveSI/flint-v1.1) to build the Streamlit interface, implement the width search and write tests for retest confirmation.

I used **OpenRouter** with `openrouter/free` for the optional AI Bug Report Reviewer. Clicking **Review with AI** sends a summary of the recorded test data for feedback.

## 2. Which prompt helped me the most and why?

> How can we develop the core application independently of the optional AI API?

I wanted someone cloning the project for the first time to be able to try it without setting up an API key.

This prompt helped me separate the review from the reporting process. I learned that the app could generate `issue.md` and `retest_card.md` directly from the observations, even when OpenRouter was unavailable.

## 3. When was the AI wrong?

During a simulated test, I checked whether the **Download PDF** button appeared at two adjacent widths. Both retests showed red warnings even though I had selected the same statuses again.

| Width | Original | Retest | Incorrect result |
|---|---|---|---|
| 375px | Missing | Missing | Inconsistent |
| 376px | Visible | Visible | Inconsistent |

The comparison logic treated a change in my wording as a change in the button’s visibility.

I asked OpenCode to compare the status at each width and keep my descriptions as notes.

I repeated the test with different wording. Both widths and the overall result turned green and showed **consistent**.

## 4. Which important decision did I make and why?

I decided to check what a maintainer would receive by opening both downloaded files. The app showed **consistent**, but `issue.md` listed conflicting results for the same width.

I asked for one current result per width and a separate history of earlier disagreements.

A first-time contributor can now tell which result to report, and a maintainer can still see whether the behaviour changed during testing.
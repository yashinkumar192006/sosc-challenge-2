# One Pixel Apart

A responsive website bug-reporting assistant that helps beginner open-source contributors identify the exact screen width where a website's layout changes and generate a structured GitHub issue report.

## 1. Problem Statement

Many beginners in open-source development encounter website layout problems while using mobile devices or smaller screens. However, they often struggle to explain these problems accurately when reporting them to project maintainers.

A beginner might report that a download button disappears on mobile without mentioning the exact screen width, browser environment or steps required to reproduce the issue.

This makes it difficult for maintainers to reproduce, investigate and resolve the reported problem.

Even a difference of one pixel in the viewport width can change the behaviour of a responsive website.

## 2. Proposed Solution

One Pixel Apart helps contributors systematically identify the screen width at which a responsive website changes its behaviour.

The application guides users through a series of width measurements, records their observations, narrows the interval between working and broken layouts, and helps confirm the final results.

It then generates a structured GitHub issue report that contributors can share with project maintainers.

An optional AI-powered reviewer provides feedback on the completeness and reproducibility of the recorded information.

## 3. Key Features

- Guided responsive website testing.
- Binary search-based screen width narrowing.
- Identification of adjacent screen widths with different behaviours.
- Individual screenshot support for observations.
- Browser and device information recording.
- Observation history tracking.
- Undo and restart functionality.
- Final confirmation through independent retesting.
- Detection of inconsistent observations.
- GitHub issue report generation.
- Independent retest card generation.
- Downloadable Markdown reports.
- Optional AI-powered bug report reviewer.
- Privacy-conscious AI data handling.

## 4. How It Works

The application uses a binary search approach to narrow the interval between two screen widths.

The user provides one width where a problem occurs and another width where the website works correctly.

The application calculates a suggested intermediate width. The user tests the website at that width and records whether the selected element is visible or missing.

Based on the observation, the application reduces the interval and suggests another width.

This process continues until the two remaining widths differ by one pixel.

### Simulated Testing Scenario

Consider a Study Materials website where a Download PDF button disappears at smaller screen widths.

| Attempt | Screen Width | Observation |
|---------|-------------|-------------|
| 1 | 360px | Missing |
| 2 | 424px | Visible |
| 3 | 392px | Visible |
| 4 | 376px | Visible |
| 5 | 368px | Missing |
| 6 | 372px | Missing |
| 7 | 374px | Missing |
| 8 | 375px | Missing |

### Final Result

- Last observed broken width — 375px
- First observed working width — 376px
- Difference — 1px
- Total observations — 8

The user then retests both final widths to confirm whether the behaviour is reproducible.

This simulated scenario demonstrates how the application works. Actual results depend on the website being tested.

The narrowing algorithm assumes that the selected behaviour changes consistently within the tested interval.

## 5. Technologies Used

| Technology | Purpose |
|------------|---------|
| Python | Application logic and data processing |
| Streamlit | Interactive user interface |
| Requests | Communication with the OpenRouter API |
| Python-dotenv | Loading environment variables |
| OpenRouter API | AI-powered bug report feedback |
| Streamlit Session State | Maintaining observations and AI review state |
| Unittest | Automated testing |
| Git | Version control |
| GitHub | Source code hosting |

## 6. Project Structure

```text
sosc-challenge-2/
├── docs/
│   ├── samples/
│   │   ├── CampusNotes-sample-375.png
│   │   └── CampusNotes-sample-376.png
│   ├── ai-data-preview.png
│   ├── ai-feature.png
│   ├── ai-review-feedback.png
│   ├── final-confirmation.png
│   ├── retest-card.png
│   └── width-testing.png
├── .gitignore
├── AI-LOG.md
├── README.md
├── ai-session.md
├── ai_reviewer.py
├── app.py
├── observability.py
├── requirements.txt
├── test_ai_reviewer.py
└── test_observability.py
```

### File Responsibilities

| File | Description |
|------|-------------|
| app.py | Streamlit interface and application workflow |
| observability.py | Width narrowing, observation management, confirmation and report generation |
| ai_reviewer.py | AI API integration, summary preparation and error handling |
| test_observability.py | Automated tests for core application functionality |
| test_ai_reviewer.py | Automated tests for the AI reviewer |
| requirements.txt | Required Python dependencies |
| ai-session.md | Exported AI development conversation |
| AI-LOG.md | Personal reflection on AI-assisted development |
| docs/ | Application demonstration screenshots |

## 7. Installation and Setup

### Prerequisites

Ensure the following software is installed on your computer.

- Python
- Git
- A modern web browser
- Git Bash or a compatible terminal

The application was developed using Python 3.14.6 on Windows 11.

The following installation commands are intended for Windows Git Bash.

### Step 1 — Clone the Repository

```bash
git clone https://github.com/yashinkumar192006/sosc-challenge-2.git
```

### Step 2 — Navigate to the Project Directory

```bash
cd sosc-challenge-2
```

### Step 3 — Create a Virtual Environment

```bash
python -m venv .venv
```

### Step 4 — Activate the Virtual Environment

For Windows Git Bash:

```bash
source .venv/Scripts/activate
```

For Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

For macOS or Linux:

```bash
source .venv/bin/activate
```

### Step 5 — Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### Step 6 — Verify Dependencies

```bash
python -m pip check
```

### Step 7 — Run the Application

```bash
python -m streamlit run app.py
```

### Step 8 — Open the Application

Streamlit normally opens the application automatically in your default browser.

Alternatively, open the following address or the local URL displayed in your terminal.

```text
http://localhost:8501
```

To stop the application, press Ctrl + C in the terminal.

## 8. How to Use the Application

### 8.1 Initial Details

Enter the following information.

- Website address.
- Browser name.
- Additional browser or device information.
- Expected behaviour.
- Actual behaviour.
- Screen width where the problem occurs.
- Screen width where the website works correctly.
- Observation status at both widths.
- Optional screenshots for each width.

Click **Start narrowing** to begin testing.

### 8.2 Width Testing

The application suggests an intermediate screen width.

Open the website being tested in a separate browser tab.

In Google Chrome, follow these steps.

1. Press F12 to open Developer Tools.
2. Press Ctrl + Shift + M to enable device mode.
3. Select Responsive mode.
4. Enter the suggested viewport width.
5. Observe whether the selected website element is visible or missing.
6. Record the observation in One Pixel Apart.
7. Repeat until the interval reaches one pixel.

The application displays the current interval, number of attempts, suggested width and narrowing progress.

### 8.3 Observation History

The observation history records the measurements collected during testing.

Each observation can contain the screen width, visibility status, testing environment, supporting screenshot and behaviour descriptions.

Use **Undo last observation** to remove an incorrect measurement.

Use **Restart test** to clear the current session and begin again.

### 8.4 Final Confirmation

Once the narrowing process is complete, independently retest both final screen widths.

Record the latest observation at each width and compare it with the original observation.

The application supports three confirmation results.

| Result | Meaning |
|--------|---------|
| Consistent | The retest matches the original observation |
| Inconsistent | The retest differs from the original observation |
| Incomplete | The retest is missing or uncertain |

The comparison uses the recorded visibility status. Supporting descriptions provide additional context.

### 8.5 GitHub Issue Report

Click **Generate issue report** to create a structured bug report.

The report includes relevant information such as:

- Problem description.
- Expected behaviour.
- Actual behaviour.
- Browser and testing environment.
- Tested screen widths.
- Reproduction steps.
- Observation history.
- Screenshot references.
- Confirmation results.

Download the generated Markdown report and review it before submitting it as a GitHub issue.

Supporting screenshots should be attached separately when submitting the issue.

### 8.6 Independent Retest Card

Click **Generate retest card** to create an independent verification document.

The card contains the website address, testing environment, target widths and testing instructions.

The original observation results are excluded so another contributor can independently verify the behaviour without being influenced by the previous findings.

## 9. Bonus Feature — AI Bug Report Reviewer

One Pixel Apart includes an optional AI-powered bug report reviewer designed to help beginner contributors improve their reports before submitting them.

The reviewer uses the OpenRouter API to analyse a structured summary of the recorded testing information.

### AI Integration Details

| Property | Details |
|----------|---------|
| API Provider | OpenRouter |
| Model Router | openrouter/free |
| Request Method | HTTP POST |
| Authentication | Bearer token |
| Request Timeout | 30 seconds |
| Response Format | Markdown |
| API Key Storage | Local environment variable |

### AI API Endpoint

```text
https://openrouter.ai/api/v1/chat/completions
```

### AI Reviewer Functionality

The reviewer is instructed to provide feedback under six sections.

1. Report Summary
2. Missing Information
3. Suggested Improvements
4. Reproducibility Feedback
5. One Important Follow-up Question
6. Why This Question Matters

The feedback helps contributors identify missing testing details, improve reproducibility and understand what information a project maintainer may need.

The AI reviewer does not automatically modify the recorded observations or submit GitHub issues.

### How to Use the AI Reviewer

1. Enter the initial testing details.
2. Record observations.
3. Complete the width narrowing process.
4. Retest the final widths.
5. Scroll to the AI Bug Report Reviewer section.
6. Expand the information preview.
7. Verify the information that will be sent.
8. Click **Review with AI**.
9. Wait for the generated response.
10. Review the suggestions before updating the bug report.

Users can request another response using the **Regenerate review** button.

If the underlying testing information changes, the previous review is marked as outdated.

## 10. API Key Configuration

The AI feature requires an OpenRouter API key.

All core application features can be used without an API key.

### Step 1 — Create an OpenRouter Account

Visit [OpenRouter](https://openrouter.ai/) and sign in or create an account.

### Step 2 — Generate an API Key

Open the [OpenRouter API Keys](https://openrouter.ai/settings/keys) page and create a new API key.

### Step 3 — Create the Environment File

Create a file named `.env` in the project's root directory alongside `app.py`.

```text
sosc-challenge-2/
├── .env
├── .gitignore
├── app.py
├── ai_reviewer.py
└── requirements.txt
```

### Step 4 — Add the API Key

Add the following line to the `.env` file.

```env
OPENROUTER_API_KEY=your_api_key_here
```

Replace the placeholder with your own OpenRouter API key.

### Step 5 — Protect the API Key

Ensure `.env` is included in `.gitignore`.

Never upload the `.env` file to GitHub or include your API key in source code, screenshots, documentation or AI conversations.

### Step 6 — Restart the Application

Stop the running Streamlit application using Ctrl + C and restart it.

```bash
python -m streamlit run app.py
```

The AI reviewer should become available when the API key is configured and observations have been recorded.

The availability of free AI models depends on OpenRouter service availability and usage limits.

## 11. Application Screenshots

In this simulated CampusNotes example, **Download PDF** disappears when the viewport shrinks by one pixel. The two sample images below show what to look for.

| 375px · Missing | 376px · Visible |
| --- | --- |
| ![At 375 pixels, only Preview appears](docs/samples/CampusNotes-sample-375.png) | ![At 376 pixels, Download PDF appears next to Preview](docs/samples/CampusNotes-sample-376.png) |

To repeat this short demo, use `https://example.com/notes` as a sample address and upload each image at its matching width. Use the images as the test evidence. The example address is a placeholder.

This demo starts at 375px and 376px, so the app records two observations and goes straight to confirmation. The eight-observation walkthrough in Section 4 starts farther apart, at 360px and 424px.

### Width Testing and Observation History

![Observation history pairs the missing button with the 375px image and the visible button with the 376px image](docs/width-testing.png)

### Final Confirmation

![Both retests match the original observations at 375px and 376px](docs/final-confirmation.png)

### Independent Retest Card

![Retest card gives both target widths without revealing the first tester’s results](docs/retest-card.png)

### AI Reviewer Data Preview

![Preview of the two observations and confirmation statuses sent for review](docs/ai-data-preview.png)

### AI-Generated Bug Report Review

![The AI reviewer summarises both widths and the one-pixel change](docs/ai-feature.png)

### AI Suggestions and Reproducibility Feedback

![Feedback asks which element changed and how the viewport was adjusted](docs/ai-review-feedback.png)

## 12. Privacy and Security

The application limits the information shared with the external AI service.

The AI reviewer receives a structured summary containing relevant testing information.

### Information included in the AI summary

- Number of recorded observations.
- Initial screen widths.
- Current narrowing interval.
- Final screen widths.
- Confirmation results.
- Screenshot availability counts.
- Availability of expected and actual descriptions.
- Browser and testing environment details.

### Information excluded from the AI summary

- Website addresses.
- Screenshot images.
- Screenshot filenames.
- Expected and actual behaviour descriptions.
- Observation notes.
- Raw application logs.
- API keys and credentials.

Users can preview the summary before sending it to the AI service.

Avoid entering personal or confidential information in browser and device information fields because these details are included in the summary.

API authentication is handled by the Python application using an environment variable.

## 13. Error Handling

The AI integration handles common failure scenarios, including:

- Missing API keys.
- Invalid API credentials.
- Rate limits.
- Insufficient API credits.
- Network connection failures.
- Request timeouts.
- Service unavailability.
- Empty or malformed API responses.
- Incomplete AI-generated review sections.

The application provides user-friendly feedback when errors occur.

The core testing and report-generation features remain available when the AI service cannot be used.

## 14. Testing

The project includes automated tests for both the core application logic and the AI integration.

### Run Core Functionality Tests

```bash
python -m unittest test_observability
```

### Run AI Reviewer Tests

```bash
python -m unittest test_ai_reviewer
```

### Run All Tests

```bash
python -m unittest test_observability test_ai_reviewer
```

### Test Coverage Areas

- Screen width narrowing.
- Observation management.
- Final confirmation.
- Consistent and inconsistent retests.
- Screenshot references.
- Report generation.
- Independent retest card generation.
- API request construction.
- API response processing.
- Error handling.
- Privacy-related data exclusions.
- AI review state management.

The AI integration tests use mocked API responses so the automated tests can run without a real API key or live API requests.

## 15. Limitations

- Users must manually test the target website at the suggested screen widths.
- The application depends on the accuracy of user observations.
- Binary search assumes a consistent transition within the selected interval.
- Websites with multiple layout changes may require separate testing intervals.
- The AI reviewer requires an internet connection and a valid API key.
- AI-generated feedback may contain inaccuracies and should be reviewed before use.
- The application generates GitHub-ready Markdown reports. Users submit the reviewed reports to GitHub themselves.

## 16. Future Improvements

- Automated browser-based viewport testing.
- Support for additional layout problems such as overlapping and overflowing elements.
- Screenshot comparison.
- Cross-browser testing.
- Direct GitHub issue integration.
- Exporting and restoring previous testing sessions.

## 17. Project Purpose

One Pixel Apart was developed for the SOSC Recruitment Round 2 Technical Challenge for second-year students.

The project addresses the challenge theme of building a small tool that makes open-source participation easier for beginners.

Its purpose is to help contributors turn a responsive website problem into a clear, structured and reproducible bug report that project maintainers can investigate.
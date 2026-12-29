# AI Development Log — One Pixel Apart

## 1. Which tool and model did I use?

- AI Development Tool — OpenCode Desktop
- Selected Model — Flint 1.1 Free
- Hugging Face Link — https://huggingface.co/RecursiveSI/flint-v1.1
- Bonus API Provider — OpenRouter
- Bonus Model Router — openrouter/free

[Explain how you used these tools during development and disclose any additional AI assistance accurately.]

## 2. Which prompt helped me the most and why?

### Original Prompt

[Paste the exact prompt from your ai-session.md file that helped you the most.]

### Why This Prompt Was Helpful

[Explain what problem you faced, what the prompt helped you accomplish and what you learned from the response.]

## 3. When Was the AI Wrong?

### Incident — Incorrect Retest Confirmation

During application testing, the following observations were recorded.

| Screen Width | Original Status | Retest Status | Incorrect Result |
|-------------|----------------|---------------|------------------|
| 375px | Missing | Missing | Inconsistent |
| 376px | Visible | Visible | Inconsistent |

Both retest statuses matched their original observations, but the application incorrectly displayed inconsistent confirmation results.

### How I Discovered the Mistake

[Describe how you noticed the incorrect red confirmation messages during manual testing.]

### How I Corrected It

[Explain how the comparison logic was corrected to compare visibility statuses independently of differences in descriptive wording.]

### How I Verified the Correction

[Describe your repeated testing and the successful green confirmation results.]

## 4. Which Important Decision Did I Make Myself and Why?

### My Decision

[Describe an important project decision that you genuinely made independently.]

### Reason Behind My Decision

[Explain why you considered this decision important for beginner open-source contributors.]

### Impact on the Project

[Explain how your decision improved the application's usability, reliability or usefulness.]
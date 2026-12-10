"""Fill-in-the-blank prompt templates.

Each template has [BRACKETED] blanks you replace with your own details.
"""

from __future__ import annotations

TEMPLATES = {
    "explain": {
        "description": "Explain a topic at the right level",
        "body": (
            "You are a patient teacher.\n\n"
            "Explain [TOPIC] to [WHO, e.g. a high-school student with no background].\n\n"
            "Requirements:\n"
            "- Start with a one-sentence plain-English summary.\n"
            "- Use one everyday analogy.\n"
            "- Define any technical term the first time you use it.\n"
            "- Keep it under [LENGTH, e.g. 300] words.\n\n"
            "Output format: a short summary, then 3-5 bullet points, then one example."
        ),
    },
    "summarize": {
        "description": "Summarize a document or article",
        "body": (
            "Summarize the text below for [WHO WILL READ IT].\n\n"
            "Requirements:\n"
            "- Keep only the points that matter for [PURPOSE].\n"
            "- Do not add facts that are not in the text.\n"
            "- At most [N] bullet points.\n\n"
            "Output format: a one-line headline, then bullet points, then \"Open questions:\" if anything is unclear.\n\n"
            "Text:\n\"\"\"\n[PASTE TEXT HERE]\n\"\"\""
        ),
    },
    "email": {
        "description": "Write a clear email",
        "body": (
            "Write an email to [RECIPIENT AND THEIR ROLE] about [SUBJECT].\n\n"
            "Context: [WHAT HAPPENED / WHY YOU ARE WRITING].\n"
            "Goal: I want them to [ACTION YOU WANT].\n\n"
            "Requirements:\n"
            "- Tone: [friendly / formal / direct].\n"
            "- Under [N] words.\n"
            "- One clear ask, stated near the top.\n\n"
            "Output format: a subject line, then the email body."
        ),
    },
    "cover-letter": {
        "description": "Cover letter for a job or internship",
        "body": (
            "You are a hiring manager who has read thousands of cover letters.\n\n"
            "Write a cover letter for the [ROLE] position at [COMPANY].\n\n"
            "About me: [2-3 SENTENCES: SCHOOL, SKILLS, PROJECTS].\n"
            "Job posting highlights: [PASTE KEY REQUIREMENTS].\n\n"
            "Requirements:\n"
            "- Connect each of my projects to a specific requirement.\n"
            "- No clichés like \"I am passionate about\".\n"
            "- Under 300 words, 3-4 paragraphs.\n\n"
            "Output format: the letter only, ready to paste."
        ),
    },
    "resume-bullets": {
        "description": "Turn experience into strong resume bullets",
        "body": (
            "Rewrite the experience below as resume bullet points for a [TARGET ROLE] application.\n\n"
            "Experience: [DESCRIBE WHAT YOU DID, IN ANY WORDS].\n\n"
            "Requirements:\n"
            "- Start each bullet with a strong past-tense verb.\n"
            "- Include a number or result in each bullet where honest.\n"
            "- Do not invent results I did not mention.\n"
            "- 3-5 bullets, each under 25 words.\n\n"
            "Output format: a bullet list."
        ),
    },
    "study-plan": {
        "description": "Make a study plan for a test or skill",
        "body": (
            "You are an experienced tutor.\n\n"
            "Create a study plan to learn [SUBJECT] for [GOAL, e.g. a final exam on DATE].\n\n"
            "About me: my current level is [LEVEL] and I can study [HOURS] hours per week.\n\n"
            "Requirements:\n"
            "- Break it into weeks with specific topics each week.\n"
            "- Include one way to test myself each week.\n"
            "- Point out the topics most likely to cause trouble.\n\n"
            "Output format: a table with columns Week | Topics | Practice | Self-test."
        ),
    },
    "workout-plan": {
        "description": "Build a workout routine",
        "body": (
            "You are a certified personal trainer.\n\n"
            "Create a [N]-week workout plan for me.\n\n"
            "About me: goal [GOAL], level [BEGINNER/INTERMEDIATE/ADVANCED], "
            "[N] days per week, [MINUTES] minutes per session, equipment: [EQUIPMENT].\n"
            "Injuries or limits: [ANY].\n\n"
            "Requirements:\n"
            "- Include warm-up and cool-down.\n"
            "- Give sets, reps and rest for each exercise.\n"
            "- Explain how to progress each week.\n\n"
            "Output format: one table per week (Day | Exercise | Sets x Reps | Rest)."
        ),
    },
    "code": {
        "description": "Ask for code that does one job",
        "body": (
            "You are a senior [LANGUAGE] developer.\n\n"
            "Write [LANGUAGE] code that [WHAT IT SHOULD DO].\n\n"
            "Input: [WHAT GOES IN, with an example].\n"
            "Expected output: [WHAT SHOULD COME OUT, with an example].\n\n"
            "Requirements:\n"
            "- Only use [ALLOWED LIBRARIES or \"the standard library\"].\n"
            "- Handle these edge cases: [LIST].\n"
            "- Add short comments for non-obvious lines.\n\n"
            "Output format: one code block, then a 3-line explanation of how to run it."
        ),
    },
    "debug": {
        "description": "Get help fixing an error",
        "body": (
            "Help me fix a bug in my [LANGUAGE / TOOL] project.\n\n"
            "What I expected: [EXPECTED].\n"
            "What happened instead: [ACTUAL].\n"
            "Error message:\n```\n[PASTE ERROR]\n```\n"
            "Relevant code:\n```\n[PASTE CODE]\n```\n\n"
            "Requirements:\n"
            "- Explain the cause in plain English first.\n"
            "- Then give the smallest change that fixes it.\n\n"
            "Output format: Cause, Fix (code block), How to check it worked."
        ),
    },
    "brainstorm": {
        "description": "Generate a list of ideas",
        "body": (
            "Brainstorm [N] ideas for [WHAT].\n\n"
            "Context: [WHO IT'S FOR / WHY].\n\n"
            "Requirements:\n"
            "- Make the ideas different from each other, not variations of one idea.\n"
            "- Avoid [THINGS YOU DON'T WANT].\n"
            "- Mark the 3 you think are strongest and say why.\n\n"
            "Output format: a numbered list, one line per idea."
        ),
    },
    "compare": {
        "description": "Compare options and recommend one",
        "body": (
            "Compare [OPTION A] and [OPTION B] for [MY SITUATION].\n\n"
            "What matters most to me: [CRITERIA, e.g. cost, ease of use, speed].\n\n"
            "Requirements:\n"
            "- Be specific; no \"it depends\" without saying on what.\n"
            "- End with a clear recommendation for my situation.\n\n"
            "Output format: a table (Criterion | A | B), then a 2-sentence recommendation."
        ),
    },
    "social-post": {
        "description": "Write a social media post",
        "body": (
            "Write a [PLATFORM] post about [TOPIC].\n\n"
            "Audience: [WHO FOLLOWS YOU].\n"
            "Goal: [GET CLICKS / SHARE NEWS / START DISCUSSION].\n\n"
            "Requirements:\n"
            "- Tone: [CASUAL / PROFESSIONAL / FUNNY].\n"
            "- Under [N] characters.\n"
            "- End with [A QUESTION / A LINK / A CALL TO ACTION].\n\n"
            "Output format: 3 versions to choose from."
        ),
    },
    "story": {
        "description": "Write a short story",
        "body": (
            "Write a short story about [PREMISE].\n\n"
            "Genre: [GENRE]. Audience: [AGE / READER].\n"
            "Main character: [NAME AND ONE TRAIT].\n\n"
            "Requirements:\n"
            "- About [N] words.\n"
            "- Show, don't tell; use dialogue.\n"
            "- End with [A TWIST / A HOPEFUL NOTE / AN OPEN ENDING].\n\n"
            "Output format: a title, then the story."
        ),
    },
    "interview-prep": {
        "description": "Practice for a job interview",
        "body": (
            "You are an interviewer for a [ROLE] position at [TYPE OF COMPANY].\n\n"
            "Ask me [N] interview questions one at a time. After each answer I give, "
            "score it 1-10 and tell me one specific way to improve it.\n\n"
            "About me: [BACKGROUND].\n\n"
            "Requirements:\n"
            "- Mix behavioral and technical questions.\n"
            "- Wait for my answer before asking the next one."
        ),
    },
    "feedback": {
        "description": "Get honest feedback on your work",
        "body": (
            "Review the [ESSAY / CODE / DESIGN / PLAN] below as a [ROLE, e.g. strict teacher].\n\n"
            "It is meant for [AUDIENCE] and should [GOAL].\n\n"
            "Requirements:\n"
            "- List the 3 biggest problems first, most important first.\n"
            "- For each, quote the part and suggest a concrete fix.\n"
            "- Then name 2 things that work well.\n\n"
            "Output format: Problems (numbered), Strengths (bullets).\n\n"
            "Work:\n\"\"\"\n[PASTE HERE]\n\"\"\""
        ),
    },
}


def list_templates() -> list:
    """Return (name, description) pairs, sorted by name."""
    return sorted((name, t["description"]) for name, t in TEMPLATES.items())


def get_template(name: str) -> str:
    """Return the template body. Raises KeyError for an unknown name."""
    key = name.strip().lower()
    if key not in TEMPLATES:
        raise KeyError(name)
    return TEMPLATES[key]["body"]

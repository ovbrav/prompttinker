"""What a good prompt needs, by kind of request.

Each recipe says, for one kind of request (a workout plan, an email, some code...):
- how to recognise it (keywords),
- which expert role to give the AI,
- which details the answer depends on (slots), and how to tell whether the
  user's request already mentions them,
- the requirements and output format that make answers to that kind of request good.

The local improver picks the first recipe whose keywords match, so more specific
recipes come first. The last recipe ("general") matches everything.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Slot:
    label: str        # shown in the prompt, e.g. "Goal"
    question: str     # asked interactively
    placeholder: str  # used when the user did not answer
    detect: str = ""  # regex: if it matches the request, the detail is already there


@dataclass(frozen=True)
class Recipe:
    name: str
    noun: str              # plural description used in "What changed", e.g. "workout plans"
    keywords: str          # regex matched against the request
    verb: str              # replaces generic verbs like "make me" / "give me"
    role: str
    slots: tuple = field(default_factory=tuple)
    requirements: tuple = field(default_factory=tuple)
    output_format: str = ""
    details_heading: str = "Details"


RECIPES = (
    Recipe(
        name="workout",
        noun="workout plans",
        keywords=r"\b(workout|work out|exercise|gym|fitness|lift(ing)?|strength training|"
                 r"cardio|marathon|5k|10k|get (fit|in shape)|build muscle|training plan|leg day|arm day|abs|squats?|push-?ups|pull-?ups|stretching|yoga)\b",
        verb="Create",
        role="You are a certified personal trainer who designs safe, realistic programs.",
        details_heading="About me",
        slots=(
            Slot("Goal", "What's your main goal (for example lose fat, build muscle, run a 5k)?",
                 "[your main goal, e.g. lose fat, build muscle, run a 5k]",
                 r"\b(lose|gain|build|bulk|cut|strength|stronger|muscle|fat|weight|tone|endurance|marathon|5k|10k)\b"),
            Slot("Fitness level", "How experienced are you (beginner, intermediate, advanced)?",
                 "[beginner / intermediate / advanced]",
                 r"\b(beginner|intermediate|advanced|never|new to|out of shape|years? of)\b"),
            Slot("Schedule", "How many days a week, and how long per session?",
                 "[days per week and minutes per session]",
                 r"\b\d+\s*(days?|x|times|minutes?|mins?|hours?)\b"),
            Slot("Equipment", "What equipment do you have (full gym, dumbbells at home, none)?",
                 "[full gym / dumbbells at home / no equipment]",
                 r"\b(gym|dumbbells?|barbell|kettlebells?|bands?|bodyweight|no equipment|at home)\b"),
            Slot("Injuries or limits", "Any injuries or limits I should plan around?",
                 "[any injuries or limits, or \"none\"]",
                 r"\b(injur\w*|knee|back pain|shoulder|ankle|hip|asthma)\b"),
        ),
        requirements=(
            "Include a warm-up and cool-down for every session.",
            "Give sets, reps and rest time for every exercise.",
            "Explain how to progress from week to week.",
            "Offer an easier swap for any exercise a beginner might struggle with.",
        ),
        output_format="One table per week with columns Day | Exercise | Sets x Reps | Rest, "
                      "then a short \"How to progress\" section.",
    ),
    Recipe(
        name="meal",
        noun="meal and nutrition plans",
        keywords=r"\b(meal|meals|diet|recipes?|nutrition|calories|protein|eat|eating|grocery|cook|cooking|breakfast|lunch|dinner)\b",
        verb="Create",
        role="You are a registered dietitian who plans practical, affordable meals.",
        details_heading="About me",
        slots=(
            Slot("Goal", "What's the goal (for example lose weight, more protein, save money, eat healthier)?",
                 "[goal, e.g. lose weight, more protein, eat cheaper]",
                 r"\b(lose|gain|protein|healthy|healthier|cheap|budget|bulk|cut|energy)\b"),
            Slot("Diet and allergies", "Any dietary needs or allergies (vegetarian, halal, nut allergy...)?",
                 "[dietary needs or allergies, or \"none\"]",
                 r"\b(vegan|vegetarian|halal|kosher|keto|gluten|dairy|allerg\w*|lactose|pescatarian)\b"),
            Slot("Time and budget", "How much time can you spend cooking, and what's your budget?",
                 "[cooking time per day and weekly budget]",
                 r"(\$\s*\d+|\b\d+\s*(minutes?|mins?|dollars?)\b|\b(quick|budget|cheap|broke|affordable)\b)"),
        ),
        requirements=(
            "Use ingredients that are easy to find in a regular grocery store.",
            "Give approximate calories and protein per meal.",
            "Reuse ingredients across meals to cut waste and cost.",
        ),
        output_format="A table (Day | Breakfast | Lunch | Dinner | Snack), then a grocery list grouped by store section.",
    ),
    Recipe(
        name="travel",
        noun="travel plans",
        keywords=r"\b(trip|travel|itinerary|vacation|holiday|visit(ing)?|things to do in|road trip|weekend in|backpacking|pack for|flights?|hotels?|route through)\b",
        verb="Plan",
        role="You are an experienced travel planner who knows how to fit a lot into a realistic schedule.",
        details_heading="About the trip",
        slots=(
            Slot("Destination and dates", "Where are you going, and for how many days?",
                 "[destination and number of days]",
                 r"\b\d+\s*(days?|nights?|weeks?)\b"),
            Slot("Budget", "What's your budget (total or per day)?",
                 "[budget, total or per day]",
                 r"(\$\s*\d+|\bbudget\b|\bcheap\b|\bluxury\b)"),
            Slot("Who's going and interests", "Who's going, and what do you enjoy (food, museums, outdoors, nightlife)?",
                 "[who's going and what you enjoy]",
                 r"\b(family|kids|friends|solo|couple|partner|food|museums?|hiking|beach|nightlife)\b"),
        ),
        requirements=(
            "Group activities by neighborhood so I'm not crossing the city all day.",
            "Give a rough cost and time for each activity.",
            "Include one backup option for bad weather.",
        ),
        output_format="A day-by-day plan with Morning / Afternoon / Evening for each day, then a short budget summary.",
    ),
    Recipe(
        name="job",
        noun="job applications",
        keywords=r"\b(resume|résumé|cv|cover letter|interview|internship|job|linkedin|hiring|recruiter)\b",
        verb="Write",
        role="You are a career coach who has reviewed thousands of applications for competitive roles.",
        details_heading="About me and the role",
        slots=(
            Slot("Target role", "What role or company is this for?",
                 "[the role and company you're applying to]",
                 r"\b(at|for) [A-Z][\w&]+|\b(engineer|developer|analyst|intern|internship|designer|manager|assistant)\b"),
            Slot("My background", "Briefly, what's your background (school, skills, projects)?",
                 "[your school, skills and 1-2 projects]",
                 r"\b(student|graduate|degree|college|university|years? of experience|i built|i made|my project)\b"),
            Slot("What to emphasise", "What should it emphasise most?",
                 "[the one or two strengths to highlight]",
                 r"\b(emphasi[sz]e|highlight|focus on|show)\b"),
        ),
        requirements=(
            "Tie every claim to something concrete I did; do not invent experience or numbers.",
            "Avoid clichés such as \"passionate\", \"hard-working\" and \"team player\".",
            "Use plain, confident language a busy recruiter can skim in 30 seconds.",
        ),
        output_format="The finished text ready to paste, then 3 bullet points on what to customise for each application.",
    ),
    Recipe(
        name="message",
        noun="emails and messages",
        keywords=r"\b(email|e-mail|message|letter|text to|reply|respond to|dm|note to)\b",
        verb="Write",
        role="You are a clear, tactful communicator.",
        slots=(
            Slot("Recipient", "Who is it to, and what's your relationship (boss, teacher, landlord, friend)?",
                 "[who it's to and your relationship]",
                 r"\b(to my|to the|to a|boss|teacher|professor|landlord|manager|friend|client|customer|coworker|team)\b"),
            Slot("What I want them to do", "What do you want them to do after reading it?",
                 "[the one action you want from them]",
                 r"\b(asking|ask|request|want them|so that|to approve|to give|to let me|extension|refund|meeting)\b"),
            Slot("Background", "What's the situation, or the reason you're writing?",
                 "[the situation or reason, in a sentence or two]",
                 r"\b(because|since|due to|after|reason|sick|missed|late)\b"),
            Slot("Tone", "What tone (friendly, formal, firm, apologetic)?",
                 "[friendly / formal / firm / apologetic]",
                 r"\b(polite|formal|friendly|casual|firm|professional|apologetic|nice)\b"),
        ),
        requirements=(
            "Put the main point or request in the first two sentences.",
            "Keep it under 150 words.",
            "End with one clear next step.",
        ),
        output_format="A subject line, then the message body.",
    ),
    Recipe(
        name="social",
        noun="social and marketing copy",
        keywords=r"\b(post(?! request)|tweet|instagram|tiktok|youtube|caption|ad|advert|marketing|slogan|tagline|"
                 r"product description|newsletter|bio|headline|thread)\b",
        verb="Write",
        role="You are a social media copywriter who writes posts people actually stop to read.",
        slots=(
            Slot("Platform", "Which platform is it for?",
                 "[platform, e.g. Instagram, LinkedIn, TikTok]",
                 r"\b(instagram|tiktok|linkedin|twitter|x|youtube|facebook|reddit|threads|bluesky)\b"),
            Slot("Audience", "Who's the audience?",
                 "[who you want to reach]",
                 r"\b(audience|followers|customers|students|gamers|parents|recruiters)\b"),
            Slot("Goal", "What should people do after seeing it (click, comment, buy, follow)?",
                 "[what you want people to do]",
                 r"\b(click|comment|buy|follow|sign up|share|subscribe|visit)\b"),
        ),
        requirements=(
            "Hook the reader in the first line.",
            "Match the length and style of the platform.",
            "End with one clear call to action.",
        ),
        output_format="Three different versions, each labelled, so I can pick one.",
    ),
    Recipe(
        name="code",
        noun="coding tasks",
        keywords=r"\b(code|(python|bash|shell|js|javascript|apple) script|script (that|to)|function|python|javascript|typescript|java|c\+\+|html|css|sql|regex|api|"
                 r"program|app|website|bug|error|debug|excel formula|spreadsheet formula|lua|luau|index out of range|exception|crash(es|ing)?)\b",
        verb="Write",
        role="You are a senior software developer who writes simple, well-commented code for beginners.",
        slots=(
            Slot("Language and tools", "What language or tool should it use (Python, JavaScript, Excel...)?",
                 "[language or tool, e.g. Python 3]",
                 r"\b(python|javascript|typescript|java|c\+\+|c#|go|rust|html|css|sql|excel|google sheets|bash|swift|kotlin|lua)\b"),
            Slot("Input and expected output", "What goes in, and what should come out? An example helps.",
                 "[an example input and the output you expect]",
                 r"\b(input|output|returns?|takes|given|e\.g\.|for example)\b"),
            Slot("Where it will run", "Where will it run (your laptop, a website, a Roblox game...)?",
                 "[where it runs, e.g. my laptop, a website]",
                 r"\b(laptop|mac|windows|linux|browser|server|roblox|phone|iphone|android|website)\b"),
        ),
        requirements=(
            "Keep it as short and simple as possible; avoid extra libraries unless needed.",
            "Add a comment above any line that isn't obvious.",
            "Handle the most likely bad input instead of crashing.",
        ),
        output_format="One complete code block, then numbered steps to run it, then one example of it working.",
    ),
    Recipe(
        name="creative",
        noun="creative writing",
        keywords=r"\b(story|poem|song|lyrics|rap|joke|fiction|character|novel|script for|screenplay|haiku|fanfic)\b",
        verb="Write",
        role="You are a skilled creative writer.",
        slots=(
            Slot("Audience", "Who is it for (kids, teens, adults, a friend's birthday)?",
                 "[who will read or hear it]",
                 r"\b(for (my|a|kids|children|teens|adults)|kids|children|bedtime|birthday)\b"),
            Slot("Tone and style", "What tone (funny, dark, heartfelt, epic)?",
                 "[tone, e.g. funny, heartfelt, dark]",
                 r"\b(funny|sad|dark|scary|heartfelt|romantic|epic|silly|serious|happy)\b"),
            Slot("Length", "How long should it be?",
                 "[length, e.g. 300 words or 4 verses]",
                 r"\b\d+\s*(words?|lines?|verses?|stanzas?|pages?)\b|\b(short|long)\b"),
        ),
        requirements=(
            "Use concrete, specific images instead of general statements.",
            "Avoid clichés and predictable endings.",
            "Give it a clear beginning, turn and ending.",
        ),
        output_format="A title, then the piece.",
    ),
    Recipe(
        name="summarize",
        noun="summaries",
        keywords=r"\b(summari[sz]e|summary|tl;?dr|recap|key points|main points|notes on)\b",
        verb="Summarize",
        role="You are an expert at turning long material into short, accurate summaries.",
        slots=(
            Slot("Reader", "Who will read the summary, and what do they need it for?",
                 "[who reads it and why]",
                 r"\b(for (my|a|the)|so (i|that)|study|exam|meeting|boss|class)\b"),
            Slot("Length", "How long should the summary be?",
                 "[length, e.g. 5 bullet points]",
                 r"\b\d+\s*(words?|bullets?|points?|sentences?|paragraphs?)\b"),
            Slot("Material", "Paste the text to summarize (or press Enter to add it later)",
                 "[paste the text, notes or transcript here]",
                 r"(\"\"\"|```|https?://|.{300,})"),
        ),
        requirements=(
            "Only use information from the material I give you; do not add outside facts.",
            "Keep numbers, names and dates exact.",
            "Flag anything that is unclear or contradictory.",
        ),
        output_format="A one-line headline, then bullet points, then \"Open questions\" if there are any.",
        details_heading="Details",
    ),
    Recipe(
        name="compare",
        noun="comparisons and decisions",
        keywords=r"\b(compare|comparison|vs\.?|versus|difference between|which is better|which one|choose between|pros and cons|or)\b",
        verb="Compare",
        role="You are a practical, unbiased advisor who gives a clear recommendation.",
        details_heading="My situation",
        slots=(
            Slot("What matters most", "What matters most to you (price, quality, ease, speed...)?",
                 "[the 2-3 things that matter most, e.g. price, ease of use]",
                 r"\b(price|cost|cheap|budget|quality|easy|ease|speed|fast|battery|performance)\b"),
            Slot("My situation", "What's your situation (what you'll use it for, budget, experience)?",
                 "[what you'll use it for, budget, experience]",
                 r"\b(i am|i'm|i use|i need|for (school|work|gaming|college)|my budget)\b"),
        ),
        requirements=(
            "Compare on the criteria that matter to me, not generic ones.",
            "Be specific; if something depends on a factor, name the factor.",
            "Finish with one clear recommendation for my situation.",
        ),
        output_format="A comparison table (Criterion | each option), then a 2-sentence recommendation.",
    ),
    Recipe(
        name="learn",
        noun="explanations and study help",
        keywords=r"\b(explain|teach|learn|understand|study|exam|test|quiz|homework|course|what is|what are|"
                 r"how does|how do|why does|why do|why is|eli5)\b",
        verb="Explain",
        role="You are a patient teacher who explains things simply without talking down.",
        details_heading="About me",
        slots=(
            Slot("My level", "What do you already know about it (nothing, a little, some basics)?",
                 "[what you already know, e.g. complete beginner]",
                 r"\b(beginner|new to|no background|basic|basics|intermediate|advanced|eli5|like i'?m \d+|for a \w+ student)\b"),
            Slot("Why I'm learning it", "Why do you need it (a class, an exam, a project, curiosity)?",
                 "[why you need it, e.g. an exam next week]",
                 r"\b(exam|test|class|course|homework|project|job|interview|because)\b"),
        ),
        requirements=(
            "Start with a one-sentence plain-English answer.",
            "Use one everyday analogy.",
            "Define any technical term the first time you use it.",
            "End with 3 quick questions I can use to check I understood.",
        ),
        output_format="A short summary, then 3-6 bullet points, then a worked example, then the 3 check questions.",
    ),
    Recipe(
        name="ideas",
        noun="brainstorms",
        keywords=r"\b(ideas?|brainstorm|names? for|suggestions?|suggest|options for|ways to|tips|things to do)\b",
        verb="Brainstorm",
        role="You are a creative strategist who generates varied, practical ideas.",
        slots=(
            Slot("Who it's for", "Who are the ideas for, and what's the goal?",
                 "[who it's for and the goal]",
                 r"\b(for (my|a|the)|so (i|that)|goal|because)\b"),
            Slot("Limits", "Any limits (budget, time, things to avoid)?",
                 "[budget, time or things to avoid]",
                 r"(\$\s*\d+|\b(budget|cheap|free|no |without|avoid|under)\b)"),
        ),
        requirements=(
            "Give 10 ideas that are genuinely different from each other.",
            "Keep each idea to one or two lines.",
            "Mark the 3 strongest ideas and say why in one sentence each.",
        ),
        output_format="A numbered list, then a \"Top 3\" section.",
    ),
    Recipe(
        name="plan",
        noun="plans",
        keywords=r"\b(plan|schedule|routine|roadmap|timeline|budget|steps to|how to start|checklist|strategy)\b",
        verb="Create",
        role="You are an experienced planner who turns goals into realistic, step-by-step plans.",
        details_heading="About me",
        slots=(
            Slot("Goal", "What's the end goal, and by when?",
                 "[the end goal and the deadline]",
                 r"\b(by|before|within|goal|deadline|in \d+)\b"),
            Slot("Starting point", "Where are you starting from?",
                 "[where you're starting from]",
                 r"\b(beginner|already|currently|right now|i have|i am|i'm)\b"),
            Slot("Time and resources", "How much time and money can you put in?",
                 "[time per week and budget]",
                 r"(\$\s*\d+|\b\d+\s*(hours?|days?|minutes?)\b)"),
        ),
        requirements=(
            "Break the plan into phases with concrete actions in each.",
            "Make every step something I can actually do this week, not a vague goal.",
            "Point out the most likely obstacle and how to handle it.",
        ),
        output_format="Numbered phases with bullet-point actions, then a short weekly checklist.",
    ),
    Recipe(
        name="general",
        noun="requests like this",
        keywords=r".",
        verb="Write",
        role="You are an expert assistant who gives specific, practical answers.",
        slots=(
            Slot("Purpose", "What will you use the answer for?",
                 "[what you'll use the answer for]",
                 r"\b(for (my|a|the)|so (i|that)|because|goal|need it)\b"),
            Slot("Audience", "Who is it for (just you, a class, your boss, customers)?",
                 "[who the answer is for]",
                 r"\b(for (my|a|the) \w+|audience|readers?|boss|teacher|class|customers?)\b"),
            Slot("Length", "How long should the answer be?",
                 "[length, e.g. one page or 5 bullet points]",
                 r"\b\d+\s*(words?|bullets?|points?|sentences?|paragraphs?|pages?|items?)\b|\b(short|brief|detailed)\b"),
        ),
        requirements=(
            "Be specific and concrete; avoid filler and generic advice.",
            "Say so if something depends on information I haven't given.",
        ),
        output_format="Clear headings with short bullet points under each.",
    ),
)


BROAD = {"plan", "ideas"}


def _matches(recipe: Recipe, text: str) -> list:
    return [m for m in re.finditer(recipe.keywords, text, flags=re.IGNORECASE)]


def find_recipe(text: str) -> Recipe:
    """Pick the recipe that best fits the request.

    The recipe with the most distinct keyword matches wins. Ties go to the recipe
    whose first match comes earliest in the request (people usually name the thing
    they want first: "plan to learn guitar" is a plan, "lua script for a game" is code),
    then to the order of RECIPES. The broad recipes ("plan", "ideas") lose ties to a
    specific one, so "plan a trip" is travel. "general" is the fallback when nothing matches.
    """
    best, best_key = RECIPES[-1], None
    for order, recipe in enumerate(RECIPES[:-1]):
        found = _matches(recipe, text)
        if not found:
            continue
        distinct = len({m.group(0).lower() for m in found})
        broad = recipe.name in BROAD
        key = (-distinct, broad, found[0].start(), order)
        if best_key is None or key < best_key:
            best, best_key = recipe, key
    return best

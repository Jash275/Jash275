"""Build the games in play/. Run: python scripts/build_play.py

GitHub allows no scripts in Markdown, so every step is its own page and the page
itself remembers the score: there is one page for each score a visitor can arrive with.
"""
import re
from hashlib import sha1
from itertools import product

from art import ROOT, THEMES
from build_assets import STRIPS, button, strip, strip_label
from cards import CARDS, answer_line, meals, menu_card, progress, speaker
from scenes import SCENES

# Change the games here. "right" is the right answer, "mark" what decides it, and "why" must make
# sense to someone who guessed. All cards are made up; the rules are real.
GAMES = [
    {
        "key": "audit", "name": "Eat or leave?", "noun": "badge",
        "story": "The snake eats accounts that should no longer be open.",
        "rule": "Eat the badge if the person:",
        "points": ["has left the company", "has never logged in", "has not logged in for more than 90 days"],
        "answers": ["Leave it", "Eat it"],
        "example": {
            "title": "Sales associate", "rows": [("Left the company", "3 March"), ("Last login", "20 March")],
            "right": "Eat it", "mark": "Left the company",
            "why": "They left on 3 March, and someone still used the account 17 days later.",
        },
        "hint": "Look at the first line of the badge. Has this person left?",
        "questions": [
            {
                "title": "Finance analyst", "rows": [("Left the company", "no"), ("Last login", "yesterday")],
                "right": "Leave it", "mark": "Last login",
                "why": "Still works here and uses the account. Nothing to fix.",
            },
            {
                "title": "Warehouse lead", "rows": [("Left the company", "no"), ("Last login", "never")],
                "right": "Eat it", "mark": "Last login",
                "why": "Nobody has ever used this account, so it should not stay open.",
            },
            {
                "title": "Payroll manager", "rows": [("Rights", "admin"), ("Left the company", "no"), ("Last login", "today")],
                "right": "Leave it", "mark": "Last login",
                "why": "Admin rights look scary, but they are not on the list. This account is in use.",
            },
            {
                "title": "IT administrator", "rows": [("Rights", "admin"), ("Left the company", "no"), ("Last login", "7 months ago")],
                "right": "Eat it", "mark": "Last login",
                "why": "Seven months is far more than 90 days. Admin rights make it more urgent.",
            },
        ],
        "act": {"Leave it": "The snake turns away.", "Eat it": "The snake takes a bite."},
        "real": "My audit tested all 2,398 accounts and found 1,065 exceptions. The data is synthetic.",
        "study": "https://jashjivani.dev/projects/it-audit-user-access-control-analysis",
        "code": "https://github.com/Jash275/IT-Audit-User-Access-Control-Analysis",
        "note": "Made-up examples. The rules come from my real project.",
    },
    {
        "key": "anomaly", "name": "Bite the odd one", "noun": "round",
        "story": "Five payments in a row. Four look alike.",
        "rule": "Bite the payment that:",
        "points": ["is far away from the other four", "It can be far bigger **or** far smaller"],
        "example": {
            "amounts": ["4,200", "3,900", "96,000", "4,600", "4,100"], "right": "96,000",
            "why": "The others are all close to 4,000.",
        },
        "hint": "Four of these are close together, and one is not.",
        "questions": [
            {
                "amounts": ["52,000", "49,500", "51,200", "3,100", "50,800"], "right": "3,100",
                "why": "Small can be odd too. The others are all close to 50,000.",
            },
            {
                "amounts": ["6,300", "5,900", "6,800", "6,100", "61,000"], "right": "61,000",
                "why": "It looks like 6,100 with one zero too many.",
            },
            {
                "amounts": ["1,200", "9,400", "1,500", "1,100", "1,300"], "right": "9,400",
                "why": "9,400 is not a huge amount, but here it is about seven times the others.",
            },
        ],
        "real": "An Isolation Forest flagged 4,345 of 217,441 transactions for review, alongside separate SQL checks.",
        "study": "https://jashjivani.dev/projects/financial-anomaly-detection-audit-dashboard",
        "code": "https://github.com/Jash275/Financial-Anomaly-Detection",
        "note": "Made-up examples. The rules come from my real project.",
    },
    {
        "key": "quality", "name": "Swallow or spit?", "noun": "row",
        "story": "The snake eats a shop's sales rows. Bad ones upset its stomach.",
        "rule": "Spit the row out if:",
        "points": ["the invoice starts with C, which means cancelled", "the customer number is missing",
                   "the quantity or the price is zero or less"],
        "answers": ["Swallow", "Spit it out"],
        "example": {
            "title": "Tea towel set", "rows": [("Invoice", "536401"), ("Quantity", "4"), ("Price", "3.25"), ("Customer", "missing")],
            "right": "Spit it out", "mark": "Customer",
            "why": "Without a customer number, nobody knows who bought it.",
        },
        "hint": "Look at the last box. Is there a customer number?",
        "questions": [
            {
                "title": "Paper lantern", "rows": [("Invoice", "536512"), ("Quantity", "12"), ("Price", "1.65"), ("Customer", "17841")],
                "right": "Swallow", "mark": "Invoice",
                "why": "A normal invoice, and nothing is missing or zero.",
            },
            {
                "title": "Cake stand", "rows": [("Invoice", "C536548"), ("Quantity", "1"), ("Price", "9.95"), ("Customer", "14527")],
                "right": "Spit it out", "mark": "Invoice",
                "why": "The C means this order was cancelled.",
            },
            {
                "title": "Garden candle", "rows": [("Invoice", "536590"), ("Quantity", "1"), ("Price", "0.85"), ("Customer", "15100")],
                "right": "Swallow", "mark": "Price",
                "why": "Cheap is fine. Only zero or less is a problem.",
            },
            {
                "title": "Storage jar", "rows": [("Invoice", "536614"), ("Quantity", "3"), ("Price", "0.00"), ("Customer", "13047")],
                "right": "Spit it out", "mark": "Price",
                "why": "A price of zero is not a real sale.",
            },
        ],
        "act": {"Swallow": "The snake swallows it.", "Spit it out": "The snake spits it out."},
        "real": "My pipeline read 541,909 rows and kept 397,884.",
        "study": "https://jashjivani.dev/projects/data-quality-kpi-automation-pipeline",
        "code": "https://github.com/Jash275/Excel-Automation-Data-Cleaning-Pipeline",
        "note": "Made-up examples. The rules come from my real project.",
    },
    {
        "key": "traceability", "name": "Go or hold?", "noun": "part",
        "story": "The snake carries a wheel hub to the press. Read both gauges before it moves on.",
        "rule": "Hold the part if:",
        "points": ["the force is outside 28.0 to 36.0 kN", "the depth is outside 41.8 to 42.2 mm", "A reading exactly on a limit is fine"],
        "answers": ["Let it go", "Hold: force", "Hold: depth"],
        "example": {
            "title": "Wheel hub", "rows": [("Force", "37.2 kN"), ("Depth", "42.0 mm")],
            "right": "Hold: force", "mark": "Force",
            "why": "37.2 is above the limit of 36.0.",
        },
        "hint": "Compare the force with its limits, 28.0 to 36.0.",
        "questions": [
            {
                "title": "Wheel hub", "rows": [("Force", "33.0 kN"), ("Depth", "41.6 mm")],
                "right": "Hold: depth", "mark": "Depth",
                "why": "The force is fine, but 41.6 is below 41.8.",
            },
            {
                "title": "Wheel hub", "rows": [("Force", "36.0 kN"), ("Depth", "42.2 mm")],
                "right": "Let it go", "mark": "Force and Depth",
                "why": "Both readings are exactly on the limit, and that still counts as good.",
            },
            {
                "title": "Wheel hub", "rows": [("Force", "27.4 kN"), ("Depth", "41.9 mm")],
                "right": "Hold: force", "mark": "Force",
                "why": "27.4 is just below 28.0.",
            },
        ],
        "act": {"Let it go": "The snake carries the hub on.", "Hold: force": "The snake waits.", "Hold: depth": "The snake waits."},
        "real": "My simulated line built 600 units: 592 were packed and 8 were scrapped by quality checks.",
        "study": "https://jashjivani.dev/projects/automotive-mes-traceability-analytics",
        "code": "https://github.com/Jash275/Automotive-MES-Traceability-Analytics",
        "note": "Made-up examples. The rules come from my real project.",
    },
    {
        "key": "research", "name": "Fetch the right line", "noun": "question",
        "story": "Someone asks a question about a contract. The snake may bring back one line.",
        "rule": "Bring the line that:",
        "points": ["answers the question", "A line that only uses the same words is not enough"],
        "example": {
            "title": "How many days' notice ends the lease?",
            "lines": {"A": "The tenant may end this lease with 60 days' written notice.",
                      "B": "The lease begins on the first day of the month.",
                      "C": "Notices must be sent by post."},
            "right": "A", "why": "It gives the number of days. B and C only share a word with the question.",
        },
        "hint": "Which line tells you a number of days?",
        "questions": [
            {
                "title": "Who pays for repairs to the roof?",
                "lines": {"A": "The tenant must report roof damage within a week.",
                          "B": "The landlord pays for repairs to the roof and walls.",
                          "C": "The roof was replaced before the lease began."},
                "right": "B", "why": "All three mention the roof, but only B says who pays.",
            },
            {
                "title": "Can the tenant keep a dog?",
                "lines": {"A": "The building next door allows dogs.",
                          "B": "The tenant keeps the garden tidy.",
                          "C": "No animals may be kept without the landlord's written consent."},
                "right": "C", "why": "It never says \"dog\", but it is the line that answers the question.",
            },
            {
                "title": "What happens if the rent is late?",
                "lines": {"A": "A fee of 500 is added when rent arrives after the 5th.",
                          "B": "Rent is paid by bank transfer.",
                          "C": "The lease runs for 11 months."},
                "right": "A", "why": "It is the only line about paying late.",
            },
        ],
        "real": "My co-authored paper on hybrid legal summarization and RAG-based Q&A was accepted at ISICVA 2026.",
        "code": "https://github.com/Jash275/legal-AI-summariser-and-citation",
        "note": "Made-up examples. They show the idea behind my paper.",
    },
]
CONTACT = {"Email": "mailto:jashjivani999@gmail.com", "Resume": "https://jashjivani.dev/resume", "Portfolio": "https://jashjivani.dev"}
FULL = {**STRIPS["asleep"], "side": "left", "title": "Full and asleep.", "lines": ["Thank you for playing."]}
PROFILE = "https://github.com/Jash275"
PHONE = ("(max-width: 600px) and ", "(min-width: 768px) and (max-width: 950px) and ")
OUT = ROOT / "play"
# GitHub scrolls to the heading before the pictures load. Without this space the page is still too short to get there.
ROOM = "\n\n" + "<br>" * 8 + "\n"


# ---------------------------------------------------------- page building ---
def picture(path, alt, size, phone=False):
    """A dark and light image pair, with phone versions where the page is narrow."""
    sources = [(when, f"{path}-mobile") for when in PHONE] if phone else []
    lines = [f'  <source media="{when}(prefers-color-scheme: {mode})" srcset="{name}-{mode}.svg">'
             for when, name in [*sources, ("", path)] for mode in THEMES]
    return "\n".join(["<picture>", *lines, f'  <img src="{path}-dark.svg" {size} alt="{alt}"></picture>'])


def slug(words):
    """The way GitHub turns a heading into a link target, and how buttons are named on disk."""
    return re.sub(r"[^\w\- ]", "", words.lower()).replace(" ", "-")


def says(words, mark=None):
    """The snake's head beside real text."""
    name = f"say-{mark}" if mark else "say"
    return picture(f"../shared/{name}", "", 'align="left"', phone=True) + f"\n\n{words}<br clear=\"left\">"


def buttons(links, filled=None, shared="../shared"):
    """links: {label: target}. Only the label in filled stands out."""
    return "<p>\n" + "\n".join(
        f'<a href="{target}">\n' + picture(f"{shared}/{slug(label)}{'-filled' * (label == filled)}", label, 'height="58"') + "</a>"
        for label, target in links.items()) + "\n</p>"


def tiles(name, links):
    """The payments of the anomaly game: five links that touch, so there must be no space between them."""
    html = "".join(f'<a href="{target}">' + picture(f"./{name}-{i + 1}", label, 'width="20%"', phone=True) + "</a>"
                   for i, (label, target) in enumerate(links.items()))
    return "<p>" + re.sub(r"\n\s*", "", html) + "</p>"


def lines(name, links):
    """The lines of the research game: wide links below each other."""
    return "<p>\n" + "\n".join(f'<a href="{target}">\n' + picture(f"./{name}-{label[0].lower()}", label, 'width="100%"', phone=True) + "</a>"
                                for label, target in links.items()) + "\n</p>"


def card(name, label):
    return "<p>\n" + picture(f"./{name}", label, 'width="100%"', phone=True) + "\n</p>"


def snake_so_far(total, right, wrong):
    return "<p>\n" + picture(f"../shared/progress-{total}-{right}-{wrong}", progress_label(total, right, wrong), 'height="56"') + "\n</p>"


def progress_label(total, right, wrong):
    return f"{right} right, {wrong} wrong, {total - right - wrong} left."


def answers(g, q):
    """Every possible answer: {short name: label}. The label is also the alt text of its button."""
    if "amounts" in q:
        return {a: a for a in q["amounts"]}
    if "lines" in q:
        return {letter: f"{letter}: {words}" for letter, words in q["lines"].items()}
    return {a: a for a in g["answers"]}


def card_label(g, q, marked=False, done=False):
    """What a card shows, in words. Unless it is marked it gives nothing away."""
    if "amounts" in q:
        return f'Five payments: {", ".join(q["amounts"])}.' + f' Marked: {q["right"]}.' * marked + " The snake bites it." * done
    if "lines" in q:
        return q["title"] + (f' The snake brings line {answers(g, q)[q["right"]]}' if done else " The snake waits for a line.")
    facts = f'{q["title"]}. ' + ". ".join(f"{name}: {value}" for name, value in q["rows"]) + "."
    return facts + f' Marked: {q["mark"]}.' * marked + (f' {g["act"][q["right"]]}' if done else "")


def choices(g, n, q, links, filled=None):
    """The card with its answers. links: {short name: target}. n is 0 for the example, which is marked."""
    links = {answers(g, q)[a]: target for a, target in links.items()}
    if "amounts" in q:
        return [tiles(f"card-{n}", links)]
    picture_of = card(f"card-{n}", card_label(g, q, marked=n == 0))
    return [picture_of, lines(f"card-{n}", links) if "lines" in q else buttons(links, filled)]


# ------------------------------------------------------------------ pages ---
def question_page(n, score):
    return f"question-{n + 1}-{score}.md"


def answer_page(g, n, score, pick):
    """A name without meaning and one page per answer, so the links on a question page give nothing away."""
    return sha1(f'{g["key"]} {n} {score} {pick}'.encode()).hexdigest()[:8] + ".md"


def question_title(g, n):
    return f'{g["noun"].capitalize()} {n + 1} of {len(g["questions"])}'


def to_question(g, n, score):
    if n == len(g["questions"]):
        return f'./result-{score}.md#{slug(f"{score} of {n} right")}'
    return f"./{question_page(n, score)}#{slug(question_title(g, n))}"


def next_game(g):
    after = GAMES[GAMES.index(g) + 1:]
    return f'../{after[0]["key"]}/start.md#{slug(after[0]["name"])}' if after else "../full.md#that-was-the-last-game"


def rule(g):
    return "\n".join([f'**{g["rule"]}**', *(f"- {point}" for point in g["points"])])


def page(g, *parts):
    return "\n\n".join([*parts, f'{g["note"]} [Back to profile]({PROFILE})']) + ROOM


def example_page(g, title, opening, hint):
    q = g["example"]
    # Two targets, not one: GitHub does not scroll when only the file changes and the target stays the same.
    links = {a: "./example-right.md#right" if a == q["right"] else "./example-wrong.md#not-this-one" for a in answers(g, q)}
    shown = choices(g, 0, q, links, filled=q["right"])
    return page(g, title, opening, rule(g), *shown[:-1], says(f"{hint} Press **{q['right']}**."), shown[-1],
                "<sub>The example does not count.</sub>")


def game_pages(g):
    """Every page of one game: {file name: Markdown}."""
    example, total = g["example"], len(g["questions"])
    answer_title = '# <a name="answer"></a>'  # the same link target whether the answer is right or wrong
    pages = {
        "start.md": example_page(g, f'# {g["name"]}', g["story"], f'First, an example. {example["why"]}'),
        "example-wrong.md": example_page(g, "# Not this one.", "Have another look. Nothing is lost.", g["hint"]),
        "example-right.md": page(g, "# Right.", says(example["why"], "right"),
                                 card("card-0-answer", card_label(g, example, marked=True, done=True)),
                                 buttons({"Start, these count": to_question(g, 0, 0)}, filled="Start, these count")),
    }
    for name in ("example-wrong.md", "example-right.md"):  # short pages, so they need more room to scroll
        pages[name] += "<br>" * 10 + "\n"
    for n, q in enumerate(g["questions"]):
        reason = q["why"] if q["why"].startswith(q["right"]) else f'**{q["right"]}.** {q["why"]}'
        go = "See the result" if n + 1 == total else f'Next {g["noun"]}'
        for score in range(n + 1):
            links = {a: f"./{answer_page(g, n, score, a)}#answer" for a in answers(g, q)}
            pages[question_page(n, score)] = page(
                g, f"# {question_title(g, n)}", rule(g), *choices(g, n + 1, q, links), snake_so_far(total, score, n - score))
            for a in links:
                right = a == q["right"]
                pages[answer_page(g, n, score, a)] = page(
                    g, answer_title + ("Right." if right else "Not quite."),
                    says(reason, "right" if right else "wrong"),
                    card(f"card-{n + 1}-answer", card_label(g, q, marked=True, done=True)),
                    snake_so_far(total, score + right, n + 1 - score - right), buttons({go: to_question(g, n + 1, score + right)}, filled=go))
    onward = "Next game" if g is not GAMES[-1] else "Finish"
    for score in range(total + 1):
        links = {onward: next_game(g)} | ({"Read the case study": g["study"]} if "study" in g else {})
        pages[f"result-{score}.md"] = page(
            g, f"# {score} of {total} right", result_line(score, total),
            "<p>\n" + picture(f"../shared/meals-{score}", meals_label(score), 'width="100%"', phone=True) + "\n</p>",
            f'**In the real project:** {g["real"]}',
            buttons(links | {"See the code": g["code"], "Play again": f'./start.md#{slug(g["name"])}'}, filled=onward))
    return pages


def menu_label(g):
    return f'{g["name"]} {g["story"]} {len(g["questions"])} questions.'


def menu_page():
    first = GAMES[0]
    games = "\n".join(f'<a href="./{g["key"]}/start.md#{slug(g["name"])}">\n'
                      + picture(f'./shared/menu-{g["key"]}', menu_label(g), 'width="100%"', phone=True) + "</a>" for g in GAMES)
    return (f"# Choose a game\n\n**How to play**\n\n1. Read the rule.\n2. Try the example.\n3. Then your answers count.\n\n"
            f'New here? Start with [{first["name"]}](./{first["key"]}/start.md#{slug(first["name"])})\n\n'
            f"<p>\n{games}\n</p>\n\n[Back to profile]({PROFILE}){ROOM}")


def full_page():
    rows = "\n".join(f'| {g["name"]} | {g["real"]} |' for g in GAMES)
    return ("# That was the last game.\n\n<p>\n" + picture("./shared/full", strip_label(FULL), 'width="100%"', phone=True)
            + f"\n</p>\n\n| Game | The real result behind it |\n| --- | --- |\n{rows}\n\n"
            "**Looking for someone who checks things like this?** I'm open to internships and entry-level roles.\n\n"
            + buttons(CONTACT, filled="Email", shared="./shared")
            + f"\n\n[Choose another game](./start.md#choose-a-game) · [Back to profile]({PROFILE}){ROOM}")


def result_line(score, total):
    if score == total:
        return "Nothing slipped past you. The snake is well fed."
    if score == total - 1:
        return "Only one slipped past you. That was a good meal."
    return "Some of these are tricky on purpose. You know the rule now, so a second try goes better."


def meals_label(score):
    return f"The snake has {score or 'no'} meal{'s' * (score != 1)} in its belly."


# --------------------------------------------------------------- pictures ---
def game_pictures(g, theme, mode):
    draw = CARDS[g["key"]]
    for n, q in enumerate([g["example"], *g["questions"]]):
        marked = n == 0
        for mobile in (False, True):
            end = f"{'-mobile' * mobile}-{mode}.svg"
            yield f"card-{n}-answer{end}", draw(q, theme, mobile, card_label(g, q, True, True), marked=True, done=True)
            if "amounts" in q:
                for i, amount in enumerate(q["amounts"]):
                    yield f"card-{n}-{i + 1}{end}", draw(q, theme, mobile, amount, marked=marked, part=i)
                continue
            yield f"card-{n}{end}", draw(q, theme, mobile, card_label(g, q, marked), marked=marked)
            for letter, words in q.get("lines", {}).items():
                yield f"card-{n}-{letter.lower()}{end}", answer_line(letter, words, theme, mobile, f"{letter}: {words}", marked and letter == q["right"])


def shared_pictures(theme, mode):
    named = [g for g in GAMES if "answers" in g]
    outlined = {a for g in named for a in g["answers"]} | {"Read the case study", "See the code", "Play again", "Resume", "Portfolio"}
    filled = {g["example"]["right"] for g in named} | {f'Next {g["noun"]}' for g in GAMES}
    for label in outlined:
        yield f"{slug(label)}-{mode}.svg", button(label, theme)
    for label in filled | {"Start, these count", "See the result", "Next game", "Finish", "Email"}:
        yield f"{slug(label)}-filled-{mode}.svg", button(label, theme, filled=True)
    for mobile in (False, True):
        end = f"{'-mobile' * mobile}-{mode}.svg"
        yield f"full{end}", strip(FULL, SCENES["asleep"](theme), theme, mobile)
        for g in GAMES:
            yield f'play-{g["key"]}-{mode}.svg', button(f'Play: {g["name"]}', theme)  # used in the README
            yield f'menu-{g["key"]}{end}', menu_card(g, theme, mobile, menu_label(g))
    for mobile in (False, True):
        end = f"{'-mobile' * mobile}-{mode}.svg"
        yield f"say{end}", speaker(theme, mobile, "The snake")
        for mark in ("right", "wrong"):
            yield f"say-{mark}{end}", speaker(theme, mobile, f"The snake, {mark}", mark)
    for total in {len(g["questions"]) for g in GAMES}:
        for right, wrong in product(range(total + 1), repeat=2):
            if right + wrong <= total:
                yield f"progress-{total}-{right}-{wrong}-{mode}.svg", progress(theme, total, right, wrong, progress_label(total, right, wrong))
    for score in range(max(len(g["questions"]) for g in GAMES) + 1):
        for mobile in (False, True):
            yield f"meals-{score}{'-mobile' * mobile}-{mode}.svg", meals(theme, mobile, score, meals_label(score))


# ------------------------------------------------------------------ check ---
def follow(path, label):
    """Press the button called label on a written page and return the page it opens."""
    links = dict((alt, target) for target, alt in re.findall(r'<a href="(.+?)">.*?alt="(.+?)"', path.read_text(encoding="utf-8"), re.S))
    return (path.parent / links[label].split("#")[0]).resolve()


def check():
    """Play every possible game through the written files, then look for dead links and hints."""
    routes, reached = 0, {(OUT / "start.md").resolve(), (OUT / "full.md").resolve()}
    for g in GAMES:
        start, example, questions = follow(OUT / "start.md", menu_label(g)), g["example"], g["questions"]
        assert start == (OUT / g["key"] / "start.md").resolve()
        for a, label in answers(g, example).items():  # the example lets everybody through and never counts
            tried = follow(start, label)
            reached |= {start, tried}
            assert tried.name == f"example-{'right' if a == example['right'] else 'wrong'}.md"
            again = follow(tried, answers(g, example)[example["right"]]) if tried.name == "example-wrong.md" else tried
            assert follow(again, "Start, these count").name == question_page(0, 0)
        for route in product(*(answers(g, q) for q in questions)):
            here, score = follow(again, "Start, these count"), 0
            for n, (q, pick) in enumerate(zip(questions, route)):
                words, options = here.read_text(encoding="utf-8"), answers(g, q)
                assert rule(g) in words and rule(g) in start.read_text(encoding="utf-8")
                assert "Marked" not in words and "-filled" not in words and q["why"] not in words
                assert len({follow(here, label) for label in options.values()}) == len(options)
                reached.add(here)
                here, score = follow(here, options[pick]), score + (pick == q["right"])
                words = here.read_text(encoding="utf-8")
                assert q["why"] in words and words.split("\n")[0].endswith("Right." if pick == q["right"] else "Not quite.")
                reached.add(here)
                here = follow(here, "See the result" if n + 1 == len(questions) else f'Next {g["noun"]}')
            assert here.name == f"result-{score}.md" and here.read_text(encoding="utf-8").startswith(f"# {score} of {len(questions)} right")
            reached.add(here)
            routes += 1
    for path in reached | {ROOT / "README.md"}:
        for link in re.findall(r'(?:src|srcset|href)="(\.[^"]+)|\]\((\.[^)]+)', path.read_text(encoding="utf-8")):
            file, _, heading = "".join(link).partition("#")
            assert (path.parent / file).is_file(), f"{path.name} links to {file}"
            if heading:
                title = (path.parent / file).read_text(encoding="utf-8").split("\n")[0]
                assert f'name="{heading}"' in title or slug(title[2:]) == heading, f"{path.name} links to {heading} in {file}"
    pages = {p.resolve() for g in GAMES for p in (OUT / g["key"]).glob("*.md")} | {(OUT / name).resolve() for name in ("start.md", "full.md")}
    assert pages == reached, pages ^ reached
    # Change these two when a question is added.
    assert (routes, len(pages)) == (211, 183), (routes, len(pages))
    return routes, len(pages)


def main():
    files = {"start.md": menu_page(), "full.md": full_page()}
    files |= {f'{g["key"]}/{name}': words for g in GAMES for name, words in game_pages(g).items()}
    for mode, theme in THEMES.items():
        files |= {f"shared/{name}": svg for name, svg in shared_pictures(theme, mode)}
        files |= {f'{g["key"]}/{name}': svg for g in GAMES for name, svg in game_pictures(g, theme, mode)}
    for name, content in files.items():
        assert len(content) < 200_000, f"{name} is over 200 KB"
        (OUT / name).parent.mkdir(parents=True, exist_ok=True)
        (OUT / name).write_text(content, encoding="utf-8", newline="\n")
    routes, pages = check()
    print(f"Wrote {len(files)} files to {OUT}. All {routes} games on {pages} pages end on the right score.")


if __name__ == "__main__":
    main()

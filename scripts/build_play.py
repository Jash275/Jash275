"""Build the game in play/. Run: python scripts/build_play.py

GitHub allows no scripts in Markdown, so the page itself remembers the score:
every case has one page for each score a visitor can arrive with.
"""
import re
from itertools import product

from art import ROOT, THEMES
from build_assets import STRIPS, button, strip, strip_label
from scenes import SCENES, lineup

# Change the game here. The right answer is the one named in "right"; "why" must read well
# whether the visitor got it right or wrong. The account facts are made up.
CASES = [
    {
        "who": "Sales associate", "facts": ["Left the company on 3 March", "CRM account: enabled", "Last login: 20 March"],
        "answers": ["Disable it, nothing else to check", "Revoke now and review the logins", "No action, HR will handle it"],
        "right": "Revoke now and review the logins",
        "why": "The sales associate needed a revoke and a login review: someone used the account 17 days after the person left.",
    },
    {
        "who": "Finance analyst", "facts": ["Active employee", "ERP rights: standard", "Last login: yesterday"],
        "answers": ["Flag it, finance is high risk", "Revoke the ERP rights", "Clean, no action"],
        "right": "Clean, no action",
        "why": "The finance analyst was clean: good auditors do not flag everything.",
    },
    {
        "who": "Warehouse lead", "facts": ["Joined 5 months ago", "SAP account: never used"],
        "answers": ["Flag as never logged in", "Clean, nobody has misused it", "Wait for the first login"],
        "right": "Flag as never logged in",
        "why": "The warehouse lead's account needed a never-logged-in flag: unused access is still a way in.",
    },
    {
        "who": "IT administrator", "facts": ["Active employee", "ERP rights: admin", "Last login: 7 months ago"],
        "answers": ["Clean, admins need access", "Flag as top priority", "Flag as low priority"],
        "right": "Flag as top priority",
        "why": "The IT administrator was the top priority: a dormant account is worse when it has admin rights.",
    },
]
RESULTS = [  # one per score, starting at 0
    ["All four slipped past. That is", "why every account gets tested."],
    ["One right call. Access reviews are", "harder than they look."],
    ["Half right. The other two", "needed a second look."],
    ["Only one slipped past you."],
    ["Nothing slipped past you."],
]
NOTE = "These four accounts are made up. The exception types come from my real project."
REAL = "In the real project, 1,065 of 2,398 accounts failed."
PROFILE = "https://github.com/Jash275"
CASE_STUDY = "https://jashjivani.dev/projects/it-audit-user-access-control-analysis"
CODE = "https://github.com/Jash275/IT-Audit-User-Access-Control-Analysis"
CONTACT = "mailto:jashjivani999@gmail.com"

PHONE = ("(max-width: 600px) and ", "(min-width: 768px) and (max-width: 950px) and ")
OUT = ROOT / "play"


def picture(path, alt, size, phone=False):
    """A dark and light image pair, with phone versions where the page is narrow."""
    sources = [(when, f"{path}-mobile") for when in PHONE] if phone else []
    lines = [f'  <source media="{when}(prefers-color-scheme: {mode})" srcset="{name}-{mode}.svg">'
             for when, name in [*sources, ("", path)] for mode in THEMES]
    return "\n".join(["<picture>", *lines, f'  <img src="{path}-dark.svg" {size} alt="{alt}"></picture>'])


def page_name(case, score):
    """The page for a case (counted from 0) with a score so far; after the last case, the result."""
    if case == len(CASES):
        return f"result-{score}.md"
    return f"case-{case + 1}-{score}.md" if case else "case-1.md"


def case_card(i):
    c = CASES[i]
    return {"side": "right", "title": c["who"], "crop": 50, "lines": c["facts"], "text": ". ".join(c["facts"]) + ".",
            "scene": f"The snake is looking at badge {i + 1} of {len(CASES)}."}


def result_card(score):
    return {**STRIPS["asleep"], "side": "left", "title": f"{score} of {len(CASES)} right.", "lines": RESULTS[score]}


def case_page(i, score):
    c, card = CASES[i], f"./cards/case-{i + 1}"
    intro = f"**{score} of {i} right so far.** {CASES[i - 1]['why']}" if i else "Four accounts, one decision each."
    answers = "\n<br>\n".join(
        f'<a href="./{page_name(i + 1, score + (answer == c["right"]))}">\n'
        + picture(f"{card}-{'abc'[n]}", answer, 'height="48"') + "</a>" for n, answer in enumerate(c["answers"]))
    return (f"# Case {i + 1} of {len(CASES)}\n\n{intro}\n\n"
            + "<p>\n" + picture(card, strip_label(case_card(i)), 'width="100%"', phone=True)
            + f"\n</p>\n\n**What do you do with this account?**\n\n<p>\n{answers}\n</p>\n\n{NOTE}\n\n[Back to profile]({PROFILE})\n")


def result_page(score):
    return (f"# Audit finished\n\n{CASES[-1]['why']}\n\n"
            + "<p>\n" + picture(f"./cards/result-{score}", strip_label(result_card(score)), 'width="100%"', phone=True)
            + f"\n</p>\n\n**{REAL}**\n\n[Read the case study]({CASE_STUDY}) · [See the code]({CODE}) · "
            f"[Contact me]({CONTACT}) · [Try again](./{page_name(0, 0)})\n\n{NOTE}\n\n[Back to profile]({PROFILE})\n")


def check():
    """Play every possible game through the written files."""
    reached = set()
    for route in product(range(3), repeat=len(CASES)):
        name, score = page_name(0, 0), 0
        for case, pick in zip(CASES, route):
            page = (OUT / name).read_text(encoding="utf-8")
            assert case["who"] in page
            reached.add(name)
            links = re.findall(r'<a href="\./(.+?)">.*?alt="(.+?)"', page, re.S)
            assert [alt for _, alt in links] == case["answers"]
            name, score = links[pick][0], score + (case["answers"][pick] == case["right"])
        assert name == f"result-{score}.md" and f"{score} of {len(CASES)} right" in (OUT / name).read_text(encoding="utf-8")
        reached.add(name)
    pages = {p.name for p in OUT.glob("*.md")}
    assert pages == reached and len(pages) == 15, pages ^ reached
    for name in pages:
        for link in re.findall(r'(?:src|srcset|href)="(\./.+?)"|\]\((\./.+?)\)', (OUT / name).read_text(encoding="utf-8")):
            assert (OUT / "".join(link)).is_file(), f"{name} links to {link}"
    return 3 ** len(CASES)


def main():
    (OUT / "cards").mkdir(parents=True, exist_ok=True)
    files = {}
    for i, c in enumerate(CASES):
        assert c["right"] in c["answers"]
        files |= {page_name(i, score): case_page(i, score) for score in range(i + 1)}
        for mode, theme in THEMES.items():
            files |= {f"cards/case-{i + 1}{'-mobile' * m}-{mode}.svg": strip(case_card(i), lineup(theme, i + 1), theme, m)
                      for m in (False, True)}
            files |= {f"cards/case-{i + 1}-{'abc'[n]}-{mode}.svg": button(answer, theme) for n, answer in enumerate(c["answers"])}
    for score in range(len(CASES) + 1):
        files[page_name(len(CASES), score)] = result_page(score)
        for mode, theme in THEMES.items():
            files |= {f"cards/result-{score}{'-mobile' * m}-{mode}.svg": strip(result_card(score), SCENES["asleep"](theme), theme, m)
                      for m in (False, True)}
    for name, content in files.items():
        (OUT / name).write_text(content, encoding="utf-8", newline="\n")
    print(f"Wrote {len(files)} files to {OUT}. All {check()} games end on the right score.")


if __name__ == "__main__":
    main()

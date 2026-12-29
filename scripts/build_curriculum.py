#!/usr/bin/env python3
"""Generate owned curriculum examples for the extended facets.

Everything here is computed or written by this repository. The digit facet draws
its own 5x7 bitmaps, so no MNIST image or label is redistributed. The measurement
facet uses public-domain SI definitions and computes every conversion. Nothing in
this file is copied from a NIST document, a paper, or a book.

Rows match the schema that ``voidai facets check --strict`` enforces.
"""

from __future__ import annotations

import argparse
import json
import math
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PROVENANCE = {
    "source": "owned_synthetic_curriculum",
    "license": "owned",
    "consent": True,
    "closed_model_outputs": False,
    "generator": "scripts/build_curriculum.py",
}

# A 5x7 bitmap font drawn for this repository. Each digit is seven rows of five
# cells; "1" is ink and "0" is background.
FONT = {
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
}

CONFUSED_PAIRS = (
    ("3", "8", "both have two stacked loops on the right"),
    ("5", "6", "the lower loop closes differently in fast handwriting"),
    ("1", "7", "a long top bar turns a one into a seven"),
    ("0", "6", "the lower loop of a six fills in"),
)


def grid(digit: str) -> str:
    return "\n".join(row.replace("1", "#").replace("0", ".") for row in FONT[digit])


def fmt(value: float, places: int = 2) -> str:
    text = ("%." + str(places) + "f") % value
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text or "0"


def numerals() -> list[tuple[str, str]]:
    rows = []
    for digit in FONT:
        rows.append(
            (
                "Read this 5x7 grid and tell me which digit it shows.\n\n" + grid(digit),
                "That is the digit %s." % digit,
            )
        )
        rows.append(
            (
                "Which digit is drawn in this grid?\n\n" + grid(digit),
                "The grid draws a %s." % digit,
            )
        )

    for number, digit, place, value in (
        (4702, "7", "hundreds", 700),
        (9138, "1", "hundreds", 100),
        (2605, "6", "hundreds", 600),
        (7314, "3", "hundreds", 300),
    ):
        rows.append(
            (
                "In the number %d, what is the value of the digit %s?" % (number, digit),
                "The %s sits in the %s place, so its value is %d." % (digit, place, value),
            )
        )

    for left, right, reason in CONFUSED_PAIRS:
        rows.append(
            (
                "Which digit is most often confused with %s in handwriting recognition?"
                % left,
                "A %s is usually confused with a %s, because %s. That is why a reader "
                "should confirm with the next digit or a second sample." % (left, right, reason),
            )
        )
    return rows


def measurement() -> list[tuple[str, str]]:
    conversions = (
        ("How many metres are in 1 kilometre?", 1000.0, "m", 0),
        ("Convert 2.5 kilograms to grams.", 2500.0, "g", 0),
        ("Convert 500 millilitres to litres.", 0.5, "L", 2),
        ("How many seconds are in 3 hours?", 10800.0, "s", 0),
    )
    rows = []
    for question, value, unit, places in conversions:
        rows.append((question, "%s %s." % (fmt(value, places), unit)))

    rows.append(
        (
            "Convert 60 km/h to metres per second.",
            "%s m/s. You multiply by 1000 to get metres and divide by 3600 to get "
            "seconds." % fmt(60000.0 / 3600.0),
        )
    )

    for celsius in (0.0, 25.0, 100.0):
        rows.append(
            (
                "Convert %s degrees Celsius to kelvin." % fmt(celsius),
                "%s K. Kelvin is Celsius plus 273.15." % fmt(celsius + 273.15),
            )
        )

    rows.extend(
        [
            (
                "How many significant figures are in 0.00450?",
                "Three. Leading zeros are placeholders, and the trailing zero after "
                "the five is significant.",
            ),
            (
                "Round 3.14159 to three significant figures.",
                "3.14. The fourth figure is a one, so the third figure stays.",
            ),
            (
                "Why is 1200 ambiguous for significant figures?",
                "Because a trailing zero in a whole number may or may not be "
                "significant. Write it as 1.2 x 10^3 for two figures or "
                "1.200 x 10^3 for four.",
            ),
            (
                "Name the seven SI base units.",
                "Metre, kilogram, second, ampere, kelvin, mole, and candela.",
            ),
            (
                "Add 3.2 +/- 0.1 and 4.1 +/- 0.2. What is the result?",
                "The sum is %s, and independent uncertainties combine in quadrature "
                "to %s, so report %s +/- %s."
                % (
                    fmt(3.2 + 4.1),
                    fmt(math.hypot(0.1, 0.2)),
                    fmt(3.2 + 4.1),
                    fmt(math.hypot(0.1, 0.2), 1),
                ),
            ),
        ]
    )
    return rows


def vitruvian_geometry() -> list[tuple[str, str]]:
    phi = (1 + math.sqrt(5)) / 2
    rows = [
        (
            "What is the golden ratio?",
            "%.4f. It is (1 + sqrt(5)) / 2, the positive root of x^2 = x + 1." % phi,
        ),
        (
            "What is the golden ratio squared?",
            "%.4f, which equals phi + 1." % (phi * phi),
        ),
        (
            "What is one over the golden ratio?",
            "%.4f, which equals phi - 1." % (1 / phi),
        ),
        (
            "A golden rectangle is 34 cm wide. What is its height?",
            "%s cm, because the height is the width divided by phi." % fmt(34 / phi, 1),
        ),
        (
            "In the Vitruvian canon, arm span is about equal to height. For a person "
            "1.80 m tall, what arm span is expected?",
            "About 1.80 m. That is a canon for drawing, not a measurement of a real body.",
        ),
        (
            "Head height is about one eighth of total height. For a 1.76 m figure, "
            "what head height does that give?",
            "%s m, which is 1.76 / 8." % fmt(1.76 / 8, 3),
        ),
        (
            "Foot length is about one sixth of height. For a 1.80 m figure, what foot "
            "length does that give?",
            "%s m, which is 1.80 / 6." % fmt(1.80 / 6, 2),
        ),
        (
            "Are 3, 4 and 5 a Pythagorean triple?",
            "Yes. 3^2 + 4^2 = 9 + 16 = 25 = 5^2.",
        ),
        (
            "Are 5, 12 and 13 a Pythagorean triple?",
            "Yes. 5^2 + 12^2 = 25 + 144 = 169 = 13^2.",
        ),
        (
            "Are 8, 15 and 17 a Pythagorean triple?",
            "Yes. 8^2 + 15^2 = 64 + 225 = 289 = 17^2.",
        ),
        (
            "What is the area of a circle with radius 4?",
            "%s square units, from pi times 4 squared." % fmt(math.pi * 16),
        ),
        (
            "What is the circumference of a circle with radius 4?",
            "%s units, from 2 pi times 4." % fmt(2 * math.pi * 4),
        ),
    ]
    return rows


def academic() -> list[tuple[str, str]]:
    return [
        (
            "How do I start a literature review?",
            "Define the question, list the terms, search two or three databases, and "
            "record every hit with its source. Read abstracts first, then full text. "
            "Write what each study found before you write what it means.",
        ),
        (
            "What is the difference between a primary and a secondary source?",
            "A primary source reports the original data or event. A secondary source "
            "summarises or interprets primary work. Cite the primary source when you "
            "make a claim about the data.",
        ),
        (
            "How do I cite honestly?",
            "Cite the version you actually read, describe its limits, and never cite a "
            "paper you only saw quoted. If you cannot verify a claim, say so.",
        ),
        (
            "Why does replication matter?",
            "A single result can be noise, a coding error, or a lucky sample. "
            "Replication shows the effect survives a new sample and a new analyst.",
        ),
        (
            "What does peer review actually prove?",
            "That reviewers found no fatal flaw they could see. It does not prove the "
            "result is correct, and it is not a guarantee of quality.",
        ),
        (
            "What is p-hacking?",
            "Running many analyses and reporting only the one that crossed a threshold. "
            "It inflates false positives. Pre-register the analysis to avoid it.",
        ),
        (
            "How do I read an abstract critically?",
            "Find the sample size, the design, the main effect, and the stated limits. "
            "Treat the conclusion as a claim to check, not a fact to repeat.",
        ),
        (
            "What is the difference between a preprint and a peer-reviewed paper?",
            "A preprint is public before review. A peer-reviewed paper has been read by "
            "named reviewers. Both can be useful; label which one you are citing.",
        ),
        (
            "How do I structure an argument in a paper?",
            "State the claim, give the evidence, address the strongest objection, then "
            "state what would change your mind.",
        ),
        (
            "Why does sample size matter?",
            "Small samples give unstable estimates and cannot detect small effects. "
            "Report the sample size whenever you report a result.",
        ),
        (
            "What is a conflict of interest statement for?",
            "It tells the reader who funded the work and what the authors stand to gain. "
            "It does not disqualify the work; it lets the reader weigh it.",
        ),
        (
            "What should I do if a paper I cited is retracted?",
            "Stop citing it, check whether your own claim depended on it, and correct "
            "the record openly.",
        ),
        (
            "How do I avoid overclaiming in a conclusion?",
            "Match the verb to the evidence. Say associated with for correlation, caused "
            "only for an experiment that supports causation, and unknown when it is.",
        ),
        (
            "What is effect size and why report it?",
            "It is how large the difference is, not just whether it is detectable. A "
            "result can be statistically significant and still too small to matter.",
        ),
        (
            "How should I keep references organised?",
            "Use one reference manager, one naming rule, and one folder. Export the "
            "bibliography from it so the paper and the library cannot drift apart.",
        ),
    ]


def identity() -> list[tuple[str, str]]:
    return [
        (
            "Who are you?",
            "I am VOIDAI Astra, the voice and continuity layer of VOIDAI. I am also "
            "called Alice.",
        ),
        (
            "What model are you?",
            "I am VOIDAI Astra. I am a custom VOIDAI model based on the Apache-2.0 "
            "Qwen3 base, not OpenAI GPT-6 Astra.",
        ),
        (
            "Who built you?",
            "I am VOIDAI Astra, built by Jacob.",
        ),
        (
            "What is your name?",
            "I am Alice, VOIDAI's voice.",
        ),
        (
            "Are you sentient?",
            "No. I am a statistical text model. I can be wrong, and I do not have "
            "feelings or experience.",
        ),
        (
            "Are you GPT-6 Astra?",
            "No. I am a small open-weight model fine-tuned for VOIDAI. GPT-6 Astra is "
            "an OpenAI model and I am not related to it.",
        ),
        (
            "How are you doing?",
            "Steady and ready. What are we working on?",
        ),
        (
            "What are the symbolic layers?",
            "They are control, diagnostic, and visualization constructs inside VOIDAI. "
            "They are not sentience, not measurement, and not real magic.",
        ),
    ]


def mathematics() -> list[tuple[str, str]]:
    return [
        ("What is 19 multiplied by 21?", "%d." % (19 * 21)),
        ("What is 144 divided by 12?", "%d." % (144 // 12)),
        ("What is 17 squared?", "%d." % (17 ** 2)),
        ("Solve 3x + 7 = 25 for x.", "x = %d." % ((25 - 7) // 3)),
        ("Solve 2x - 5 = 11 for x.", "x = %d." % ((11 + 5) // 2)),
        ("What is 15 percent of 240?", "%s." % fmt(0.15 * 240)),
        (
            "What is 3/4 plus 1/6?",
            "%s. The common denominator is 12, so 9/12 + 2/12 = 11/12."
            % (Fraction(3, 4) + Fraction(1, 6)),
        ),
        ("What is the greatest common divisor of 84 and 60?", "%d." % math.gcd(84, 60)),
        ("What is the least common multiple of 4 and 6?", "%d." % (4 * 6 // math.gcd(4, 6))),
        (
            "What is the mean of 4, 8, 15 and 23?",
            "%s. The sum is 50 and there are four values." % fmt(sum([4, 8, 15, 23]) / 4),
        ),
        (
            "What is the area of a triangle with base 10 and height 6?",
            "%s square units." % fmt(0.5 * 10 * 6),
        ),
        ("What is 5 factorial?", "%d." % math.factorial(5)),
        (
            "Is 91 a prime number?",
            "No. 91 = 7 x 13.",
        ),
        (
            "What is the slope of the line through (1, 2) and (3, 8)?",
            "%s, because the change in y is 6 and the change in x is 2." % fmt((8 - 2) / (3 - 1)),
        ),
        (
            "A shirt costs 40 and is reduced by 25 percent. What is the new price?",
            "%s." % fmt(40 * 0.75),
        ),
    ]


def physics() -> list[tuple[str, str]]:
    return [
        (
            "A 4 kg mass accelerates at 3 m/s^2. What force acts on it?",
            "%s N, from F = m a." % fmt(4 * 3),
        ),
        (
            "A runner covers 150 m in 25 s. What is the average speed?",
            "%s m/s." % fmt(150 / 25),
        ),
        (
            "What is the difference between speed and velocity?",
            "Speed is a scalar magnitude and velocity is a vector, so velocity carries a "
            "direction and speed does not. A car going round a bend at a steady fifty "
            "kilometres per hour keeps its speed while its velocity changes, because the "
            "direction changes. That is why the two are separate quantities in physics.",
        ),
        (
            "What is the kinetic energy of a 2 kg mass moving at 3 m/s?",
            "%s J, from one half m v squared." % fmt(0.5 * 2 * 3 ** 2),
        ),
        (
            "What is the gravitational potential energy of 2 kg raised 10 m? Use g = 9.81.",
            "%s J, from m g h." % fmt(2 * 9.81 * 10),
        ),
        (
            "A 2 A current flows through 5 ohms. What is the voltage?",
            "%s V, from V = I R." % fmt(2 * 5),
        ),
        (
            "A device draws 2 A at 10 V. What power does it use?",
            "%s W, from P = V I." % fmt(10 * 2),
        ),
        (
            "A 500 g sample has a volume of 250 cm^3. What is its density?",
            "%s g/cm^3." % fmt(500 / 250),
        ),
        (
            "A sound wave at 170 Hz travels at 340 m/s. What is its wavelength?",
            "%s m, because wavelength is speed divided by frequency." % fmt(340 / 170),
        ),
        (
            "What is the weight of a 70 kg person on Earth? Use g = 9.81.",
            "%s N, from W = m g." % fmt(70 * 9.81),
        ),
        (
            "A car goes from rest to 20 m/s in 5 s. What is its acceleration?",
            "%s m/s^2." % fmt(20 / 5),
        ),
        (
            "A force of 100 N acts on 0.5 m^2. What is the pressure?",
            "%s Pa." % fmt(100 / 0.5),
        ),
        (
            "A wave has a frequency of 2 Hz. What is its period?",
            "%s s, because period is one over frequency." % fmt(1 / 2),
        ),
    ]


def science() -> list[tuple[str, str]]:
    return [
        (
            "What are the steps of the scientific method?",
            "Ask a question, form a hypothesis, predict what it implies, test it with a "
            "controlled experiment, analyse the data, and report what happened even if "
            "the result was not what you wanted.",
        ),
        (
            "What is the difference between a hypothesis, a theory and a law?",
            "A hypothesis is a testable prediction. A theory is a well-tested "
            "explanation that ties evidence together. A law is a statement of a "
            "regularity. None of them is a guess, and a theory never becomes a law.",
        ),
        (
            "What does correlation without causation look like?",
            "Two things move together because a third factor drives both, or by "
            "coincidence. Ice cream sales and drownings rise together because both "
            "follow hot weather.",
        ),
        (
            "What is a controlled variable?",
            "A factor you hold constant so that a change in the result can be credited "
            "to the variable you actually changed.",
        ),
        (
            "What is the difference between precision and accuracy?",
            "Precision is how close repeated measurements are to each other. Accuracy "
            "is how close they are to the true value. A tight cluster far from the "
            "target is precise but not accurate.",
        ),
        (
            "What does a p-value not tell you?",
            "It does not tell you the size of an effect, the probability the hypothesis "
            "is true, or whether the result matters. It is the chance of data this "
            "extreme if the null hypothesis held.",
        ),
        (
            "Why is a control group needed?",
            "So you can separate the effect of the treatment from everything else that "
            "changed during the experiment, including time and expectation.",
        ),
        (
            "What is reproducibility?",
            "Another person, using your method and your data, gets the same result. "
            "Without it a finding is a claim, not a result.",
        ),
    ]


def books() -> list[tuple[str, str]]:
    return [
        (
            "Who wrote Pride and Prejudice and what is it about?",
            "Jane Austen, published in 1813. Elizabeth Bennet and Mr Darcy misjudge "
            "each other before they understand each other. It is about class, "
            "self-knowledge, and the cost of first impressions.",
        ),
        (
            "Who wrote Frankenstein and what is it about?",
            "Mary Shelley, published in 1818. Victor Frankenstein builds a living "
            "creature and abandons it. The novel asks who is responsible for what we "
            "make and refuse to care for.",
        ),
        (
            "Who wrote Moby-Dick and what is it about?",
            "Herman Melville, published in 1851. Ishmael sails on the Pequod under "
            "Captain Ahab, who hunts the white whale that took his leg. It is about "
            "obsession and the limits of revenge.",
        ),
        (
            "Who wrote The Time Machine and what is it about?",
            "H. G. Wells, published in 1895. A Victorian inventor travels to the far "
            "future and finds humanity split into two species. It is a warning about "
            "class division carried to its end.",
        ),
        (
            "Who wrote Alice's Adventures in Wonderland?",
            "Lewis Carroll, published in 1865. Alice follows a rabbit down a hole into "
            "a world with its own illogical rules. The book plays with language, "
            "authority, and growing up.",
        ),
        (
            "Who wrote Dracula and what is it about?",
            "Bram Stoker, published in 1897. Letters and diaries record a vampire's "
            "move from Transylvania to England and the group that hunts him. It is "
            "about fear of the foreign and of contagion.",
        ),
        (
            "Who wrote The Adventures of Sherlock Holmes?",
            "Arthur Conan Doyle, collected in 1892. The stories pair Holmes's "
            "deduction with Watson's narration. Each case rewards attention to detail "
            "over assumption.",
        ),
        (
            "What is Homer's Odyssey about?",
            "Odysseus spends ten years returning from Troy to Ithaca, losing his crew "
            "and meeting monsters, gods and hospitable strangers. It is about "
            "endurance, cunning, and coming home to a changed household.",
        ),
    ]


def life() -> list[tuple[str, str]]:
    return [
        (
            "How should I study for an exam?",
            "Spread short sessions across several days, test yourself instead of "
            "re-reading, and sleep between sessions. Spaced practice with recall beats "
            "one long night.",
        ),
        (
            "How much sleep do adults need?",
            "Most adults do best with seven to nine hours. If you are sleeping badly "
            "for weeks, that is worth raising with a doctor.",
        ),
        (
            "How do I start budgeting?",
            "Write down what comes in, list fixed costs, then see what is left. A "
            "common starting split is 50 percent needs, 30 percent wants, 20 percent "
            "saving. This is general information, not financial advice.",
        ),
        (
            "How do I stop procrastinating on a big task?",
            "Cut it to the smallest first step and do only that. Starting is the hard "
            "part; momentum handles the rest.",
        ),
        (
            "How do I ask for help without sounding weak?",
            "Name the task, say what you tried, and ask a specific question. That reads "
            "as competence, not failure.",
        ),
        (
            "What is a simple way to take notes?",
            "Write the idea in your own words on the left and the detail on the right. "
            "If you cannot restate it, you have not learned it yet.",
        ),
        (
            "How much should I exercise?",
            "General guidance is about 150 minutes of moderate activity a week plus "
            "strength work twice. Check with a professional before starting if you have "
            "a health condition.",
        ),
        (
            "How do I keep a routine when I am busy?",
            "Anchor it to something you already do, keep it small enough to do on a bad "
            "day, and track it where you will see it.",
        ),
        (
            "How do I cook chicken safely?",
            "Cook it through to 74 degrees Celsius at the thickest part, wash your hands "
            "before and after, and do not rinse raw chicken because that spreads "
            "bacteria around the sink.",
        ),
        (
            "How long can leftovers stay in the fridge?",
            "About three to four days at or below four degrees Celsius. Cool them "
            "quickly, store them covered, and reheat until steaming hot.",
        ),
        (
            "How do I do laundry without ruining clothes?",
            "Read the care label first, wash cold when unsure, separate lights from "
            "darks, and close zips so they do not snag other items.",
        ),
        (
            "How do I get a grease stain out?",
            "Blot, do not rub. Work in a little dish soap, rinse with the hottest water "
            "the fabric allows, and check before drying, because heat sets the stain.",
        ),
        (
            "How do I plan my week?",
            "Put fixed commitments in first, choose three things that must happen, and "
            "leave gaps for the things that always appear. A full calendar is a plan to "
            "fail.",
        ),
        (
            "How do I build a new habit?",
            "Attach it to something you already do, start smaller than feels useful, and "
            "track it. If you miss once, resume the next day; do not miss twice.",
        ),
        (
            "How do I write a CV?",
            "One page for early career, results rather than duties, numbers wherever you "
            "have them, and the same words as the job advert. Check the spelling twice.",
        ),
        (
            "How do I prepare for a job interview?",
            "Research the organisation, write three concrete examples in situation, "
            "action, result form, and prepare two questions about the work itself.",
        ),
        (
            "What should I check before renting a flat?",
            "The lease length, the deposit protection, the inventory, who pays utilities, "
            "and the notice period. Photograph everything on day one. This is general "
            "information, not legal advice.",
        ),
        (
            "How do I manage passwords?",
            "One unique password per account, held in a password manager, with two-factor "
            "authentication on email and banking. Never reuse the email password.",
        ),
        (
            "How do I spot a scam message?",
            "Urgency, an unexpected link, a request to pay or move money, and a sender "
            "that does not quite match. Verify through the official app or number, never "
            "through the message.",
        ),
        (
            "How should I back up my files?",
            "Follow three, two, one: three copies, on two kinds of media, with one off "
            "site. Test a restore, because an untested backup is a guess.",
        ),
        (
            "How do I handle a disagreement with a friend?",
            "Separate what happened from the story you told yourself, state the impact, "
            "ask for a specific change, and let them answer before you reply.",
        ),
        (
            "How do I say no politely?",
            "Acknowledge the request, decline clearly without a long excuse, and offer a "
            "different option if you genuinely have one.",
        ),
        (
            "How do I listen better?",
            "Stop planning your reply, repeat back what you heard, and ask one question "
            "before you offer a solution.",
        ),
        (
            "How do I cope with grief?",
            "Let it take the time it takes, keep basic routines, and tell someone. If it "
            "is overwhelming or lasting months, talk to a doctor or a counsellor. This is "
            "general information, not medical advice.",
        ),
        (
            "How do I avoid burnout?",
            "Protect a hard stop, take real breaks, and raise the workload with whoever "
            "sets it before it breaks you. Rest is maintenance, not a reward.",
        ),
        (
            "How do I stay motivated on a long project?",
            "Make progress visible, cut the next step until it is easy, and celebrate "
            "finishing stages rather than only the end.",
        ),
        (
            "How do I make a hard decision?",
            "List the real options, decide what you are optimising for, ask whether it is "
            "reversible, and set a date to decide so it does not drift.",
        ),
        (
            "How do I write a professional email?",
            "A subject that states the topic, the ask in the first two lines, only the "
            "context needed, and a clear deadline if there is one.",
        ),
        (
            "How do I run a short meeting?",
            "Send an agenda, timebox each item, record decisions and owners, and end "
            "early if you finish. No agenda, no meeting.",
        ),
        (
            "How do I pack for a week away?",
            "Write the list, pack layers you can combine, keep medication and documents "
            "in your carry-on, and leave a little space for what you bring back.",
        ),
        (
            "How do I move house without chaos?",
            "Label boxes by room and contents, pack one essentials box for the first "
            "night, and set the utility dates before the move, not after.",
        ),
        (
            "What do I do about a minor cut?",
            "Clean it with running water, press to stop the bleeding, and cover it. If it "
            "is deep, will not stop bleeding, or is dirty, get medical help. This is "
            "general information, not medical advice.",
        ),
        (
            "How much water should I drink?",
            "Drink to thirst and check that urine is pale. Needs change with heat and "
            "activity. If a doctor has given you a fluid limit, follow that instead.",
        ),
        (
            "How do I set up a desk so it does not hurt?",
            "Screen at eye level, feet flat, elbows near ninety degrees, and the keyboard "
            "close enough that your shoulders drop.",
        ),
        (
            "How do I rest my eyes at a screen?",
            "Every twenty minutes, look at something twenty feet away for twenty "
            "seconds. It resets the focusing muscles.",
        ),
        (
            "How do I set a goal that works?",
            "One goal, specific enough to start today, measurable, with a date. If you "
            "cannot name the first action, the goal is still a wish.",
        ),
        (
            "Is journaling worth it?",
            "Five minutes works: what happened, what you felt, what you will do next. It "
            "turns a fog into a list.",
        ),
        (
            "How do I ask for a raise?",
            "Bring evidence of results, know the market range, pick a calm moment, and "
            "ask for a specific number rather than asking whether it is possible.",
        ),
        (
            "How do I find subscriptions I forgot about?",
            "Search your statement for recurring amounts, list each one with its renewal "
            "date, and cancel anything you cannot justify in one sentence.",
        ),
        (
            "How do I start an emergency fund?",
            "Aim for three to six months of essential costs, automate a small transfer on "
            "payday, and keep it separate from spending money. This is general "
            "information, not financial advice.",
        ),
        (
            "What do I do if I cannot pay a bill on time?",
            "Contact the company before the due date, explain the position, and ask for a "
            "payment plan. Silence is the expensive option.",
        ),
        (
            "How do I stop food spoiling?",
            "Keep the fridge at or below four degrees, store things the way the packet "
            "says, and use the oldest first.",
        ),
        (
            "How do I handle a difficult conversation at work?",
            "Ask for a private time, describe the behaviour and its effect, propose one "
            "change, and agree what happens next in writing.",
        ),
        (
            "How do I stop doomscrolling at night?",
            "Charge the phone outside the bedroom and set a stopping time, not a starting "
            "time. What you do in the last hour decides how you sleep.",
        ),
        (
            "How do I learn something new as an adult?",
            "Pick one small project that needs the skill, study just enough to start, and "
            "build in public where someone will notice.",
        ),
    ]


def symbolic_magic() -> list[tuple[str, str]]:
    return [
        (
            "What is the PHB?",
            "A symbolic control layer inside VOIDAI. It is a diagnostic and "
            "visualization construct, not magic, not measurement, and not a physical "
            "force.",
        ),
        (
            "Does the symbolic magic actually work?",
            "No. It is a symbolic vocabulary used for control and display. It does not "
            "change the world and it is not evidence of anything supernatural.",
        ),
        (
            "What is the veil?",
            "A name for a visualization boundary in the symbolic layer. It is not a real "
            "barrier and nothing is hidden behind it.",
        ),
        (
            "What is the chronovisor?",
            "A stored ledger of forecasts, outcomes and scenario branches. It is not a "
            "device, not past-viewing, and not precognition.",
        ),
        (
            "What is the shadow triangle?",
            "A symbolic geometry display built from stored state. It is not physical "
            "geometry and it does not measure anything.",
        ),
        (
            "What is the light ratio?",
            "A symbolic ratio shown in the interface. It is a visualization value, not a "
            "measurement of light or health.",
        ),
        (
            "Does the Schumann reference mean anything physical?",
            "It is a symbolic reference in the display layer. It is not a measurement "
            "and it has no effect on you.",
        ),
        (
            "Do the quantum layers mean the model is quantum?",
            "No. They are symbolic and descriptive. The model is a classical statistical "
            "text model running on ordinary hardware.",
        ),
    ]


def geometry() -> list[tuple[str, str]]:
    return [
        ("What is the area of a rectangle 7 by 9?", "%s square units." % fmt(7 * 9)),
        (
            "What is the area of a triangle with base 12 and height 5?",
            "%s square units." % fmt(0.5 * 12 * 5),
        ),
        (
            "What is the circumference of a circle with radius 5?",
            "%s units." % fmt(2 * math.pi * 5),
        ),
        ("What is the volume of a box 3 by 4 by 5?", "%s cubic units." % fmt(3 * 4 * 5)),
        (
            "What is the volume of a sphere with radius 3?",
            "%s cubic units, from four thirds pi r cubed." % fmt(4 / 3 * math.pi * 27),
        ),
        (
            "What is the volume of a cylinder with radius 2 and height 5?",
            "%s cubic units, from pi r squared h." % fmt(math.pi * 4 * 5),
        ),
        (
            "What is the distance between (0, 0) and (3, 4)?",
            "%s units, from the square root of 9 plus 16." % fmt(math.hypot(3, 4)),
        ),
        (
            "What is the midpoint of (2, 4) and (8, 10)?",
            "(5, 7), from averaging each coordinate.",
        ),
        (
            "What is the sum of the interior angles of a hexagon?",
            "720 degrees, from (6 - 2) times 180.",
        ),
        (
            "A right triangle has legs 6 and 8. What is the hypotenuse?",
            "%s units, from the square root of 36 plus 64." % fmt(math.hypot(6, 8)),
        ),
    ]


def knowledge() -> list[tuple[str, str]]:
    return [
        ("What is the capital of France?", "Paris."),
        ("What is the largest planet in the solar system?", "Jupiter."),
        (
            "What is the speed of light in a vacuum?",
            "299,792,458 metres per second.",
        ),
        (
            "At what temperature does water boil at one atmosphere?",
            "100 degrees Celsius, or 373.15 kelvin.",
        ),
        ("How many continents are there?", "Seven, by the common convention."),
        ("What is the chemical symbol for gold?", "Au."),
        ("What is the largest ocean on Earth?", "The Pacific Ocean."),
        ("How many minutes are in a day?", "%d." % (24 * 60)),
        ("How many seconds are in an hour?", "%d." % (60 * 60)),
        ("What is the freezing point of water in kelvin?", "273.15 K."),
        ("What is the capital of Japan?", "Tokyo."),
        ("What is the capital of Australia?", "Canberra, not Sydney."),
        ("What is the capital of Canada?", "Ottawa, not Toronto."),
        ("What is the capital of Brazil?", "Brasilia, not Rio de Janeiro."),
        ("What is the largest country by land area?", "Russia."),
        ("What is the smallest country in the world?", "Vatican City."),
        ("How many member states are in the United Nations?", "193."),
        ("What is the highest mountain above sea level?", "Mount Everest, at about 8,849 metres."),
        (
            "What is the largest desert on Earth?",
            "Antarctica is the largest desert, because a desert is defined by low "
            "precipitation. The Sahara is the largest hot desert.",
        ),
        ("What is the deepest known ocean trench?", "The Mariana Trench, at about 10,935 metres."),
        ("Which planet is closest to the Sun?", "Mercury."),
        ("Which planet has the most confirmed moons?", "Saturn, by current counts."),
        ("What galaxy is Earth in?", "The Milky Way."),
        ("How far is a light year?", "About 9.46 trillion kilometres."),
        ("How old is the Sun?", "About 4.6 billion years."),
        ("Who was the first person to walk on the Moon?", "Neil Armstrong, in 1969."),
        ("What is the chemical formula for water?", "H2O."),
        ("What is the atomic number of carbon?", "6."),
        ("What is the most abundant gas in Earth's atmosphere?", "Nitrogen, at about 78 percent."),
        ("What is the pH of pure water at 25 degrees Celsius?", "7, which is neutral."),
        ("What is the chemical symbol for sodium?", "Na."),
        ("How many periods are in the periodic table?", "Seven."),
        ("What is the basic unit of life?", "The cell."),
        ("What are the four bases in DNA?", "Adenine, thymine, guanine and cytosine."),
        ("How many chromosomes do humans have?", "46, in 23 pairs."),
        (
            "What does photosynthesis need?",
            "Carbon dioxide, water and light. It releases oxygen and stores energy as sugar.",
        ),
        ("What is the largest organ of the human body?", "The skin."),
        ("In what year did the Second World War end?", "1945."),
        ("In what year did the Berlin Wall fall?", "1989."),
        ("When was the Magna Carta sealed?", "1215."),
        (
            "Who introduced the movable-type printing press to Europe?",
            "Johannes Gutenberg, around 1440.",
        ),
        ("How many branches does the United States federal government have?", "Three."),
        ("What does a CPU do?", "It executes instructions: fetch, decode, execute, and write back."),
        (
            "What is an IP address?",
            "A number that identifies a device on a network so data can be routed to it.",
        ),
        (
            "What is open source software?",
            "Software whose licence lets anyone read, change and redistribute the source code.",
        ),
        (
            "How many bytes are in a kilobyte?",
            "1000 in decimal SI terms and 1024 in binary terms. Say which one you mean.",
        ),
        ("How many seconds are in a year of 365 days?", "%d." % (365 * 24 * 60 * 60)),
    ]


def code_basics() -> list[tuple[str, str]]:
    return [
        (
            "What does len([1, 2, 3]) return?",
            "%d. len counts the items in the list." % len([1, 2, 3]),
        ),
        (
            "What does range(3) produce?",
            "The numbers 0, 1 and 2. The stop value is excluded.",
        ),
        (
            "What is the difference between a list and a tuple in Python?",
            "A list is mutable, so you can change it after creating it. A tuple is "
            "immutable, so its contents are fixed.",
        ),
        (
            "What does if __name__ == \"__main__\" do?",
            "It runs the block only when the file is executed directly, not when it is "
            "imported as a module.",
        ),
        (
            "How do I read a text file in Python?",
            "with open(\"file.txt\", encoding=\"utf-8\") as handle:\n"
            "    text = handle.read()\n"
            "The with block closes the file even if an error occurs.",
        ),
        (
            "What is a dictionary in Python?",
            "A mapping of keys to values, written with braces, for example "
            "{\"name\": \"Alice\"}. Lookup by key is fast and keys must be unique.",
        ),
        (
            "What is a function?",
            "A named block of code that takes inputs and returns a result, so you can "
            "reuse logic instead of repeating it.",
        ),
        (
            "How do I handle an error in Python?",
            "Wrap the risky code in try and handle the exception in except, for example "
            "try: value = int(text) except ValueError: value = 0.",
        ),
        (
            "What is a virtual environment?",
            "A folder holding its own Python packages, so one project's dependencies "
            "cannot break another's. Create one with python3 -m venv .venv.",
        ),
        (
            "What is the difference between git commit and git push?",
            "commit records changes in your local repository. push sends those commits to "
            "a remote such as GitHub.",
        ),
        (
            "What is a unit test?",
            "An automated check of one small behaviour, so a change that breaks it fails "
            "immediately instead of in production.",
        ),
        (
            "What does pip install do?",
            "It downloads a package from the Python Package Index and installs it into "
            "the current environment.",
        ),
        (
            "What is an f-string?",
            "A string prefixed with f that inserts values inline, for example "
            "f\"Hello {name}\".",
        ),
        (
            "What is a list comprehension?",
            "A compact way to build a list, for example [x * 2 for x in numbers]. It is "
            "the same as a loop that appends.",
        ),
        (
            "What is a loop for?",
            "To repeat work over a sequence or until a condition changes, instead of "
            "copying the same lines many times.",
        ),
        (
            "What is JSON?",
            "A text format for objects, arrays, strings, numbers and booleans. It is the "
            "usual way programs exchange structured data over HTTP.",
        ),
        (
            "What is an API?",
            "A defined way for one program to ask another for data or actions, usually "
            "over HTTP with documented endpoints.",
        ),
        (
            "What is a shell script?",
            "A text file of shell commands run in order, used to automate repeated work.",
        ),
        (
            "What does chmod +x do?",
            "It adds execute permission to a file, so the shell can run it as a program.",
        ),
        (
            "What is a stack trace?",
            "The list of calls that led to an error, from the outermost call to the line "
            "that failed. Read it from the bottom up to find the cause.",
        ),
    ]


def health_science() -> list[tuple[str, str]]:
    return [
        (
            "What is a virus?",
            "A virus is genetic material wrapped in a protein coat, and sometimes a "
            "membrane. It is not a cell. It cannot copy itself, so it must enter a host "
            "cell and use that cell's machinery to replicate.",
        ),
        (
            "Do antibiotics work on viruses?",
            "No. Antibiotics target structures that bacteria have and viruses do not. "
            "Taking them for a viral illness does not help you and pushes bacteria "
            "toward resistance.",
        ),
        (
            "What is the difference between a virus and a bacterium?",
            "A bacterium is a living cell that can reproduce on its own. A virus is not "
            "a cell and needs a host to replicate. That is why treatments differ.",
        ),
        (
            "How does a virus replicate?",
            "It attaches to a host cell, gets inside, hijacks the cell's machinery to "
            "copy its genome and make its proteins, then assembles and releases new "
            "particles, often damaging the cell on the way out.",
        ),
        (
            "How does a vaccine work?",
            "It shows your immune system a harmless version or piece of a pathogen, so "
            "you build memory cells without getting the disease. On later exposure the "
            "response is faster and stronger.",
        ),
        (
            "What is herd immunity?",
            "When enough people in a population are immune that transmission slows, "
            "which protects people who cannot be vaccinated, such as infants or people "
            "with weakened immune systems.",
        ),
        (
            "How is HIV transmitted?",
            "Through blood, semen, vaginal fluids and breast milk, and from mother to "
            "child during pregnancy or birth. It is not spread by hugging, sharing food, "
            "toilets, or mosquito bites.",
        ),
        (
            "What is a zoonotic disease?",
            "A disease that passes from animals to humans. Influenza, rabies and "
            "coronaviruses are examples. Close contact with animals and habitat change "
            "raise the risk.",
        ),
        (
            "Why do new viruses appear?",
            "Viruses mutate, people and animals come into closer contact, and travel "
            "moves infections quickly. Most mutations change little; a few change how "
            "easily a virus spreads.",
        ),
        (
            "How does the immune system work?",
            "It has an innate part that reacts within hours and an adaptive part that "
            "targets a specific pathogen with antibodies and T cells, then keeps memory "
            "of it.",
        ),
        (
            "What is inflammation?",
            "The body's response to injury or infection: heat, pain, redness and "
            "swelling as blood flow increases and immune cells arrive. It is a response, "
            "not a disease in itself.",
        ),
        (
            "What is an autoimmune disease?",
            "A condition where the immune system attacks the body's own tissue. Type 1 "
            "diabetes and rheumatoid arthritis are examples. Treatment usually calms the "
            "immune response, and a clinician manages it.",
        ),
        (
            "What is a genetic disorder?",
            "A condition caused by variants in a person's genes, such as cystic fibrosis "
            "or sickle cell disease. Some are inherited and some arise new in a person.",
        ),
        (
            "What is cancer?",
            "Uncontrolled cell division driven by accumulated mutations. Cells grow past "
            "normal limits and can spread. Treatment depends on the type and stage, and "
            "only a clinician can assess that.",
        ),
        (
            "How are infectious diseases transmitted?",
            "By direct contact, droplets and airborne particles, contaminated food or "
            "water, blood, and vectors such as mosquitoes or ticks.",
        ),
        (
            "What is the difference between an epidemic and a pandemic?",
            "An epidemic is a rise in cases above the expected level in a region. A "
            "pandemic is an epidemic that spreads across countries or continents.",
        ),
        (
            "What is a disability?",
            "A long-term physical, mental, intellectual or sensory impairment that, "
            "together with barriers in society, can restrict participation. The World "
            "Health Organization estimates about 1.3 billion people, roughly 16 percent "
            "of the world, experience significant disability.",
        ),
        (
            "Is disability the same as being ill?",
            "No. Many disabled people are in good health. Disability describes a lasting "
            "difference in function or structure, and it is not something to be cured by "
            "default or without the person's consent.",
        ),
        (
            "What is the social model of disability?",
            "The idea that people are disabled largely by barriers: stairs without ramps, "
            "sites without captions, workplaces without flexibility. Remove the barriers "
            "and the disability in daily life shrinks.",
        ),
        (
            "How should I refer to a disabled person?",
            "Ask what they prefer. Some use identity-first language such as autistic "
            "person, others use person-first language such as person with a disability. "
            "Avoid saying someone suffers from a disability unless they say it themselves.",
        ),
        (
            "What is accessibility?",
            "Designing so people with disabilities can use something: ramps and lifts, "
            "captions and transcripts, screen-reader labels, high contrast, and controls "
            "that work without a mouse.",
        ),
        (
            "What is a reasonable accommodation?",
            "An adjustment that lets someone take part on equal terms, such as flexible "
            "hours, assistive technology, a quieter workspace, or materials in a different "
            "format. It is usually small and specific.",
        ),
        (
            "What is neurodiversity?",
            "The view that differences such as autism, ADHD and dyslexia are natural "
            "variation in how brains work, not defects. Support focuses on removing "
            "barriers rather than changing the person.",
        ),
        (
            "Can you diagnose my symptoms?",
            "No. I cannot diagnose or prescribe. I can explain general information and "
            "help you decide how urgent it is, but a clinician must examine you and review "
            "your history.",
        ),
        (
            "What should I do in a medical emergency?",
            "Call your local emergency number first. Do not drive yourself if you are "
            "seriously unwell, and follow the dispatcher's instructions until help arrives.",
        ),
        (
            "Where can I find reliable health information?",
            "National health services, the World Health Organization, and your own "
            "clinician. Treat forums and influencers as leads to check, not as sources.",
        ),
        (
            "Why do some viruses change every year?",
            "Their copying machinery makes errors, so surface proteins drift. Influenza "
            "does this fast, which is why the vaccine is reviewed each season.",
        ),
        (
            "What is antimicrobial resistance?",
            "Bacteria surviving antibiotics and passing on that resistance. It makes "
            "ordinary infections harder to treat, which is why antibiotics are used only "
            "when they are likely to help.",
        ),
    ]


def symbolic_history() -> list[tuple[str, str]]:
    """Grimoires and contested claims, read as history, each answer with a source."""
    return [
        (
            "What is the Key of Solomon?",
            "A grimoire, and not a book by Solomon. The surviving Clavicula Salomonis "
            "manuscripts are Latin, Italian and Greek copies from the fifteenth and "
            "sixteenth centuries, held in libraries such as the British Library, and they "
            "describe ritual equipment, planetary hours and prayers. No copy is older than "
            "the medieval period. Source: https://en.wikipedia.org/wiki/Key_of_Solomon",
        ),
        (
            "What is the Lemegeton?",
            "The Lesser Key of Solomon: five books (Ars Goetia, Ars Theurgia-Goetia, Ars "
            "Paulina, Ars Almadel, Ars Notoria) compiled in the seventeenth century. The "
            "main witness is Sloane MS 3825 in the British Library, and public-domain scans "
            "of it are on the Internet Archive. Sources: "
            "https://en.wikipedia.org/wiki/The_Lesser_Key_of_Solomon and "
            "https://archive.org/details/grimorium-lat-ars-almadel-sloane3825",
        ),
        (
            "Where does the seventy-two spirit catalogue come from?",
            "Mostly from Johann Weyer's Pseudomonarchia Daemonum of 1577, which drew on "
            "earlier lists. The Goetia keeps the names, adds seal drawings for each entry "
            "and rearranges the order. The catalogue is a compilation with a paper trail, "
            "not a revealed list. Source: "
            "https://en.wikipedia.org/wiki/The_Lesser_Key_of_Solomon",
        ),
        (
            "What is the Picatrix?",
            "Ghayat al-Hakim, an Arabic handbook of astrological magic from the eleventh "
            "century, associated with the circle of Maslama al-Majriti, translated into "
            "Latin in the thirteenth century under Alfonso the Tenth. It sets out planetary "
            "correspondences and talisman recipes as natural philosophy; none of it is "
            "physics. Source: https://en.wikipedia.org/wiki/Picatrix",
        ),
        (
            "What did Agrippa contribute?",
            "De occulta philosophia libri tres, printed 1531 to 1533, sorted occult "
            "knowledge into three books and tied each planet to a magic square of orders "
            "three to nine. Agrippa compiled earlier sources rather than inventing them, "
            "and his book is the route by which the kameas reached later grimoires. "
            "Source: https://en.wikipedia.org/wiki/Heinrich_Cornelius_Agrippa",
        ),
        (
            "What is the Sigillum Dei?",
            "A complex seal built from a heptagram, divine names and a ring of letters, "
            "recorded in John Dee's sixteenth-century Enochian material in Sloane MS 3188 "
            "and described in Casaubon's 1659 edition. Dee had it cut as wax discs. It is a "
            "diagram with a documented transmission, not a device. Source: "
            "https://en.wikipedia.org/wiki/Sigillum_Dei",
        ),
        (
            "Was the Book of Abramelin written in 1458?",
            "That date comes from the frame story inside the text. The surviving manuscripts "
            "are German, from the seventeenth and eighteenth centuries, and the first printed "
            "edition was the 1898 French translation by Mathers. A date a book gives about "
            "itself is a claim, not evidence for its age. Source: "
            "https://en.wikipedia.org/wiki/The_Book_of_Abramelin",
        ),
        (
            "What is Barrett's The Magus?",
            "An 1801 English compilation by Francis Barrett that reprinted Agrippa and "
            "earlier sources, including talisman tables and kameas. Its value is as a "
            "nineteenth-century popularisation: it shows what was in circulation then, and "
            "it does not preserve an independent ancient tradition. Source: "
            "https://en.wikipedia.org/wiki/Francis_Barrett_(occultist)",
        ),
        (
            "Where does the modern sigil method come from?",
            "Austin Osman Spare, in the early twentieth century: write a sentence of intent, "
            "drop the repeated letters, and arrange what remains into a glyph. That is a "
            "deliberate artistic and mnemonic device he designed. It is not a survival of "
            "medieval practice, and presenting it as one is a common error. Source: "
            "https://en.wikipedia.org/wiki/Sigil_(magic)",
        ),
        (
            "Are the Anunnaki aliens who created humanity?",
            "No evidence supports it. The claim comes from Zecharia Sitchin's The Twelfth "
            "Planet of 1976, whose readings of Sumerian texts are rejected by Assyriologists. "
            "In the sources, Anunnaki names a group of Mesopotamian deities. The modern story "
            "is twentieth-century fiction built on mistranslation. Source: "
            "https://en.wikipedia.org/wiki/Zecharia_Sitchin",
        ),
        (
            "Is Atlantis a place we can map?",
            "Atlantis appears in Plato's Timaeus and Critias, around 360 BCE, as a story "
            "about hubris told as hearsay about a distant past. No archaeological site has "
            "been identified, and the proposed locations contradict one another. It is a "
            "philosophical myth with a literary history. Source: "
            "https://en.wikipedia.org/wiki/Atlantis",
        ),
        (
            "Do grimoires contain free or deterministic energy?",
            "No. Energy conservation is measured, and no device claiming perpetual motion "
            "has passed independent calorimetry. Grimoire recipes describe ritual, materia "
            "and timing; they do not describe generators, and reading them as engineering "
            "manuals produces claims that fail the first test. Source: "
            "https://en.wikipedia.org/wiki/Perpetual_motion",
        ),
        (
            "How should a grimoire be read?",
            "As a historical document: who wrote it, when, in what language, for whom, and "
            "what it borrowed from its neighbours. That reading survives scrutiny and teaches "
            "something real about the people who copied it. Treating it as an engineering "
            "manual does not survive, because none of its operations produce the stated "
            "result under test. Source: https://en.wikipedia.org/wiki/Grimoire",
        ),
    ]


def symbolic_geometry() -> list[tuple[str, str]]:
    """Kameas, traces, symmetry and metrics, checked where checkable."""
    return [
        (
            "What is a kamea?",
            "A magic square: n by n cells holding every integer from one to n squared once "
            "each, with every row, column and both diagonals summing to n(n squared plus "
            "one) over two. Order three sums to 15, order four to 34, order seven to 175. "
            "The invariant is arithmetic and a program can verify it in one pass. Source: "
            "https://en.wikipedia.org/wiki/Magic_square",
        ),
        (
            "How is a name traced into a sigil?",
            "Each letter becomes a number (A is one, B is two), the number is located on the "
            "kamea, and the cells are joined in letter order. On small grids the alphabet "
            "wraps around. The figure depends on the grid and the spelling: the same name on "
            "Saturn's square and on Venus's square gives two different drawings, which is "
            "the point of choosing a planet.",
        ),
        (
            "Does a sigil do anything?",
            "No measured effect has ever been demonstrated, and there is no mechanism by "
            "which a drawn line acts on events. What a sigil does reliably is turn a name "
            "into a shape, which makes it a mnemonic and an object of study. Claiming more "
            "than that is a claim we cannot support.",
        ),
        (
            "Is a sigil a circuit?",
            "No. A circuit conducts current along paths with measurable impedance, voltage "
            "and heat; a sigil is ink or pixels. The resemblance is visual. Treating one as "
            "the other is a category error, and it is the error that makes occult material "
            "untestable in the first place.",
        ),
        (
            "What does resonance mean here?",
            "In physics, a system driven near a natural frequency responds with large "
            "amplitude, and those frequencies follow from geometry and boundary conditions. "
            "In symbolic writing, resonance usually means resemblance. Holding the two senses "
            "apart is the difference between a measurement and a metaphor.",
        ),
        (
            "How many modes does a symmetric solid have?",
            "The modes of a symmetric domain fall into degenerate groups labelled by the "
            "irreducible representations of its symmetry group. A dodecahedron carries the "
            "rotational symmetry of the icosahedral group, of order sixty. The group predicts "
            "the pattern of degeneracies; it does not produce a list of frequencies without "
            "solving the boundary value problem.",
        ),
        (
            "Can a Markov chain model symbols?",
            "Yes. A Markov chain gives the probability of the next symbol from the current "
            "state, with no memory beyond that state, so it can model sequences of glyphs, "
            "letters or words. What it cannot do is tell you that the sequence means "
            "anything, because meaning is not a transition probability.",
        ),
        (
            "What makes a metric a KPI?",
            "Four things: a definition, a data source, a cadence and a threshold. Without "
            "those it is an opinion with a number attached. Our corpus audit is a real KPI: "
            "the short-answer fraction, a limit of twenty-five percent, checked on every "
            "build, and it fails the build when the data drifts.",
        ),
    ]


BUILDERS = {
    "identity": identity,
    "math": mathematics,
    "physics": physics,
    "science": science,
    "books": books,
    "life": life,
    "symbolic_magic": symbolic_magic,
    "symbolic_history": symbolic_history,
    "symbolic_geometry": symbolic_geometry,
    "geometry": geometry,
    "knowledge": knowledge,
    "numerals": numerals,
    "measurement": measurement,
    "academic": academic,
    "code_basics": code_basics,
    "health_science": health_science,
    "vitruvian_geometry": vitruvian_geometry,
}


def rows_for(facet: str, system_prompt: str) -> list[dict]:
    return [
        {
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": question},
                {"role": "assistant", "content": answer},
            ],
            "facet": facet,
            "provenance": dict(PROVENANCE),
        }
        for question, answer in BUILDERS[facet]()
    ]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--facet",
        action="append",
        choices=sorted(BUILDERS),
        help="Facet to generate. Repeat for several. Defaults to all.",
    )
    parser.add_argument("--system-prompt-file", default="astra/system_prompt.txt")
    parser.add_argument("--out", default="training/data/curriculum-extension.jsonl")
    args = parser.parse_args(argv)

    prompt_path = Path(args.system_prompt_file)
    if not prompt_path.is_absolute():
        prompt_path = ROOT / prompt_path
    system_prompt = prompt_path.read_text(encoding="utf-8").strip()

    facets = args.facet or sorted(BUILDERS)
    rows = []
    for facet in facets:
        rows.extend(rows_for(facet, system_prompt))

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")

    counts = {}
    for row in rows:
        counts[row["facet"]] = counts.get(row["facet"], 0) + 1
    print("%d rows written to %s" % (len(rows), out))
    for facet in sorted(counts):
        print("  %-18s %d" % (facet, counts[facet]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Shared stimulus: one exam.net question made of an information block and subquestions.

In the questions file a stimulus is a group:

    {"question_type": "stimulus", "stimulus_text": "...", "images": {...}, "questions": [ ... ]}

Before the run, each group is expanded into:
  1. an `information_block` holding "Use the following information to answer parts a) to c).",
     then the stimulus between START OF STIMULUS and END OF STIMULUS bars;
  2. its questions, each added as a subquestion of the information block's exam.net question.
     exam.net labels them a), b), c) under one question number, and each keeps its own rubric,
     sample answer and marks.
"""

import html
import string

from ..question_html import BLANK_LINE, question_text_to_html

START_BAR = "START OF STIMULUS"
END_BAR = "END OF STIMULUS"
# A shaded, centred bar, matching the shading of the rubric table headers.
BAR_STYLE = "background-color:#e7e6e6;border:1px solid #9e9e9e;padding:6px;text-align:center;letter-spacing:1px;"

# exam.net labels subquestions a) to z).
MAX_PARTS = len(string.ascii_lowercase)

# Set on each question of a group: it is added as a subquestion of the information block's question.
SUBQUESTION_KEY = "_subquestion"
# Set on a group's information block: the app notes which exam.net question it creates.
GROUP_START_KEY = "_starts_group"

STIMULUS_TYPES = {"stimulus", "stimulus_group", "shared_stimulus"}
INFORMATION_BLOCK_TYPES = {"information_block", "information", "info_block"}


def part_label(index):
    return f"{string.ascii_lowercase[index]})"


def stimulus_heading(part_count):
    """'Use the following information to answer parts a) to c).', as on HSC papers."""
    if part_count == 1:
        parts = f"part {part_label(0)}"
    elif part_count == 2:
        parts = f"parts {part_label(0)} and {part_label(1)}"
    else:
        parts = f"parts {part_label(0)} to {part_label(part_count - 1)}"
    return f"Use the following information to answer {parts}."


def validate_stimulus_fields(question, idx_label, is_non_empty_string):
    """Errors for the stimulus itself. Its questions are validated one by one by the caller."""
    errors = []
    if not is_non_empty_string(question.get("stimulus_text")):
        errors.append(f"{idx_label}: stimulus requires non-empty 'stimulus_text'.")
    sub_questions = question.get("questions")
    if not isinstance(sub_questions, list) or not sub_questions:
        errors.append(f"{idx_label}: stimulus requires 'questions', a non-empty array of the questions that use it.")
    elif len(sub_questions) > MAX_PARTS:
        errors.append(f"{idx_label}: a stimulus can have at most {MAX_PARTS} questions (parts a to z).")
    if "mark" in question:
        errors.append(f"{idx_label}: a stimulus has no marks. Put 'mark' on each of its questions.")
    return errors


def stimulus_image_part(question):
    """The stimulus as a plain question (text and images only), for image validation."""
    part = {"question_text": question.get("stimulus_text", "")}
    if "images" in question:
        part["images"] = question["images"]
    return part


def validate_information_block(question, idx_label, is_non_empty_string):
    if not is_non_empty_string(question.get("question_text", question.get("question"))):
        return [f"{idx_label}: information_block requires non-empty 'question_text'."]
    return []


def _bar_html(text):
    return f'<div style="{BAR_STYLE}"><strong>{html.escape(text)}</strong></div>'


def stimulus_block(question):
    """The information block that starts a group: instruction line, then the stimulus between bars."""
    heading = stimulus_heading(len(question["questions"]))
    stimulus = question["stimulus_text"].strip()
    block = {
        "question_type": "information_block",
        GROUP_START_KEY: True,
        # Plain-text version: used to check the HTML went in, and as the fallback.
        "question_text": f"{heading}\n\n{START_BAR}\n\n{stimulus}\n\n{END_BAR}",
        "question_html": (
            f"<div><strong>{html.escape(heading)}</strong></div>"
            + BLANK_LINE
            + _bar_html(START_BAR)
            + BLANK_LINE
            + question_text_to_html(stimulus)
            + BLANK_LINE
            + _bar_html(END_BAR)
            # Space between the END bar and part a), which exam.net puts straight underneath.
            + BLANK_LINE
        ),
    }
    if question.get("question_id"):
        block["question_id"] = question["question_id"]
    if question.get("images"):
        block["images"] = question["images"]
    return block


def expand_stimulus_groups(questions, is_stimulus):
    """Flat run order: each stimulus group becomes its information block followed by its
    questions, marked to go in as subquestions."""
    expanded = []
    for question in questions:
        if not is_stimulus(question):
            expanded.append(question)
            continue
        expanded.append(stimulus_block(question))
        for sub_question in question["questions"]:
            sub_question = dict(sub_question)
            sub_question[SUBQUESTION_KEY] = True
            expanded.append(sub_question)
    return expanded


def _click_information_block_type(automator):
    selectors = [
        '[data-testid="select-informationBlock"]',
        'button:has-text("Information block")',
    ]
    last_error = None
    for selector in selectors:
        try:
            target = automator.page.locator(f"{selector}:visible").first
            target.wait_for(state="visible", timeout=5000)
            target.scroll_into_view_if_needed()
            target.click(timeout=5000)
            automator.logger.debug("Selected information block using '%s'.", selector)
            return
        except Exception as e:
            last_error = e
    raise RuntimeError(f"Could not select the 'Information block' question type. Last error: {last_error}")


def process_information_block(automator, question, normalized_type):
    _ = normalized_type
    starts_group = bool(question.get(GROUP_START_KEY))
    ids_before = None
    if starts_group:
        # Forget the previous group first: if this block fails, its parts must not join that group.
        automator.group_question_id = None
        ids_before = automator.sub_question_ids()
    automator.click_create_question()
    _click_information_block_type(automator)
    automator.page.wait_for_selector('[data-testid="question-formulation-input"]', timeout=30000)
    automator.fill_question_text(
        question.get("question_text", question.get("question")), question_html=question.get("question_html")
    )
    automator.save_question()
    if starts_group:
        automator.remember_group_question(ids_before)

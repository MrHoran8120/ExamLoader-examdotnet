import json
import os
import shutil
import tempfile
import unittest
from unittest.mock import Mock

from examnet.ai_instructions import build_ai_instructions
from examnet.automator import ExamNetAutomator
from examnet.cli import build_question_schema
from examnet.handlers.stimulus import (
    END_BAR,
    GROUP_START_KEY,
    START_BAR,
    SUBQUESTION_KEY,
    stimulus_heading,
)

PNG = b"\x89PNG\r\n\x1a\n" + b"\0" * 32


def mc(text):
    return {"question_type": "multiple_choice", "question": text, "options": ["A", "B"], "answer": "A"}


def long_answer(text, points=2):
    return {"question_type": "long_answer", "question_text": text, "mark": {"points": points}}


def stimulus(questions, text="A case study.", **extra):
    group = {"question_type": "stimulus", "question_id": "S1", "stimulus_text": text, "questions": questions}
    group.update(extra)
    return group


class StimulusHeadingTests(unittest.TestCase):
    def test_heading_names_the_parts(self):
        self.assertEqual(stimulus_heading(1), "Use the following information to answer part a).")
        self.assertEqual(stimulus_heading(2), "Use the following information to answer parts a) and b).")
        self.assertEqual(stimulus_heading(4), "Use the following information to answer parts a) to d).")


class StimulusExpansionTests(unittest.TestCase):
    def setUp(self):
        self.automator = ExamNetAutomator(interactive=False)

    def test_group_becomes_information_block_then_subquestions(self):
        other = mc("Standalone")
        expanded = self.automator.expand_stimulus_groups(
            [stimulus([long_answer("Part one"), mc("Part two")]), other]
        )

        self.assertEqual(len(expanded), 4)
        block = expanded[0]
        self.assertEqual(block["question_type"], "information_block")
        self.assertTrue(block[GROUP_START_KEY])
        self.assertEqual(
            block["question_text"],
            f"Use the following information to answer parts a) and b).\n\n{START_BAR}\n\nA case study.\n\n{END_BAR}",
        )
        html = block["question_html"]
        self.assertLess(html.index("answer parts a) and b)"), html.index(START_BAR))
        self.assertLess(html.index(START_BAR), html.index("A case study."))
        self.assertLess(html.index("A case study."), html.index(END_BAR))

        # Questions keep their own text and marks, and are flagged as subquestions.
        self.assertEqual(expanded[1]["question_text"], "Part one")
        self.assertEqual(expanded[1]["mark"], {"points": 2})
        self.assertTrue(expanded[1][SUBQUESTION_KEY])
        self.assertEqual(expanded[2]["question"], "Part two")
        self.assertTrue(expanded[2][SUBQUESTION_KEY])
        # Questions outside a stimulus are unchanged.
        self.assertIs(expanded[3], other)

    def test_stimulus_images_go_on_the_information_block(self):
        images = {"plan": {"file": "images/plan.png"}}
        expanded = self.automator.expand_stimulus_groups(
            [stimulus([mc("Q")], text="See below.\n[[image:plan]]", images=images)]
        )
        self.assertEqual(expanded[0]["images"], images)
        self.assertIn("[[image:plan]]", expanded[0]["question_html"])

    def test_expansion_does_not_change_the_loaded_questions(self):
        part = mc("Q")
        self.automator.expand_stimulus_groups([stimulus([part])])
        self.assertNotIn(SUBQUESTION_KEY, part)

    def test_type_is_inferred_from_stimulus_text(self):
        group = stimulus([mc("Q")])
        del group["question_type"]
        self.assertTrue(self.automator.is_stimulus(group))


class StimulusValidationTests(unittest.TestCase):
    def setUp(self):
        self.base = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.base, "images"))
        with open(os.path.join(self.base, "images", "plan.png"), "wb") as f:
            f.write(PNG)
        self.automator = ExamNetAutomator(json_file=os.path.join(self.base, "questions.json"), interactive=False)

    def tearDown(self):
        shutil.rmtree(self.base, ignore_errors=True)

    def errors(self, question):
        return self.automator.validate_question(question, 3)

    def test_valid_group_with_image(self):
        group = stimulus(
            [long_answer("Part one"), mc("Part two")],
            text="See below.\n[[image:plan]]",
            images={"plan": {"file": "images/plan.png"}},
        )
        self.assertEqual(self.errors(group), [])

    def test_group_needs_text_questions_and_no_marks(self):
        errors = self.errors(stimulus([], text=" ", mark={"points": 3}))
        self.assertEqual(len(errors), 3)
        self.assertIn("stimulus requires non-empty 'stimulus_text'", errors[0])
        self.assertIn("'questions'", errors[1])
        self.assertIn("has no marks", errors[2])

    def test_at_most_26_parts(self):
        errors = self.errors(stimulus([mc(f"Q{i}") for i in range(27)]))
        self.assertEqual(len(errors), 1)
        self.assertIn("at most 26", errors[0])

    def test_errors_in_a_question_name_the_stimulus_and_part(self):
        bad = {"question_type": "multiple_choice", "question": "Q", "options": ["A", "B"], "answer": "C"}
        errors = self.errors(stimulus([mc("Fine"), bad]))
        self.assertTrue(errors)
        self.assertTrue(all(e.startswith("Question 3, stimulus question 2:") for e in errors), errors)

    def test_no_stimulus_or_information_block_inside_a_stimulus(self):
        nested = stimulus([mc("Inner")])
        block = {"question_type": "information_block", "question_text": "Note"}
        errors = self.errors(stimulus([nested, block]))
        self.assertEqual(len(errors), 2)
        self.assertIn("cannot contain another stimulus", errors[0])
        self.assertIn("cannot go inside a stimulus", errors[1])

    def test_stimulus_image_markers_are_checked(self):
        errors = self.errors(stimulus([mc("Q")], text="See [[image:missing]]"))
        self.assertEqual(len(errors), 1)
        self.assertIn("Question 3 (stimulus)", errors[0])
        self.assertIn("missing", errors[0])


class StimulusRunTests(unittest.TestCase):
    def test_run_adds_the_parts_as_subquestions_in_order(self):
        automator = ExamNetAutomator(interactive=False, bypass_json_precheck=True)
        questions = [stimulus([long_answer("Part one"), mc("Part two")]), mc("After")]
        seen = []

        def process(question, idx=None):
            seen.append((idx, question["question_type"], bool(question.get(SUBQUESTION_KEY))))

        automator.load_questions = Mock(return_value=questions)
        automator.setup_browser = Mock()
        automator.count_existing_questions = Mock(side_effect=[0, 2])
        automator.process_question = Mock(side_effect=process)
        automator.logger = Mock()

        automator.run()

        self.assertEqual(
            seen,
            [
                (1, "information_block", False),
                (2, "long_answer", True),
                (3, "multiple_choice", True),
                (4, "multiple_choice", False),
            ],
        )

    def test_subquestion_flag_routes_create_to_the_subquestion_button(self):
        automator = ExamNetAutomator(interactive=False)
        automator.click_add_subquestion = Mock()
        automator.select_exam_editor_page = Mock(side_effect=AssertionError("should not create a new question"))

        automator.next_as_subquestion = True
        automator.click_create_question()

        automator.click_add_subquestion.assert_called_once()

    def test_subquestion_without_its_information_block_fails_clearly(self):
        automator = ExamNetAutomator(interactive=False)
        automator.select_exam_editor_page = Mock()
        automator.is_question_editor_open = Mock(return_value=False)
        with self.assertRaisesRegex(RuntimeError, "start from the stimulus"):
            automator.click_add_subquestion()

    def test_remember_group_question_finds_the_new_question(self):
        automator = ExamNetAutomator(interactive=False)
        automator.logger = Mock()
        automator.sub_question_ids = Mock(return_value={"100_1", "200_5"})
        automator.remember_group_question({"100_1"})
        self.assertEqual(automator.group_question_id, "200")

        automator.sub_question_ids = Mock(return_value={"100_1"})
        with self.assertRaisesRegex(RuntimeError, "Could not tell"):
            automator.remember_group_question({"100_1"})


class StimulusInstructionsTests(unittest.TestCase):
    def test_schema_example_stimulus_validates(self):
        group = next(q for q in build_question_schema() if q["question_type"] == "stimulus")
        automator = ExamNetAutomator(interactive=False)
        self.assertEqual(automator.validate_question(group, 1), [])

    def test_instructions_describe_stimulus(self):
        text = build_ai_instructions()
        self.assertIn("`stimulus`", text)
        self.assertIn("stimulus_text", text)
        start = text.index("## Example") + len("## Example")
        example = json.loads(text[start : text.index("(In the example")])
        self.assertTrue(any(q["question_type"] == "stimulus" for q in example["questions"]))


if __name__ == "__main__":
    unittest.main()

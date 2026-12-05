import unittest.mock
from unittest.mock import Mock
import unittest

from examnet.automator import ExamNetAutomator


class AutomatorRunOrderTests(unittest.TestCase):
    def test_run_processes_questions_in_json_order(self):
        # load_questions is mocked below, so skip the precheck that reads the JSON file from disk.
        automator = ExamNetAutomator(interactive=False, bypass_json_precheck=True)
        questions = [
            {"question_type": "multiple_choice", "question": "Question 1", "options": ["A", "B"], "answer": "A"},
            {"question_type": "multiple_choice", "question": "Question 2", "options": ["A", "B"], "answer": "A"},
            {"question_type": "multiple_choice", "question": "Question 3", "options": ["A", "B"], "answer": "A"},
        ]
        seen = []

        automator.load_questions = Mock(return_value=questions)
        automator.validate_questions = Mock()
        automator.setup_browser = Mock()
        automator.count_existing_questions = Mock(side_effect=[0, 3])
        automator.process_question = Mock(side_effect=lambda question, idx=None: seen.append((idx, question["question"])))
        automator.logger = Mock()

        automator.run()

        self.assertEqual(
            seen,
            [
                (1, "Question 1"),
                (2, "Question 2"),
                (3, "Question 3"),
            ],
        )


class AutomatorReadinessTests(unittest.TestCase):
    def test_not_ready_while_student_preview_is_open(self):
        automator = ExamNetAutomator(interactive=False)
        automator.page = Mock(url="https://exam.net/admin/exam-creator/new#preview-exam")
        self.assertFalse(automator.is_question_creation_ready())
        automator.page.locator.assert_not_called()

    def test_setup_never_navigates_away_from_an_exam_net_page(self):
        automator = ExamNetAutomator(interactive=False)
        page = Mock(url="https://exam.net/admin/exam-creator/new")
        automator.select_exam_editor_page = Mock()
        automator.context = Mock(pages=[page])
        automator.page = page
        automator.is_question_creation_ready = Mock(return_value=False)
        with unittest.mock.patch("examnet.automator.sync_playwright"):
            with self.assertRaisesRegex(RuntimeError, "not ready"):
                automator.setup_browser()
        page.goto.assert_not_called()


if __name__ == "__main__":
    unittest.main()

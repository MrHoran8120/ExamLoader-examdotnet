# ExamLoader for Exam.net

ExamLoader saves teachers from typing exam questions into [Exam.net](https://exam.net) one at a time. Write or
generate your questions as a JSON file (for example with ChatGPT), log in to Exam.net, and ExamLoader creates them
in your exam for you: multiple choice, list match, fill the gaps, long answer and Python program questions.
It is part of the ExamLoader family of tools for teachers (see also ExamLoader for Gradeo).

> ExamLoader is an independent tool and is not affiliated with, or endorsed by, Exam.net.

## For teachers: download and install (Windows)

1. Download `ExamLoader-examdotnet-setup-<version>.exe` from the
   [latest release](https://github.com/MrHoran8120/ExamLoader-examdotnet/releases/latest).
2. Run it. Windows may say **"Windows protected your PC"** because ExamLoader is a free tool without a paid
   publisher certificate. Click **More info**, then **Run anyway**.
3. ExamLoader installs for your Windows account only (no administrator password needed) and adds a Start menu
   shortcut.

You need **Google Chrome** or **Microsoft Edge**. Install ExamLoader on your own computer; school-managed computers
may block it.

## For teachers: download and install (Mac)

1. Download `ExamLoader-examdotnet-mac-<version>.dmg` from the
   [latest release](https://github.com/MrHoran8120/ExamLoader-examdotnet/releases/latest). It runs on Apple Silicon
   Macs (M1 or newer) with macOS 11 or later.
2. Open the `.dmg` and drag **ExamLoader** into **Applications**.
3. The first time you open it, macOS says it can't check the app for malicious software, because ExamLoader is a free
   tool without a paid Apple developer certificate. Click **Done**, then open **System Settings > Privacy & Security**,
   scroll down and click **Open Anyway** next to ExamLoader.

You need **Google Chrome** or **Microsoft Edge** in your Applications folder.

### Using it

1. Start **ExamLoader for Exam.net**. A browser window opens on Exam.net: log in and open the exam you want to add
   questions to. (This is a separate browser window from your usual one, so you only need to log in the first time.)
   For a new exam, choose **Use question types** first, so the **Create question** button shows.
2. In ExamLoader, choose your questions file (**Browse...**: a `.json` file, or a `.zip` exam package with
   images) or copy the JSON from your AI chat and click **Paste from clipboard**. Click **Copy AI instructions**
   and paste them into a Claude Project's instructions (or the start of a chat): the AI then knows exactly what
   to hand back, including images. See [Images](#images).
3. Click **Validate** to check the questions, then **Start**. Watch the log; click
   **Stop after current question** if you need to stop.

Questions that share a stimulus (a case study, diagram or data) go into Exam.net as one question with parts
a), b), c), each with its own marks, rubric and sample answer. The AI instructions ask for this automatically.

Try it on a practice exam first. ExamLoader tells you when a newer version is available: Exam.net occasionally
changes its pages, and updates fix that. Something not working? [Report a problem](https://github.com/MrHoran8120/ExamLoader-examdotnet/issues/new/choose).

---

*The rest of this readme is for developers: running from source, the JSON format, building and releasing.*

## Overview

* **Launch/Connect to the browser**: Opens Chrome in CDP mode (port 9222), falling back to Microsoft Edge if Chrome
  isn't installed, or connects to an existing session.
* **Read & Validate JSON**: Loads one JSON file that can contain multiple-choice, list-match, and long-answer payloads.
  Invalid payloads fail fast before browser automation starts, with per-question field errors.
* **Automate Question Creation**: Navigates the exam.net UI and creates each question based on `question_type`.
* **Logging and Error Handling**: Uses structured log levels (`DEBUG`, `INFO`, `WARNING`, `ERROR`) and raises runtime errors for blocking failures.

## Prerequisites

* **Python 3.8+**
* **Google Chrome** or **Microsoft Edge** installed on your system. ExamLoader drives your installed browser, so
  Playwright's own browser downloads (`playwright install`) are not needed.

## Installation

1. **Clone or Download** this repository.
2. **Install dependencies** (the Windows launchers do this for you in `.venv`):

   ```bash
   pip install -r requirements.txt
   ```
3. **Ensure** no other process is using port `9222` (or pass a different value with `--browser-url`).

## Where files are saved

ExamLoader writes everything to a per-user folder, never next to the code:

* Windows: `%LOCALAPPDATA%\ExamLoader\` (macOS: `~/Library/Application Support/ExamLoader/`)
  * `logs\`: one log file per run (the GUI's **Open logs folder** button opens it)
  * `diagnostics\`: screenshots and page HTML saved when a step fails
  * `failed_questions.json`: the questions from the last run that failed, ready to re-run
  * `clipboard_questions.json`: the last JSON pasted into the GUI
  * `browser-profile-chrome\` / `browser-profile-edge\`: the separate browser profile ExamLoader opens, so you stay
    logged in to Exam.net between runs without touching your normal browser profile

## Usage

### Quick Start (Windows, no manual venv activation)

Use the launcher script from the project root:

```powershell
.\launch_examdotnet.ps1
```

Or from `cmd` / double-click:

```bat
launch_examdotnet.bat
```

The launcher will automatically:

* create `.venv` if missing
* install/update dependencies from `requirements.txt`
* skip Playwright browser downloads in the launcher
* run `python -m examnet`

### GUI (Windows)

Double-click `launch_examdotnet_gui.bat` (or run `.\launch_examdotnet.ps1 -Gui`, or `python -m examnet.gui`).

The window lets you pick the questions JSON file (or **Paste from clipboard**, e.g. straight from a ChatGPT reply,
which is saved to `clipboard_questions.json` in the ExamLoader folder), **Validate** it without opening a browser, set the run options,
**Start** the run and watch progress and the log. Login and confirmation prompts appear as dialog boxes instead of
"Press ENTER" terminal prompts. **Stop after current question** ends a run cleanly between questions.
The command-line interface below is unchanged.

Project code is organized as a package in `examnet/`, with one handler file per question type:

* `examnet/handlers/multiple_choice.py`
* `examnet/handlers/list_match.py`
* `examnet/handlers/long_answer.py`
* `examnet/handlers/fill_gaps.py`

`examnet/automator.py` handles shared orchestration/dispatch, and `python -m examnet` is the CLI entrypoint.

Pass any app arguments through the launcher, for example:

```powershell
.\launch_examdotnet.ps1 --log-level DEBUG --json-file questions.json
```

1. **Prepare your JSON** file (default: `questions.json`) in the project root.
2. **Run** the automation (interactive mode, default):

   ```bash
   python -m examnet
   ```
3. **Login Prompt**: If the current page is not already ready, log in to Exam.net and open the desired exam, then press **ENTER**.
4. **Automation**: The script processes each question in your JSON and creates it on exam.net.

### CLI Options

```bash
python -m examnet [--json-file PATH] [--browser-url URL] [--non-interactive] [--log-level LEVEL]
```

* `--json-file PATH`: Path to the questions JSON file (default: `questions.json`).
* `--browser-url URL`: Chrome CDP URL (default: `http://127.0.0.1:9222`).
* `--json-file` also accepts a `.zip` exam package (see [Images](#images)).
* `--print-schema`: Print a valid JSON array example for supported question types, copy it to the clipboard when possible, and exit.
* `--print-ai-instructions`: Print the instructions for an AI (the GUI's **Copy AI instructions**), copy them to the clipboard when possible, and exit.
* `--non-interactive`: Disables prompts. The run fails fast if login/setup is still required.
* `--log-level LEVEL`: One of `DEBUG`, `INFO`, `WARNING`, `ERROR` (default: `INFO`).

### Example Commands

Interactive with debug logs:

```bash
python -m examnet --log-level DEBUG
```

Non-interactive with custom JSON:

```bash
python -m examnet --json-file questions.json --non-interactive
```

Print the expected schema as a valid JSON template:

```bash
python -m examnet --print-schema
```

Validation-only pre-flight (no browser automation):

```bash
python -c "from examnet import ExamNetAutomator; a=ExamNetAutomator(json_file='questions.json', interactive=False); q=a.load_questions(); a.validate_questions(q); print('Validation OK:', len(q))"
```

## JSON File Format

The JSON should be an array of question objects, or an object containing a `questions` array. The AI
instructions ask for `{"format": "examloader/1", "questions": [...]}`; a different `format` only logs a warning.

Supported question types:

* `multiple_choice`:
  * `question` (string)
  * `options` (array of strings)
  * `answer` (single correct option) or `answers` (multiple correct options)
* `list_match`:
  * `question_text` (string)
  * `pairs` (array of `{ "left": "...", "right": "..." }`)
  * always 1 mark per correct match (exam.net scores each pair separately), so `mark.points` is ignored
* `fill_gaps`:
  * `question_text` (string)
  * `gaps` (array of strings or objects with `answer` / `answers`)
  * optional `word_bank_extras` (array of incorrect words) and/or `word_bank_enabled: true`:
    exam.net has no built-in word bank, so a line such as `Word bank: CPU | GPU | RAM | ROM`
    (correct answers plus extras, sorted alphabetically) is printed above the question text
  * optional `mark.points`
* `long_answer`:
  * `question_text` (string)
  * optional `answer_options.sample_answer`
  * optional `answer_options.rubric`: plain text, or a banded rubric (`"format": "banded"`) that is laid
    out like an HSC marking guideline: a Criteria | Marks table with bullet points, highest band first.
    Put `"OR"` as a criterion to split a band into two alternatives
  * optional `mark.points`
* `python_program` (a free-text question students answer in exam.net's programming tool):
  * same fields as `long_answer`, without `suggested_word_count` (it is ignored if present)
  * the reminder "STUDENTS MUST OPEN THE PROGRAMMING TOOL ON THE LEFT OF THE SCREEN TO COMPLETE THIS QUESTION"
    is appended to the question text automatically
* `stimulus` (shared material for several questions, see [Stimulus](#stimulus)):
  * `stimulus_text` (string), optional `images`
  * `questions`: array of 1-26 questions of the types above, each with its own marks, rubric and sample answer
  * no `mark` of its own

If `question_type` is omitted, the script infers it:

* with `options` + `answer`/`answers` -> multiple-choice
* with `gaps` -> fill-gaps
* with `pairs`/`matches`/`list_match_pairs` -> list-match
* with `stimulus_text` -> stimulus
* otherwise -> long-answer

### Example

```json
[
  {
    "question_type": "multiple_choice",
    "question": "How do you start a formula in Excel?",
    "options": [
      "With a colon (:)",
      "With an equal sign (=)",
      "With a question mark (?)",
      "With an exclamation mark (!)"
    ],
    "answer": "With an equal sign (=)"
  },
  {
    "question_type": "multiple_choice",
    "question": "Select all harmonious colour schemes:",
    "options": [
      "Complementary",
      "Analogous",
      "Triadic",
      "Clashing"
    ],
    "answers": [
      "Complementary",
      "Analogous",
      "Triadic"
    ]
  },
  {
    "question_type": "list_match",
    "question_text": "Match each programming term to its definition.",
    "pairs": [
      { "left": "Variable", "right": "A named storage location for data" },
      { "left": "Loop", "right": "A structure that repeats code" }
    ],
    "mark": { "points": 1 }
  },
  {
    "question_type": "fill_gaps",
    "question_text": "Complete: Batman protects ____ City.",
    "gaps": [
      { "answer": "Gotham" }
    ],
    "mark": { "points": 1 }
  },
  {
    "question_type": "long_answer",
    "question_text": "Explain how UX principles improve interactive systems.",
    "answer_options": {
      "rubric": {
        "format": "banded",
        "bands": [
          {
            "marks": 5,
            "criteria": ["Accurate principles", "Clear explanation", "Relevant examples"]
          }
        ]
      },
      "sample_answer": "Good UX improves usability, accessibility, and task completion."
    },
    "mark": { "points": 5 }
  },
  {
    "question_type": "python_program",
    "question_text": "Write a Python program that asks for 5 numbers and prints their average.",
    "answer_options": {
      "sample_answer": "total = 0
for i in range(5):
    total += float(input('Number: '))
print(total / 5)"
    },
    "mark": { "points": 4 }
  }
]
```

### Stimulus

A stimulus is material (a scenario, data, code or an image) that several questions use. Instead of one
exam.net question with parts (a), (b), (c) sharing a single rubric, each question keeps its own marks,
rubric and sample answer:

```json
{
  "question_type": "stimulus",
  "stimulus_text": "A school's parent portal uses the password reset process shown below.\n[[image:reset]]",
  "images": { "reset": { "file": "images/reset.png", "alt": "Password reset flowchart" } },
  "questions": [
    { "question_type": "long_answer", "question_text": "Identify TWO flaws in this process.", "mark": { "points": 2 } },
    { "question_type": "long_answer", "question_text": "Describe a redesign that fixes both flaws you identified in part a).", "mark": { "points": 2 } }
  ]
}
```

In exam.net this becomes one numbered question:

1. an **information block** with "Use the following information to answer parts a) and b)." ("part a)",
   "parts a) and b)", or "parts a) to c)" and so on), then the stimulus between shaded **START OF STIMULUS** and **END OF STIMULUS** bars;
2. each question added with the information block's **Subquestion** button, which exam.net labels a), b), c).

Moving or deleting the question in exam.net moves or deletes all its parts. The handler is
`examnet/handlers/stimulus.py`. The app records which exam.net question the information block created
(`remember_group_question`) and adds each part to that question (`click_add_subquestion`).

`--start-index` counts items in run order: a stimulus is its information block followed by one item per
question. A run can't resume in the middle of a stimulus, since its parts must be added to the information
block created in the same run.

### Images

Any question type can have images in its question text (a stimulus has them in `stimulus_text`) (not in options, pairs, gaps or answers). Put a
marker on its own line where each image goes and list the files in `images`:

```json
{
  "question_type": "multiple_choice",
  "question": "Look at the spreadsheet below.
[[image:canteen]]
Which formula belongs in cell D4?",
  "images": {
    "canteen": { "file": "images/canteen.png", "alt": "Spreadsheet of canteen prices", "width": 500 }
  },
  "options": ["=B4*C4*B1", "=B4+C4"],
  "answer": "=B4*C4*B1"
}
```

* `file` (required): path relative to `questions.json`, inside its folder (e.g. `images/canteen.png`).
  Types: png, jpg/jpeg, gif, webp, svg; up to 10 MB each.
* `alt` (optional): description saved on the image for screen readers.
* `width` (optional): display width in pixels, 50-1200. Exam.net's default is 300.
* Names use lowercase letters, numbers, `-` and `_`. Every marker needs an entry, every entry needs a
  marker, and each marker is used once. Validation checks all of this, and that every file exists, before
  the browser is touched.

Images are uploaded through the question editor's own **Insert Image** button after the text is filled in,
so Exam.net stores them exactly as if the teacher had uploaded them (`examnet/images.py`).

An **exam package** is a `.zip` with `questions.json` at the top (or inside one folder) and the images
beside it, usually in `images/`. ExamLoader unpacks it to a temporary folder for the run and deletes it
afterwards. A plain `questions.json` with an `images/` folder next to it works the same way. Note that
`failed_questions.json` from a package run refers to images that are no longer there: re-run failed
questions from the original package with `--start-index` instead.

## Troubleshooting

* **Port Conflicts**: Ensure no other Chrome or Edge instance uses `--remote-debugging-port=9222`.
* **Browser Not Found**: ExamLoader looks for Chrome (machine-wide or per-user install), then Edge. Install Chrome
  if neither is found.
* **Selector Mismatches**: If elements are not found, inspect the exam.net UI and update selectors in:
  * `examnet/handlers/multiple_choice.py` (multiple choice)
  * `examnet/handlers/fill_gaps.py` (fill gaps)
  * `examnet/long_answer_probe.py` (long answer and list match controls)
  * `examnet/handlers/stimulus.py` and `click_add_subquestion` in `examnet/automator.py` (stimulus)
* **Non-Interactive Failures**: If `--non-interactive` fails with setup/login readiness errors, run once in interactive mode first.
* **"Browser is not ready"**: the app needs a **Create question** button (or an open question-type chooser) on
  the exam page. On a new exam, choose **Use question types** first. The app never navigates away from an
  exam.net page; it only opens exam.net when the tab is on another site.

## Adding Question Types

To add a new `question_type`:

1. Create a handler module, for example `examnet/handlers/true_false.py`.
2. Add:
   * `validate_<type>(question, idx_label, is_non_empty_string, validate_points)`
   * `process_<type>_question(automator, payload, normalized_type)`
3. Export the new type set/functions in `examnet/handlers/__init__.py`.
4. Wire dispatch in `examnet/automator.py`:
   * `validate_question` -> call your new validator
   * `process_question` -> call your new processor
5. Add one sample item to `questions.json` and run the validation-only command first.

## Tests

```bash
python -m unittest test_cli test_automator test_browser test_updates test_images test_stimulus
```

## Building the Windows app

```powershell
.\build.ps1
```

This installs the build tools from `requirements-build.txt` into `.venv`, runs the unit tests and builds
`dist\ExamLoader\ExamLoader.exe` with PyInstaller (`packaging\ExamLoader.spec`). The build bundles Playwright's
driver but no browsers. Test the exe from a different folder before releasing it.

`.\build.ps1 -Installer` also builds the per-user installer `dist\ExamLoader-examdotnet-setup-<version>.exe` from
`packaging\ExamLoader.iss`. This needs [Inno Setup 6](https://jrsoftware.org/isinfo.php)
(`winget install JRSoftware.InnoSetup`). Never change the `AppId` in the script: Windows uses it to recognise upgrades.

The app checks GitHub's latest (non-pre-release) release when it starts and offers the download page if it is newer.

## Building the Mac app

```bash
./build_mac.sh
```

This builds `dist/ExamLoader.app` and `dist/ExamLoader-examdotnet-mac-<version>.dmg` from the same
`packaging/ExamLoader.spec`. Use Python 3.10+ with Tk 8.6 or newer (for example `uv python install 3.12`): Apple's
built-in Python 3.9 ships Tk 8.5, which draws blank windows on recent macOS. If `uv` is installed the script creates
`.venv` with it. The app is unsigned and built for the Mac's own architecture (arm64 on Apple Silicon).

## Releasing

The version lives in one place: `__version__` in `examnet/__init__.py`. The window title, About window, log files,
the exe's file properties and the installer all read it from there. See `CHANGELOG.md` for what each part of the
version number means.

1. Fix or add the feature, then do a full live run against Exam.net (use "DUMMY ... delete me" questions).
2. Update `examnet/__init__.py`: bump `__version__`, and set `LAST_VERIFIED` to the date of that live run.
3. Add a `CHANGELOG.md` entry written for teachers ("Fixes list-match questions after Exam.net's October update").
4. Run `.\build.ps1 -Installer`, then install `dist\ExamLoader-examdotnet-setup-<version>.exe` and test it.
   On a Mac, run `./build_mac.sh` and test the `.dmg`.
5. Commit, tag and push: `git tag v1.0.1` then `git push --follow-tags`.
6. Publish a GitHub Release for the tag with the Windows installer and Mac `.dmg` attached and the changelog entry
   as its notes.

## License

MIT. See [LICENSE](LICENSE).

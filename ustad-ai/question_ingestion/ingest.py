from pathlib import Path
import json
import os
import time
import random
import re
from datetime import datetime, timezone

from dotenv import load_dotenv
from google import genai

from schema import IngestedQuestion


# ============================================================
# Paths
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

INPUT_DIR = BASE_DIR / "input"
OUTPUT_DIR = BASE_DIR / "output"
REVIEW_DIR = BASE_DIR / "review"

REVIEW_FILE = REVIEW_DIR / "rejected_questions.json"
FAILED_BATCHES_FILE = REVIEW_DIR / "failed_batches.json"
MANIFEST_FILE = REVIEW_DIR / "ingestion_manifest.json"
CHECKPOINT_FILE = REVIEW_DIR / "ingestion_checkpoint.json"
USAGE_FILE = REVIEW_DIR / "api_usage.json"


# ============================================================
# Configuration
# ============================================================

BATCH_SIZE = 50

MAX_RETRIES = 3

INITIAL_RETRY_DELAY = 5

MAX_RETRY_DELAY = 120

MAX_CONSECUTIVE_FAILED_BATCHES = 3

# Safety limit for this local execution.
# This is NOT Google's quota.
#
# Each successful extraction attempt = 1 API request.
# Retries can consume additional requests.
#
# Set to None for no local limit.
MAX_API_REQUESTS = 100

SUPPORTED_EXTENSIONS = {
    ".txt",
    ".pdf",
    ".docx",
}


# ============================================================
# Gemini Configuration
# ============================================================

GEMINI_MODEL = "gemini-3.5-flash-lite"


# ============================================================
# Environment
# ============================================================

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")


# ============================================================
# Initialize client
# ============================================================

gemini_client = None


if GEMINI_API_KEY:

    gemini_client = genai.Client(
        api_key=GEMINI_API_KEY
    )


if gemini_client is None:

    raise RuntimeError(
        "GEMINI_API_KEY was not found.\n"
        "Add GEMINI_API_KEY to your .env file."
    )


# ============================================================
# Runtime API usage tracking
# ============================================================

API_REQUEST_COUNT = 0
API_REQUEST_LOG = []


def record_api_request(
    operation,
    file_name=None,
    batch_start=None,
    batch_end=None,
):

    global API_REQUEST_COUNT

    API_REQUEST_COUNT += 1

    entry = {
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),

        "request_number": API_REQUEST_COUNT,

        "operation": operation,

        "model": GEMINI_MODEL,

        "file": file_name,

        "batch_start": batch_start,

        "batch_end": batch_end,
    }

    API_REQUEST_LOG.append(entry)

    print(
        f"  Gemini API request #{API_REQUEST_COUNT}"
    )

    if (
        MAX_API_REQUESTS is not None
        and API_REQUEST_COUNT > MAX_API_REQUESTS
    ):

        raise RuntimeError(
            f"Local API safety limit reached: "
            f"{MAX_API_REQUESTS} requests."
        )


def save_usage_log():

    with open(
        USAGE_FILE,
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            {
                "model": GEMINI_MODEL,
                "total_api_requests": API_REQUEST_COUNT,
                "requests": API_REQUEST_LOG,
            },
            file,
            ensure_ascii=False,
            indent=2,
        )


# ============================================================
# Prompt
# ============================================================

SYSTEM_PROMPT = """
You are an MCQ extraction and normalization system.

You are given an entire source document.

The document may contain multiple types of material, including:

- short-answer questions
- descriptive questions
- long questions
- explanations
- notes
- headings
- answer keys
- multiple-choice questions

Your job is to identify and extract ONLY the multiple-choice questions
(MCQs) from the document.

IMPORTANT:

The MCQs may NOT begin at the start of the document.

For example, a document may contain:

Short Questions 1-50
followed by
MCQs 1-500

You must understand the document structure and identify the MCQ
section correctly.

Do NOT assume that the first numbered questions in the document
are MCQs.

For EVERY extracted MCQ return:

{
    "question_number": 1,
    "subject": "...",
    "topic": "...",
    "question": "...",
    "option_a": "...",
    "option_b": "...",
    "option_c": "...",
    "option_d": "...",
    "correct_option": 0,
    "difficulty": null,
    "source": "...",
    "explanation": null
}

QUESTION NUMBER:

The question_number is the original MCQ number when the source
provides one.

If the document uses numbering such as:

MCQ 1
MCQ 2
MCQ 3

preserve those numbers.

If the MCQ section has another explicit numbering system,
preserve it.

Do NOT use the numbering of preceding short-answer questions
as the MCQ number.

ANSWER OPTIONS:

Convert the correct answer to:

0 = A
1 = B
2 = C
3 = D

If an answer key exists anywhere in the document, use it.

The answer key may be located:

- immediately after the questions
- at the end of the document
- in another section
- in a compact answer-key format

Use the answer key when available.

If the source does not provide enough information to determine
the correct answer, return null rather than guessing.

CONTENT:

Preserve the original question wording as closely as possible.

Preserve all four answer choices.

Do not invent questions.

Do not combine separate questions.

Do not intentionally create duplicate questions.

Ignore short-answer and descriptive questions.

Only return questions that actually exist in the source.

SUBJECT:

Determine the subject from the source/context when possible.

TOPIC:

Determine the most appropriate topic from the source/context
when possible.

DIFFICULTY:

If difficulty is not explicitly available or reliably inferable
from the source, use null.

EXPLANATION:

If an explanation exists in the source, preserve it.

Otherwise use null.

RANGE:

The user will specify an MCQ number range.

Return ONLY MCQs belonging to that requested MCQ range.

Do not use the number of short questions or other document sections
to determine the range.

has_more_questions must be true when there are additional MCQs
after the requested range.

It must be false only when the requested range reaches the end
of the MCQ section.

Return JSON only.
"""


# ============================================================
# File discovery
# ============================================================

def get_input_files():

    return [
        file
        for file in INPUT_DIR.iterdir()
        if (
            file.is_file()
            and file.suffix.lower()
            in SUPPORTED_EXTENSIONS
        )
    ]


# ============================================================
# JSON cleanup
# ============================================================

def clean_json_response(text):

    text = text.strip()

    if text.startswith("```json"):
        text = text[7:]

    elif text.startswith("```"):
        text = text[3:]

    if text.endswith("```"):
        text = text[:-3]

    return text.strip()


# ============================================================
# Error handling
# ============================================================

def is_retryable_error(error):

    message = str(error).lower()

    retryable_patterns = [
        "429",
        "resource_exhausted",
        "rate limit",
        "quota",
        "500",
        "502",
        "503",
        "504",
        "internal server error",
        "service unavailable",
        "temporarily unavailable",
        "timeout",
        "timed out",
        "connection reset",
        "connection aborted",
        "connection error",
        "invalid json",
        "empty response",
    ]

    return any(
        pattern in message
        for pattern in retryable_patterns
    )


def extract_retry_delay(error):

    message = str(error)

    patterns = [
        r"retry in\s+([0-9]+(?:\.[0-9]+)?)s",
        r"retryDelay.*?([0-9]+)s",
    ]

    for pattern in patterns:

        match = re.search(
            pattern,
            message,
            re.IGNORECASE,
        )

        if match:

            try:

                return float(
                    match.group(1)
                )

            except ValueError:

                pass

    return None


def calculate_backoff(error, attempt):

    suggested_delay = extract_retry_delay(
        error
    )

    if suggested_delay is not None:

        return min(
            suggested_delay,
            MAX_RETRY_DELAY,
        )

    return min(
        INITIAL_RETRY_DELAY
        * (2 ** (attempt - 1))
        + random.uniform(0, 2),
        MAX_RETRY_DELAY,
    )


# ============================================================
# Prompt builder
# ============================================================

def build_extraction_prompt(
    file_path,
    start_question,
    end_question,
):

    return f"""
{SYSTEM_PROMPT}

SOURCE FILE:

{file_path.name}

REQUESTED MCQ RANGE:

MCQs {start_question} through {end_question}

CRITICAL:

The document may contain non-MCQ questions before the MCQ section.

Do NOT treat those questions as MCQs.

Identify the actual MCQ section from the document.

Then extract only MCQs whose MCQ number falls within:

{start_question} through {end_question}

For example:

If requesting MCQs 1-50:

MCQ 1 is allowed.
MCQ 25 is allowed.
MCQ 50 is allowed.
MCQ 51 is NOT allowed.

If the document contains short questions numbered 1-50 before
the MCQs, those short questions are NOT MCQs 1-50.

They must be ignored.

Return:

{{
    "questions": [...],
    "has_more_questions": true
}}

Return JSON only.
"""


# ============================================================
# Gemini upload
# ============================================================

def upload_gemini_file_with_retry(file_path):

    last_error = None

    for attempt in range(
        1,
        MAX_RETRIES + 1,
    ):

        try:

            print(
                f"  Gemini uploading source file "
                f"(attempt {attempt}/{MAX_RETRIES})..."
            )

            uploaded = (
                gemini_client.files.upload(
                    file=str(file_path)
                )
            )

            print(
                "  Gemini file uploaded."
            )

            return uploaded

        except Exception as error:

            last_error = error

            print(
                f"    Gemini upload attempt "
                f"{attempt}/{MAX_RETRIES} failed: "
                f"{error}"
            )

            if not is_retryable_error(error):
                break

            if attempt == MAX_RETRIES:
                break

            delay = calculate_backoff(
                error,
                attempt,
            )

            print(
                f"    Retrying Gemini upload "
                f"in {delay:.1f} seconds..."
            )

            time.sleep(delay)

    raise RuntimeError(
        f"Failed to upload "
        f"{file_path.name} to Gemini: "
        f"{last_error}"
    )


# ============================================================
# Gemini extraction
# ============================================================

def extract_questions_batch_gemini(
    uploaded_file,
    file_path,
    start_question,
    end_question,
):

    prompt = build_extraction_prompt(
        file_path,
        start_question,
        end_question,
    )

    print(
        f"  [Gemini {GEMINI_MODEL}] "
        f"Extracting MCQs "
        f"{start_question}-{end_question}..."
    )

    record_api_request(
        operation="generate_content",
        file_name=file_path.name,
        batch_start=start_question,
        batch_end=end_question,
    )

    response = (
        gemini_client.models.generate_content(
            model=GEMINI_MODEL,
            contents=[
                uploaded_file,
                prompt,
            ],
            config={
                "response_mime_type": "application/json"
            },
        )
    )

    if not response.text:

        raise ValueError(
            "Gemini returned an empty response."
        )

    text = clean_json_response(
        response.text
    )

    try:

        result = json.loads(text)

    except json.JSONDecodeError as error:

        raise ValueError(
            f"Gemini returned invalid JSON: {error}"
        ) from error

    if not isinstance(result, dict):

        raise ValueError(
            "Gemini response is not a JSON object."
        )

    if "questions" not in result:

        raise ValueError(
            "Gemini response is missing "
            "'questions'."
        )

    if not isinstance(
        result["questions"],
        list,
    ):

        raise ValueError(
            "Gemini questions field "
            "is not a list."
        )

    return result


# ============================================================
# Retry wrapper
# ============================================================

def run_with_retry(
    function,
    provider_name,
    start_question,
    end_question,
):

    last_error = None

    for attempt in range(
        1,
        MAX_RETRIES + 1,
    ):

        try:

            return (
                function(),
                attempt,
            )

        except Exception as error:

            last_error = error

            print(
                f"    [{provider_name}] "
                f"Attempt {attempt}/{MAX_RETRIES} failed: "
                f"{error}"
            )

            if not is_retryable_error(error):

                break

            if attempt == MAX_RETRIES:

                break

            delay = calculate_backoff(
                error,
                attempt,
            )

            print(
                f"    [{provider_name}] "
                f"Retrying in "
                f"{delay:.1f} seconds..."
            )

            time.sleep(delay)

    raise RuntimeError(
        f"{provider_name} batch "
        f"{start_question}-{end_question} failed "
        f"after {MAX_RETRIES} attempts: "
        f"{last_error}"
    )


# ============================================================
# Gemini extraction wrapper
# ============================================================

def extract_batch_with_gemini(
    gemini_uploaded_file,
    file_path,
    start_question,
    end_question,
):

    if gemini_uploaded_file is None:

        raise RuntimeError(
            "Gemini uploaded file is unavailable."
        )

    result, attempts = run_with_retry(
        function=lambda:
            extract_questions_batch_gemini(
                gemini_uploaded_file,
                file_path,
                start_question,
                end_question,
            ),
        provider_name="Gemini",
        start_question=start_question,
        end_question=end_question,
    )

    return (
        result,
        "gemini",
        attempts,
        gemini_uploaded_file,
    )


# ============================================================
# Local validation ONLY
# ============================================================

def validate_questions(
    raw_questions,
    source_file,
    batch_start,
    batch_end,
):

    valid_questions = []
    rejected_questions = []

    for index, raw_question in enumerate(
        raw_questions
    ):

        try:

            question = (
                IngestedQuestion.model_validate(
                    raw_question
                )
            )

            data = question.model_dump()

            required_text_fields = [
                "subject",
                "topic",
                "question",
                "option_a",
                "option_b",
                "option_c",
                "option_d",
            ]

            for field in required_text_fields:

                value = data.get(field)

                if (
                    not value
                    or not str(value).strip()
                ):

                    raise ValueError(
                        f"Required field "
                        f"'{field}' is empty."
                    )

            options = [
                data["option_a"].strip(),
                data["option_b"].strip(),
                data["option_c"].strip(),
                data["option_d"].strip(),
            ]

            if len(set(options)) < 4:

                raise ValueError(
                    "Two or more answer options "
                    "are identical."
                )

            valid_questions.append(data)

        except Exception as error:

            rejected_questions.append(
                {
                    "index": index,
                    "source_file": source_file,
                    "batch_start": batch_start,
                    "batch_end": batch_end,
                    "data": raw_question,
                    "error": str(error),
                }
            )

    return (
        valid_questions,
        rejected_questions,
    )


# ============================================================
# Duplicate detection
# ============================================================

def normalize_question_text(text):

    return " ".join(
        str(text)
        .lower()
        .split()
    )


def remove_duplicates(questions):

    unique_questions = []
    seen = set()
    duplicates = []

    for question in questions:

        key = (
            normalize_question_text(
                question["question"]
            ),
            normalize_question_text(
                question["option_a"]
            ),
            normalize_question_text(
                question["option_b"]
            ),
            normalize_question_text(
                question["option_c"]
            ),
            normalize_question_text(
                question["option_d"]
            ),
        )

        if key in seen:

            duplicates.append(question)

            continue

        seen.add(key)

        unique_questions.append(question)

    return (
        unique_questions,
        duplicates,
    )


# ============================================================
# Checkpoint
# ============================================================

def save_checkpoint(
    file_path,
    valid_questions,
    rejected_questions,
    failed_batches,
    batch_manifest,
    next_question,
):

    checkpoint = {
        "source_file": file_path.name,

        "last_completed_question": (
            next_question - 1
        ),

        "next_question": next_question,

        "valid_questions": valid_questions,

        "rejected_questions": rejected_questions,

        "failed_batches": failed_batches,

        "batches": batch_manifest,

        "api_requests_used": API_REQUEST_COUNT,
    }

    with open(
        CHECKPOINT_FILE,
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            checkpoint,
            file,
            ensure_ascii=False,
            indent=2,
        )


# ============================================================
# File ingestion
# ============================================================

def extract_questions_from_file(
    file_path
):

    print(
        f"\nProcessing: {file_path.name}"
    )

    gemini_uploaded_file = None

    # --------------------------------------------------------
    # Upload source file once.
    # --------------------------------------------------------

    gemini_uploaded_file = (
        upload_gemini_file_with_retry(
            file_path
        )
    )

    all_valid_questions = []

    all_rejected_questions = []

    failed_batches = []

    batch_manifest = []

    start_question = 1

    consecutive_failures = 0

    batch_number = 1

    while True:

        end_question = (
            start_question
            + BATCH_SIZE
            - 1
        )

        print(
            f"\n  Processing batch "
            f"{batch_number}: "
            f"MCQs {start_question}-{end_question}"
        )

        try:

            (
                raw_result,
                provider_used,
                attempts_used,
                gemini_uploaded_file,
            ) = extract_batch_with_gemini(
                gemini_uploaded_file,
                file_path,
                start_question,
                end_question,
            )

            raw_questions = raw_result.get(
                "questions",
                [],
            )

            has_more_questions = bool(
                raw_result.get(
                    "has_more_questions",
                    False,
                )
            )

            # ------------------------------------------------
            # Validate question numbering.
            # ------------------------------------------------

            filtered_questions = []

            for question in raw_questions:

                number = question.get(
                    "question_number"
                )

                if not isinstance(
                    number,
                    int,
                ):

                    all_rejected_questions.append(
                        {
                            "source_file": file_path.name,
                            "batch_start": start_question,
                            "batch_end": end_question,
                            "error": (
                                "Missing or invalid "
                                "question_number."
                            ),
                            "data": question,
                        }
                    )

                    continue

                if (
                    start_question
                    <= number
                    <= end_question
                ):

                    cleaned = dict(question)

                    cleaned.pop(
                        "question_number",
                        None,
                    )

                    filtered_questions.append(
                        cleaned
                    )

                else:

                    all_rejected_questions.append(
                        {
                            "source_file": file_path.name,
                            "batch_start": start_question,
                            "batch_end": end_question,
                            "error": (
                                "Provider returned "
                                "question outside "
                                "requested range."
                            ),
                            "data": question,
                        }
                    )

            extracted_count = len(
                filtered_questions
            )

            print(
                f"  Provider used: "
                f"{provider_used}"
            )

            print(
                f"  Extracted: "
                f"{extracted_count}"
            )

            # ------------------------------------------------
            # Validate
            # ------------------------------------------------

            (
                valid,
                rejected,
            ) = validate_questions(
                filtered_questions,
                file_path.name,
                start_question,
                end_question,
            )

            all_valid_questions.extend(
                valid
            )

            all_rejected_questions.extend(
                rejected
            )

            print(
                f"  Valid: {len(valid)} | "
                f"Rejected: {len(rejected)}"
            )

            # ------------------------------------------------
            # Missing question warning
            # ------------------------------------------------

            expected_count = (
                end_question
                - start_question
                + 1
            )

            if (
                has_more_questions
                and extracted_count
                < expected_count
            ):

                print(
                    f"  WARNING: "
                    f"{expected_count - extracted_count} "
                    f"questions were not returned."
                )

            # ------------------------------------------------
            # Manifest
            # ------------------------------------------------

            batch_manifest.append(
                {
                    "batch": batch_number,
                    "start": start_question,
                    "end": end_question,
                    "status": "success",
                    "provider": provider_used,
                    "model": GEMINI_MODEL,
                    "attempts": attempts_used,
                    "extracted": extracted_count,
                    "valid": len(valid),
                    "rejected": len(rejected),
                    "has_more_questions": (
                        has_more_questions
                    ),
                    "api_requests_used": API_REQUEST_COUNT,
                }
            )

            consecutive_failures = 0

            # ------------------------------------------------
            # Checkpoint
            # ------------------------------------------------

            next_question = (
                end_question + 1
            )

            save_checkpoint(
                file_path,
                all_valid_questions,
                all_rejected_questions,
                failed_batches,
                batch_manifest,
                next_question,
            )

            save_usage_log()

            # ------------------------------------------------
            # End
            # ------------------------------------------------

            if not has_more_questions:

                print(
                    "  Final MCQ batch detected."
                )

                break

            start_question = next_question

            batch_number += 1

        except Exception as error:

            consecutive_failures += 1

            print(
                f"\n  FAILED batch "
                f"{start_question}-{end_question}: "
                f"{error}"
            )

            failed_batches.append(
                {
                    "source_file": file_path.name,
                    "batch_start": start_question,
                    "batch_end": end_question,
                    "error": str(error),
                    "consecutive_failure_number": (
                        consecutive_failures
                    ),
                }
            )

            batch_manifest.append(
                {
                    "batch": batch_number,
                    "start": start_question,
                    "end": end_question,
                    "status": "failed",
                    "error": str(error),
                    "api_requests_used": API_REQUEST_COUNT,
                }
            )

            save_usage_log()

            if (
                consecutive_failures
                >= MAX_CONSECUTIVE_FAILED_BATCHES
            ):

                print(
                    "\n  SAFETY STOP:"
                )

                print(
                    "  Too many consecutive "
                    "batch failures."
                )

                break

            print(
                "  Batch will be retried."
            )

            time.sleep(2)

    # ========================================================
    # Final duplicate detection
    # ========================================================

    before_duplicates = len(
        all_valid_questions
    )

    (
        all_valid_questions,
        duplicates,
    ) = remove_duplicates(
        all_valid_questions
    )

    duplicate_count = (
        before_duplicates
        - len(all_valid_questions)
    )

    if duplicate_count:

        print(
            f"  Removed final duplicate questions: "
            f"{duplicate_count}"
        )

        for duplicate in duplicates:

            all_rejected_questions.append(
                {
                    "source_file": file_path.name,
                    "error": (
                        "Duplicate question detected "
                        "across batches."
                    ),
                    "data": duplicate,
                }
            )

    print(
        f"\nFinished {file_path.name}: "
        f"{len(all_valid_questions)} valid, "
        f"{len(all_rejected_questions)} rejected, "
        f"{len(failed_batches)} failed batches"
    )

    return (
        all_valid_questions,
        all_rejected_questions,
        failed_batches,
        batch_manifest,
    )


# ============================================================
# Main
# ============================================================

def main():

    OUTPUT_DIR.mkdir(
        exist_ok=True
    )

    REVIEW_DIR.mkdir(
        exist_ok=True
    )

    files = get_input_files()

    if not files:

        print(
            "No supported files found "
            "in input/"
        )

        return

    all_valid_questions = []

    all_rejected_questions = []

    all_failed_batches = []

    output_files = []

    manifest = {
        "configuration": {
            "provider": "gemini",
            "model": GEMINI_MODEL,
            "batch_size": BATCH_SIZE,
            "max_retries": MAX_RETRIES,
            "max_api_requests": MAX_API_REQUESTS,
        },
        "files": [],
    }

    for file_path in files:

        try:

            (
                valid,
                rejected,
                failed_batches,
                batch_manifest,
            ) = extract_questions_from_file(
                file_path
            )

            all_valid_questions.extend(
                valid
            )

            all_rejected_questions.extend(
                rejected
            )

            all_failed_batches.extend(
                failed_batches
            )

            # ------------------------------------------------
            # Save JSON specifically for this source file.
            #
            # Example:
            # Physics_Question_Bank_Extended.docx
            # ->
            # Physics_Question_Bank_Extended.json
            # ------------------------------------------------

            output_file = (
                OUTPUT_DIR
                / f"{file_path.stem}.json"
            )

            with open(
                output_file,
                "w",
                encoding="utf-8",
            ) as file:

                json.dump(
                    valid,
                    file,
                    ensure_ascii=False,
                    indent=2,
                )

            output_files.append(
                output_file
            )

            print(
                f"\n  Questions JSON saved to:"
                f"\n  {output_file}"
            )

            manifest["files"].append(
                {
                    "source_file": file_path.name,
                    "output_file": output_file.name,
                    "valid": len(valid),
                    "rejected": len(rejected),
                    "failed_batches": len(
                        failed_batches
                    ),
                    "batches": batch_manifest,
                }
            )

        except Exception as error:

            print(
                f"\nERROR processing "
                f"{file_path.name}: "
                f"{error}"
            )

            all_failed_batches.append(
                {
                    "source_file": file_path.name,
                    "error": str(error),
                }
            )

    # ========================================================
    # Save review outputs
    # ========================================================

    with open(
        REVIEW_FILE,
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            all_rejected_questions,
            file,
            ensure_ascii=False,
            indent=2,
        )

    with open(
        FAILED_BATCHES_FILE,
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            all_failed_batches,
            file,
            ensure_ascii=False,
            indent=2,
        )

    save_usage_log()

    manifest["summary"] = {
        "total_valid": len(
            all_valid_questions
        ),
        "total_rejected": len(
            all_rejected_questions
        ),
        "total_failed_batches": len(
            all_failed_batches
        ),
        "total_api_requests": API_REQUEST_COUNT,
    }

    with open(
        MANIFEST_FILE,
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            manifest,
            file,
            ensure_ascii=False,
            indent=2,
        )

    # ========================================================
    # Final report
    # ========================================================

    print(
        "\n================================"
    )

    print(
        "INGESTION COMPLETE"
    )

    print(
        "================================"
    )

    print(
        f"Model: {GEMINI_MODEL}"
    )

    print(
        f"Total API requests: "
        f"{API_REQUEST_COUNT}"
    )

    print(
        f"Total valid questions: "
        f"{len(all_valid_questions)}"
    )

    print(
        f"Total rejected questions: "
        f"{len(all_rejected_questions)}"
    )

    print(
        f"Total failed batches: "
        f"{len(all_failed_batches)}"
    )

    print(
        "\nQuestions JSON files:"
    )

    for output_file in output_files:

        print(
            f"  {output_file}"
        )

    print(
        f"\nRejected: {REVIEW_FILE}"
    )

    print(
        f"Failed batches: {FAILED_BATCHES_FILE}"
    )

    print(
        f"Manifest: {MANIFEST_FILE}"
    )

    print(
        f"Checkpoint: {CHECKPOINT_FILE}"
    )

    print(
        f"Usage: {USAGE_FILE}"
    )


if __name__ == "__main__":
    main()
# Repository Guidelines

## Project Structure

- `src/main.py` is the Secret Santa entry point. It reads the participant CSV, validates household exclusions, finds assignments, writes `secret-santa.json`, and sends email. Logging and health checks live in `src/util/`.
- `tests/` contains pytest suites for matching, household exclusions, email, and the full draw. Shared fixtures live in `tests/conftest.py`.
- `scripts/` contains local and CI checks. GitHub Actions workflows live in `.github/workflows/`, and container configuration lives in `Dockerfile`, `compose.yml`, and `compose-dev.yml`.

## Build, Test, and Development

Use Python 3.15 and run these commands from the repository root.

- `uv sync --frozen` installs dependencies from `uv.lock`.
- `uv build` builds the Python distribution.
- `LOG_DIR=logs INTERACTIVE_MODE=false DRY_RUN=true FILE_PATH=tests/secret_santa.csv uv run --frozen python -m src.main` runs a local draw with the sample CSV. It writes or replaces `secret-santa.json` and logs assignments without sending email.
- `./scripts/test.sh` runs pytest with branch coverage for `src/` and writes `coverage.xml` and `junit.xml`.
- `./scripts/lint.sh` checks Ruff linting and formatting, ShellCheck, shfmt, and yamllint. Install the shell and YAML tools separately.

## Coding Style and Naming

Use four spaces for Python and shell indentation, `snake_case` for Python modules and functions, and `PascalCase` for classes. Use `uv run ruff format` to format Python.

## Testing

Name test files `test_<area>.py` and test functions `test_<behavior>`. Use temporary participant CSVs and the shared SMTP mock to keep tests independent of live mail. Run a focused suite with `./scripts/test.sh tests/test_households.py`. CI uploads coverage to Codecov. The test script sets no minimum percentage.

## Commits and Pull Requests

Use short, imperative subjects, following recent examples such as “Fix reading CSV”. In pull requests, explain the behavior change, link related issues when available, and report the checks you ran. Ensure the GitHub Actions Lint and Test checks pass.

## Local Configuration

Use `sample.env` as the configuration reference. Keep SMTP credentials, real participant data, and generated assignments out of commits.

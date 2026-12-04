#!/usr/bin/env bash

set -e

IFS=$'\n\t'

# Run the Python linter and formatter checks.
uv run ruff check --exit-non-zero-on-fix
uv run ruff format --check --exit-non-zero-on-format

# Lint shell scripts, excluding files ignored by Git.
git ls-files --cached --others --exclude-standard |
    grep -E '\.sh$|\.bash$|\.ksh$|\.bashrc$|\.bash_profile$|\.bash_login$|\.bash_logout$' |
    xargs -r shellcheck -x -S style

git ls-files --cached --others --exclude-standard |
    grep -E '\.sh$|\.bash$|\.ksh$|\.bashrc$|\.bash_profile$|\.bash_login$|\.bash_logout$' |
    xargs -r shfmt --diff -i 4 -ci

# Lint YAML files, excluding files ignored by Git.
git ls-files --cached --others --exclude-standard |
    grep -E '\.ya?ml$' |
    xargs -r yamllint -s

# Secret Santa

## Setup

1. Create a new repository on GitHub using this repository as a template.
2. Generate a personal access token (PAT) for Docker Hub.
3. Create a [GitHub environment](https://docs.github.com/en/actions/managing-workflow-runs-and-deployments/managing-deployments/managing-environments-for-deployment#creating-an-environment) with these secrets.
   - `DOCKER_USERNAME` (Docker Hub username)
   - `DOCKER_PASSWORD` (Docker Hub PAT)
4. Create a Docker Hub repository with the same name as the GitHub repository.
5. Update `assignees` in `renovate.json` with your GitHub username.
6. Follow the [Codecov quickstart](https://docs.codecov.com/docs/quick-start) and grant Codecov access to this repository.
7. Set up branch protection rules.
   - Set the enforcement status to `Enabled`.
   - Set the target branch to `main` or your repository’s default branch.
   - Select these branch rules.
     - `Restrict deletions`
     - `Require status checks to pass` with these checks
       - `Lint`
       - `Test`
     - `Block force pushes`
8. Create a [Trusted Publisher on PyPI](https://pypi.org/manage/account/publishing/).
9. Ensure the name in `pyproject.toml` matches the package name on PyPI.
10. Install the following tools separately from the project’s Python dependencies.
    - `yamllint`
    - `shellcheck`
    - `shfmt`
    - Node.js (`npx` for `dclint`)

## Household exclusions

To prevent people in the same household from drawing each other, set `HOUSEHOLDS`
in your `.env` file. Give each household its own JSON list of email addresses from
the participant CSV.

```dotenv
HOUSEHOLDS='[["alex@example.com","jamie@example.com"],["lee@example.com","sam@example.com"]]'
```

Email comparisons ignore case and surrounding whitespace. If you have no households
to configure, omit the variable, leave it blank, or set it to `[]`. Participants who share
a last name can draw each other if they belong to different households or have no
household listed. Self-matches are always excluded.

An email address can appear in only one household. If the configuration is invalid
or no complete draw is possible, the program exits with an error before writing
assignments or sending email.

## TODO

- [X] Handle GitHub prereleases
- [X] Add the `src` directory to `PYTHONPATH`
- [X] Add a custom user to the Dockerfile
- [ ] Fix Dockerfile
- [ ] Fix health check
- [ ] Fix version number

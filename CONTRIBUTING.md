# How work is tracked here

This guide assumes no GitHub experience.

## The five terms

- **Issue:** one piece of work, or one question to settle. It is a to-do item with its own discussion.
- **Label:** a tag on an issue, such as `needs-decision` or `source: court`, used for filtering.
- **Milestone:** a phase. It groups issues and shows a percent-complete bar.
- **Branch:** a separate copy of the files where changes are made without touching the main version.
- **Pull request (PR):** a proposal to bring a branch's changes into `main`, the official version. It shows exactly what would change.

## The routine

1. **Start from an issue.** If the work has no issue, open one first using a template.
2. **Do the work on a branch**, not on `main`.
3. **Open a pull request.** Write `Closes #12` in its description, using the real issue number.
4. **Read the "Files changed" tab**, then press **Merge pull request**. GitHub closes the linked issue and the milestone bar moves.
5. **If something was decided**, add it to [docs/decisions.md](docs/decisions.md) in the same pull request.

Keep each pull request to one issue where you can. Small ones are easier to check and to undo.

## Milestones

1. **Setup and design decisions:** choices that everything else depends on.
2. **MVP: 10-15 English MERs:** the smallest version that proves the idea.
3. **More evidence sources:** courts, typology reports, journalism and analysis across countries.
4. **Later:** ideas worth keeping that nobody is working on.

## Labels

| Label | Meaning |
|---|---|
| `needs-decision` | Someone has to choose before work can go on |
| `blocked` | Waiting on another issue |
| `privacy` | Touches personal data, names or court records |
| `stage: extract` / `transform` / `load` / `query` | Which pipeline step it belongs to |
| `source: mer` / `court` / `typology-report` / `journalism` | Which kind of source it concerns |

GitHub's standard labels (`bug`, `documentation`, `enhancement`, `question`) keep their usual meanings.

## Never post these here

This repository is public, and deleted content can survive in its history and in other people's copies. That applies to files, issues, comments and screenshots. Do not post:

- names of defendants, victims, witnesses or account holders, or docket numbers
- copied text from reports, filings or articles
- source documents or extracted case data
- anything confidential from an employer or client

Point to a source by title, page and box number instead. See [docs/data-policy.md](docs/data-policy.md).

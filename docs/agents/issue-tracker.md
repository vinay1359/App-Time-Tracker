# Issue tracker: Local Markdown

Issues and specs live as Markdown files in `.scratch/`.

## Conventions

- Use one directory per feature: `.scratch/<feature-slug>/`.
- Store the spec in `spec.md`.
- Store each implementation ticket in `issues/<NN>-<slug>.md`, numbered from `01`.
- Keep tickets separate, not in one combined file.
- Record each ticket's state in a `Status:` line near the top.
- Append comments under a `## Comments` heading.

## Publish and fetch

When a skill says to publish a spec, write `spec.md` in the feature directory.
When it says to publish a ticket, create a separate file under `issues/`.
Create directories as needed.

Read tickets by their referenced path. Issue numbers are local to a feature.
If a number is ambiguous, ask which feature it belongs to.

## Wayfinding operations

- Store the map in `.scratch/<effort>/map.md`.
- Store child tickets in `issues/<NN>-<slug>.md`.
- Record the ticket type in `Type:` and its state in `Status:`.
- Use `open`, `claimed`, and `resolved` for wayfinding states.
- Record dependencies as `Blocked by: NN, NN`. A ticket is unblocked when all dependencies are resolved.
- Claim the first open, unblocked ticket by number before starting work.
- Resolve it by appending an `## Answer`, setting `Status: resolved`, and adding a pointer to the map.

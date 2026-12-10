---
name: update-character
description: Update an existing Altars of Eternity character's Wiki details while preserving unrelated content, confirmed canon, and linked references. Use for changes to appearance, facts, personality, relationships, abilities, or story role.
---

# Update character

Usage: `/update-character <name> <changes>`

## Source of truth

- Repository: `rdappel/AltarsOfEternityWiki`; target branch: `dev`.
- Character content: `src/content/characters/`.
- Read current repository instructions, the complete current character entry, and relevant linked documents before editing. Use Git or an authorized GitHub connector.
- Never write to `master`, merge, deploy, or overwrite unrelated changes.

## Workflow

1. Identify the character by exact name, slug, or alias. Resolve ambiguous matches before writing. Search and read the actual `dev` versions; default-branch search is only a discovery aid.
2. Determine the requested changes. Separate explicit corrections, confirmed new canon, and tentative ideas. If the user is brainstorming, do not write unless requested. Flag material conflicts with existing lore; do not resolve them by inventing facts.
3. Find dependent references relevant to the requested changes (e.g., family, location, story scenes, directory summaries, race, abilities, equipment, or height-based assets). Inspect actual context instead of replacing matching text indiscriminately.
4. Make the smallest coherent edit. Preserve existing frontmatter structure, unrelated prose, slug, path, directory order, and portrait unless the change requires otherwise. Synchronize duplicated facts such as descriptions and summaries when necessary. Mark tentative content clearly; leave unrelated proposals untouched.
5. Height must remain present and use the current Wiki format with total inches. If height changes, verify conversion and flag potential portrait scaling changes. Do not modify or process artwork unless separately authorized. For a name change, use the `rename-character` skill instead.
6. Apply explicit, settled updates to `dev` (or prepare them locally according to the user's workflow). Include necessary dependent documentation changes, but seek approval for substantive additional canon changes. Use a descriptive commit message such as `Update character: Benny Fairbrook`.
7. Review the diff for unintended edits. Validate changed frontmatter, links, references and applicable canon constraints. Run documented checks/build when available without deployment; verify written files on `dev` or inspect the local diff.

## Report

Summarize before/after changes, affected files and links, conflicts or unresolved decisions, branch/commit status, and actual validation results. If access or checks are unavailable, say so and provide the proposed patch instead of claiming completion.

---
name: rename-character
description: Rename an existing Altars of Eternity character and reconcile Wiki references, identifiers, and assets without changing unrelated characters or breaking links.
---

# Rename character

Usage: `/rename-character <old name> -> <new name>`

## Source of truth

- Repository: `rdappel/AltarsOfEternityWiki`; target branch: `dev`.
- Character content: `src/content/characters/`.
- Read current repository instructions and character naming, slug, routing, and asset conventions before editing. Use Git or an authorized GitHub connector.
- Never write to `master`, merge, deploy, or overwrite unrelated changes.

## Workflow

1. Identify the exact character being renamed and confirm the new name is settled. Search for the new name, similar names, aliases, filenames and slugs to avoid collisions. Distinguish characters sharing a first name or surname. Do not rename a similarly named character.
2. Inventory references across `dev`, including full name, unambiguous first-name mentions, aliases, slug, filename, links, portrait paths, directory data, story/dialogue files, configuration and relevant scripts. Search case and separator variants (spaces, underscores, hyphens). Default-branch code search cannot prove `dev` coverage. Use a full branch-aware search or report incomplete coverage.
3. Determine which identifiers should change according to current project conventions. Update display names, directory fields, description, portrait alt text, and character-specific references. Rename the MDX path and slug if required; update inbound links and any supported redirects/aliases. Preserve stable IDs when they are intentionally independent of display names.
4. Inspect image and other asset references. Rename assets only if necessary and supported, preserving file contents and correcting every affected reference. Check potential dependencies in Katana/game data; report external repository dependencies rather than modifying them without authorization. Do not regenerate portraits.
5. Preserve all unrelated facts, relationships, personality, dialogue wording, and history. Review each ambiguous match individually. Do not globally replace a common first name or family surname. Leave historical or intentional aliases intact where appropriate.
6. Prefer a single atomic commit for the rename, moves, and dependent references on `dev`, e.g. `Rename character: Old Name to New Name`. Use a local Git commit or connector-supported multi-file commit. If atomic changes cannot be performed, prepare a patch or seek an appropriate workflow rather than leaving a broken intermediate state.
7. Search the updated branch again for obsolete references and verify new links, slugs, paths, and assets. Review remaining old-name occurrences and explain intentional exceptions. Run documented checks/build if available without deployment. Verify the final branch state or local diff.

## Report

Return old and new names, changed and moved files, updated references, intentional remaining old-name matches, external dependencies, commit/branch status, and validation coverage. Never claim repository-wide completion if the target branch could not be searched completely. If blocked, provide an actionable rename plan or patch.

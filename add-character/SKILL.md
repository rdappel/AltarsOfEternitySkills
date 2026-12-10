---
name: add-character
description: Create a new Altars of Eternity character in the Wiki using established character schema, canon, naming conventions, and asset requirements. Use when adding a playable character or NPC.
---

# Add character

Usage: `/add-character [name] [details]`

## Source of truth

- Repository: `rdappel/AltarsOfEternityWiki`; target branch: `dev`.
- Character content: `src/content/characters/` (MDX).
- Read current repository instructions and relevant schema, directory configuration, and comparable character entries before editing. Do not assume the example below is exhaustive.
- Use Git locally or an authorized GitHub connector. Never write to `master`, merge, deploy, or overwrite unrelated changes.

## Workflow

1. Search existing characters and references for the proposed name, aliases, and similar names. Flag potential confusion; shared family surnames are acceptable when intentional. Search `dev`, not merely the default branch. Check location, race, relationships, and story references against existing canon.
2. Establish name, race, age, height, character category, and home town or relevant location. Height is mandatory; include feet/inches and total inches using the current Wiki format. Do not assume a character is human or invent a missing height. Ask only for essential unresolved details. Offer proposed values clearly labeled as proposals; do not treat them as confirmed without approval. Other unknown details may remain explicitly unspecified.
3. Determine the correct content path, slug, directory group/subgroup/order, and matching frontmatter from existing entries of the same category. Check for slug and filename collisions. Match current naming conventions, not generic conventions.
4. Draft the description, directory summary, facts, and relevant body sections. Keep confirmed canon distinct from proposed details. Do not invent story events, relationships, abilities, or occupation. Preserve intentional unknowns.
5. Check the portrait reference. Use an existing verified asset or the project's supported placeholder/optional portrait convention. If neither is possible, report the blocker; never add an unresolved image import just to complete the entry. Portrait generation and Katana processing are separate workflows unless explicitly requested.
6. If the user asked to add the character and the necessary details are settled, create the MDX entry on `dev` and update any explicitly required indexes or cross-references. If the user is only brainstorming, do not commit. Use a descriptive commit message such as `Add character: Benny Fairbrook`.
7. Validate frontmatter, slug uniqueness, links, asset references, height conversion, and category placement. Run the repository's documented checks/build if available without deployment. Verify the committed file on `dev` or inspect local diff if operating in a local checkout.

## Observed reference (not a fixed template)

`src/content/characters/npc/townsfolk/benny_fairbrook.mdx` uses `name`, `slug`, `description`, `portrait` (`src`, `alt`), `directory` (`name`, `summary`, `group`, `subgroup`, `order`), `introduction`, `factsStyle`, and `facts` (label/value pairs). Height example: `5' 10" (70 inches)`. Body sections include Appearance, Personality, and Background / Role in Story. Use the live schema and analogous entries for other categories.

## Report

Return the character's name, category, age, height, location, changed files and links, commit/branch status, proposed or unknown details, and validation results. Clearly distinguish checks actually performed from checks unavailable. If write access is missing, provide a ready-to-apply MDX draft and exact intended path rather than claiming success.

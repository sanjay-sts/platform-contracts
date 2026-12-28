# Registry sync examples (contract v0.3.0)

One set of files that the server and every client test against. Each
product keeps a byte-for-byte copy of this folder and reads it in its own
tests, so both sides are held to the same bytes.

| File | What it is |
|---|---|
| `catalog-page.json` | A `CatalogPage`: two skills and one tombstone |
| `manifest-skill-release-notes.json` | An `ObjectManifest` of a skill that links two skills: one the caller can read (`sub_skills`), one it cannot (`sub_skills_unavailable`) |
| `manifest-skill-changelog-style.json` | The manifest of the linked skill |
| `files/skill/<name>/…` | The files those manifests list; sizes and `sha256` values match these bytes. Each `SKILL.md` is byte for byte what Oakling serves for such a skill (its test builds it again) |
| `archive-index.json` | The `oakling-archive.json` index of an archive of both skills, with one requested name missing |
| `invalid/skill-without-description/SKILL.md` | Must be refused: no `description` |
| `invalid/skill-blank-description/SKILL.md` | Must be refused: `description` is only spaces |
| `SHA256SUMS` | `sha256sum` lines for every other file here but `.gitattributes`, sorted by path |

Copying: take the whole folder, `.gitattributes` included (it keeps git from
changing line endings on Windows, which would change the hashes). A product's
test should check its copy against `SHA256SUMS` and pin the sha256 of
`SHA256SUMS` itself.

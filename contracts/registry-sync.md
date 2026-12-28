# Registry Sync (flow ①, v0.3)

Server → desktop, strictly one-way. The server registry is the source of
truth. A desktop that edits a synced object edits its **local copy**;
publishing back to the server is a named, deferred v2 feature — not part
of this contract.

## Sync algorithm (client side)

1. `GET /v0/registry/objects?since=<cursor>` — keep paging until a response
   comes back with an empty `entries` array; that means the client is caught
   up. Every response carries a `next` cursor, including that last one.
2. Entries with `deleted: true` are tombstones: remove the object from the
   local store instead of fetching it, and skip the remaining steps for it.
3. For each remaining changed entry, `GET .../{object_type}/{name}` for the
   manifest.
4. Download files listed in the manifest; verify each file's `sha256`. The
   catalog `etag` is compared for equality only — never recomputed.
5. Store the `next` cursor from every response — including empty pages — and
   resume from it on the next poll. Offline reads come from the local store.

This is the SkillHub sync-catalog-to-disk pattern generalized to all
seven object types. Knowledge bundles additionally follow
`okf-serving.md`.

## Skill objects: `SKILL.md` frontmatter

A skill's `SKILL.md` frontmatter identifies it as follows:

- `name` is the skill's identifier. It MUST equal the object's `name` in the
  catalog, which is also the folder the skill is delivered under.
- `title` is the optional human-readable display name. A server omits it when
  it would equal `name`.

Clients show `title` when present and fall back to `name`. A client MAY use the
object name from the catalog in place of the frontmatter `name`, and MUST ignore
frontmatter keys it doesn't recognize.

### `description` is required (v0.3.0)

The frontmatter MUST carry `description`: a string with at least one character
that is not whitespace. It is what an agent reads to decide whether to use the
skill, so a skill without one cannot be used.

- A server MUST NOT serve a skill version whose `SKILL.md` lacks it. Whether it
  refuses such a skill when it is saved or fills the description in is the
  server's business.
- A client MUST refuse a skill whose `SKILL.md` lacks it: it does not store
  that version, keeps any earlier copy, reports the object as failed and goes
  on with the other objects.

`skill-frontmatter.schema.json` states the rule for the parsed frontmatter.

A server may correct existing frontmatter without publishing a new version, so
a client that already holds a version can keep its earlier bytes until the next
version. The manifest's `sha256` values describe what the server serves now.

## Linked skills (v0.3.0)

A skill can link other skills of the registry. A linked skill is an object of
its own, with its own name, versions and access. Serving a parent does not
serve the skills it links, and their files are never in the parent's manifest.

The manifest of a skill version that links other skills carries two more keys:

- `sub_skills`: the linked skills the caller may read, as `{name, version}`.
  `version` is the version of the linked skill the parent was saved with.
- `sub_skills_unavailable`: how many linked skills the caller may not read.
  They are not named, so a skill the caller may not read stays unknown to it.

Both are absent for a skill that links none. A client that wants a linked
skill fetches it as it fetches any object. The catalog may list that skill at
another version than the parent was saved with; a client that needs exactly
the linked version asks for the manifest and the files with `version=`. When
`sub_skills_unavailable` is above zero the client SHOULD tell its user that
the skill links skills they have no access to.

What a skill writes in its own frontmatter to link a skill (in Oakling the key
`sub-skills`) is the server's authoring format and no part of this contract. A
client reads the manifest, not that key.

A skill can also carry sub-skills as files of its own (`skills/<child>/SKILL.md`).
Those are ordinary files of the parent's manifest.

## Pins (v0.3.0)

Without a pin the server decides which version of an object it serves. A
request can name one itself:

- `label=<label>` on the catalog, the manifest, the file route and the
  archive: each object at the version the label points at, with no fallback.
  An object without the label is not served under that pin.
- `version=<version>` on the manifest and the file route: exactly that version.

Both on one request is `400`. A pin never widens what the caller may read. A
cursor belongs to the pin it was made under; a client that changes its pin
starts again without `since`.

## Archive (v0.3.0)

`GET /v0/registry/archive?type=<type>` answers a zip of many objects of one
type: `<name>/<path>` for every file, and a root `oakling-archive.json` with
the index (`ArchiveIndex` in the OpenAPI document): per object its name,
version, etag and files with size and `sha256`, plus `missing`, the requested
names that are not in the zip. A name the caller may not read and a name that
does not exist look the same there.

The archive is optional on both sides. It carries what the manifest and file
routes carry, so a client that uses those needs nothing from it. A client that
uses it verifies every file against the index and falls back to the other
routes when the server answers `404` or says the set is too large (`400`).

## Keys limited to one object type (v0.3.0)

A server may issue a credential that reads one object type only (in Oakling:
key scopes `skills:read` and `knowledge:read`). For such a credential:

- the catalog and the archive need `type` set to that type;
- every request that names another type, and a catalog request without `type`,
  answers `403`.

`403` means the credential is valid but not for this type. It is not `401`: a
client MUST NOT treat the credential as invalid or ask for a new one. A client
that syncs several types and gets `403` on a catalog request without `type`
asks again per type, keeps one cursor per type (a cursor belongs to the filter
it was made under), and skips the types that still answer `403`.

## Examples

`examples/registry-sync/` holds one set of files that the server and every
client test against: a catalog page, the manifests and files of a skill and
the skill it links, an archive index, and two `SKILL.md` files without a
usable description that must be refused. Each product keeps a byte-for-byte
copy and checks it against `SHA256SUMS`.

## Auth

Requests carry the caller's credential per `workload-identity.md`
(bearer token in v0.1). The OpenAPI document declares `bearerAuth`
(HTTP bearer) globally, so every operation requires a credential by
default and each returns `401` without one.

A valid credential that may not read the object type asked for gets `403`
(see "Keys limited to one object type").

Anonymous read MAY be allowed for `data:public` objects; everything else
requires auth. That allowance is a **server-side relaxation** of the
globally declared requirement — the YAML states the strict default, and a
server choosing to serve `data:public` objects unauthenticated is
conforming, not deviating.

"""The shared registry-sync examples (v0.3.0): each is valid against the
contract, the files match their manifests, and the two SKILL.md files without
a usable description are refused."""

import hashlib
import json

import pytest
import yaml
from jsonschema import Draft202012Validator, ValidationError, validate
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

from tests.test_harness import CONTRACTS_DIR, EXAMPLES_DIR

DIR = EXAMPLES_DIR / "registry-sync"


def _spec():
    return yaml.safe_load(
        (CONTRACTS_DIR / "registry-sync.openapi.yaml").read_text(encoding="utf-8")
    )


def _nullable(node):
    """OpenAPI 3.0 `nullable: true` as JSON Schema."""
    if isinstance(node, dict):
        out = {k: _nullable(v) for k, v in node.items() if k != "nullable"}
        if node.get("nullable") and "type" in out:
            out["type"] = [out["type"], "null"]
        return out
    if isinstance(node, list):
        return [_nullable(v) for v in node]
    return node


def check(instance, schema_name):
    """Validate against one schema of the OpenAPI document's components."""
    doc = _nullable(_spec())
    registry = Registry().with_resource(
        "urn:registry-sync", Resource(contents=doc, specification=DRAFT202012)
    )
    Draft202012Validator(
        {"$ref": f"urn:registry-sync#/components/schemas/{schema_name}"},
        registry=registry,
    ).validate(instance)


def load(name):
    return json.loads((DIR / name).read_text(encoding="utf-8"))


def frontmatter(path):
    text = path.read_text(encoding="utf-8")
    assert text.startswith("---\n")
    return yaml.safe_load(text[4:].split("\n---\n", 1)[0])


def skill_schema():
    return json.loads(
        (CONTRACTS_DIR / "skill-frontmatter.schema.json").read_text(encoding="utf-8")
    )


def test_skill_frontmatter_schema_is_valid():
    Draft202012Validator.check_schema(skill_schema())


def test_catalog_page():
    page = load("catalog-page.json")
    check(page, "CatalogPage")
    assert [e["name"] for e in page["entries"] if e.get("deleted")] == ["support-greeting"]


@pytest.mark.parametrize("name", ["release-notes", "changelog-style"])
def test_manifest_and_its_files(name):
    manifest = load(f"manifest-skill-{name}.json")
    check(manifest, "ObjectManifest")
    for f in manifest["files"]:
        raw = (DIR / "files" / "skill" / name / f["path"]).read_bytes()
        assert len(raw) == f["size"]
        assert hashlib.sha256(raw).hexdigest() == f["sha256"]
    fm = frontmatter(DIR / "files" / "skill" / name / "SKILL.md")
    validate(fm, skill_schema())
    assert fm["name"] == manifest["name"]


def test_linked_skills_on_the_manifest():
    manifest = load("manifest-skill-release-notes.json")
    assert manifest["sub_skills"] == [{"name": "changelog-style", "version": "2"}]
    assert manifest["sub_skills_unavailable"] == 1
    child = load("manifest-skill-changelog-style.json")
    assert "sub_skills" not in child and "sub_skills_unavailable" not in child
    assert child["version"] == manifest["sub_skills"][0]["version"]


def test_linked_skill_needs_name_and_version():
    manifest = load("manifest-skill-release-notes.json")
    manifest["sub_skills"] = [{"name": "changelog-style"}]
    with pytest.raises(ValidationError):
        check(manifest, "ObjectManifest")


def test_archive_index_matches_the_manifests():
    index = load("archive-index.json")
    check(index, "ArchiveIndex")
    for obj in index["objects"]:
        assert obj["files"] == load(f"manifest-skill-{obj['name']}.json")["files"]
    assert index["missing"] == ["legal-wording"]


@pytest.mark.parametrize(
    "folder", ["skill-without-description", "skill-blank-description"]
)
def test_skill_without_a_description_fails(folder):
    fm = frontmatter(DIR / "invalid" / folder / "SKILL.md")
    with pytest.raises(ValidationError):
        validate(fm, skill_schema())


def test_sha256sums_is_current():
    listed = {}
    for line in (DIR / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        digest, path = line.split("  ", 1)
        listed[path] = digest
    actual = {
        p.relative_to(DIR).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in DIR.rglob("*")
        if p.is_file() and p.name not in ("SHA256SUMS", ".gitattributes")
    }
    assert listed == actual
    assert list(listed) == sorted(listed)


@pytest.mark.parametrize(
    "path",
    [
        "/v0/registry/objects",
        "/v0/registry/objects/{object_type}/{name}",
        "/v0/registry/objects/{object_type}/{name}/files/{path}",
        "/v0/registry/archive",
    ],
)
def test_every_route_documents_the_refusal_for_a_limited_key(path):
    assert "403" in _spec()["paths"][path]["get"]["responses"]

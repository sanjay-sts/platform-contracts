"""The shared agent-card examples (profile v0.2): the card of each product is
valid, the three cards with no identity are refused, and the folder matches
its SHA256SUMS."""

import hashlib
import json

import pytest
from jsonschema import Draft202012Validator, ValidationError

from tests.test_harness import CONTRACTS_DIR, EXAMPLES_DIR

DIR = EXAMPLES_DIR / "agent-card"
VALID = ["oakling-agent.json", "drey-local-agent.json"]
REFUSED = ["no-x-platform.json", "no-identity.json", "blank-identity.json"]


def validator():
    schema = json.loads((CONTRACTS_DIR / "agent-card.schema.json").read_text(encoding="utf-8"))
    return Draft202012Validator(schema)


def load(name):
    return json.loads((DIR / name).read_text(encoding="utf-8"))


@pytest.mark.parametrize("name", VALID)
def test_card_of_each_product_is_valid(name):
    validator().validate(load(name))


@pytest.mark.parametrize("name", REFUSED)
def test_card_with_no_identity_is_refused(name):
    with pytest.raises(ValidationError) as refused:
        validator().validate(load(f"invalid/{name}"))
    assert "x-platform" in refused.value.message or "x-platform" in refused.value.absolute_path


@pytest.mark.parametrize("name", REFUSED)
def test_refused_card_differs_from_the_valid_one_only_in_its_identity(name):
    """So that it is the missing identity the schema refuses, nothing else."""
    card, good = load(f"invalid/{name}"), load("oakling-agent.json")
    card["x-platform"] = good["x-platform"]
    assert card == good


def test_the_v01_example_is_still_valid():
    validator().validate(json.loads((EXAMPLES_DIR / "agent-card.example.json").read_text(encoding="utf-8")))


def test_a_card_needs_an_address():
    card = load("oakling-agent.json")
    del card["supportedInterfaces"]
    with pytest.raises(ValidationError):
        validator().validate(card)
    card["url"] = "https://oakling.example.com/a2a/agents/agent-billing-3f9a1c"
    validator().validate(card)


def test_oakling_names_the_agent_its_address_ends_in():
    card = load("oakling-agent.json")
    assert card["supportedInterfaces"][0]["url"].endswith("/" + card["x-platform"]["identity_id"])


def test_files_match_sha256sums():
    listed = {}
    for line in (DIR / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        digest, path = line.split("  ", 1)
        listed[path] = digest
    found = {
        p.relative_to(DIR).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in DIR.rglob("*")
        if p.is_file() and p.name not in ("SHA256SUMS", ".gitattributes")
    }
    assert found == listed
    assert list(listed) == sorted(listed)

# A2A Agent-Card Profile (v0.2)

An agent says what it is in an A2A agent card. This profile is what the
platform adds on top of the upstream card, so that both products make cards
the other can read. Extra upstream fields are permitted and ignored by this
validation.

## Where the card is

At `<the agent's address>/.well-known/agent-card.json`. The server product
has one A2A 1.0 entrance for all its agents, so there the agent's address is
`<server>/a2a/agents/<agent id>` and the card is under it, not at the root of
the host. A client asks at the agent's own address.

## What the card holds

- `name`, `description`, `version`: required.
- The agent's address: `supportedInterfaces[].url` (A2A 1.0) or `url`
  (earlier A2A). One of the two is required. v0.1 required `url`.
- `description` is the **routing** description, used to decide whether a
  task should go to this agent, at most 1024 characters. It is never the
  agent's instruction / system prompt; conflating the two is a known
  anti-pattern.
- `x-platform.identity_id` is the id the registry knows the agent by: the
  subject of its workload identity (`workload-identity.md`). In the server
  product that is the agent's id, the same one its address ends in.
- `x-platform.tags` follow `tags.md`. A card carries the tags its producer
  holds for the agent; a producer that holds none sends an empty list. The
  intake namespaces (`risk`, `data`, `owner`, `env`) are mandatory at intake
  (`tags.md`), not on a card. A consumer MUST read a missing `risk` tag as
  "not known", never as `risk:readonly`.

## A card with no identity

A card with no `x-platform` block, or whose `identity_id` is missing, empty
or not a legal id, is not a platform card: it fails `agent-card.schema.json`.

- A product MUST refuse such a card where it came from the platform's own
  registry (a desktop that lists the server's agents). It MUST also refuse a
  card whose `identity_id` is not the id of the agent it asked for.
- A card of an agent a person added by its address may come from an engine
  that knows nothing of this platform. A product MAY use it, and then says
  that the card names no identity.

The identity-lookup endpoint is still not specified. Until it is, a consumer
compares `identity_id` with the id the registry listed, as above.

## Signatures

An A2A 1.0 card can carry signatures. A product that does not check them
MUST NOT show a signed card as trusted, and MUST NOT let a signature stand in
for a confirmation or an approval. Which keys to trust is not specified yet.

## Examples

`examples/agent-card/` holds a card made by each product and three cards
that must be refused. Each product keeps a byte-for-byte copy and tests
against it; see the README there.

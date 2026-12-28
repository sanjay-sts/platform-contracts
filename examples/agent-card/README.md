# Agent card examples (profile v0.2)

One set of files that both products test against. Each product keeps a
byte-for-byte copy of this folder and reads it in its own tests, so both
sides are held to the same bytes.

| File | What it is |
|---|---|
| `oakling-agent.json` | The card Oakling makes for an agent (A2A 1.0, address in `supportedInterfaces`). Oakling's test builds it again from the same record; Drey's test reads it with its A2A library |
| `drey-local-agent.json` | The card Drey makes for a local agent (address in `url`). Drey's test builds it again; Oakling's test checks it against the schema |
| `invalid/no-x-platform.json` | Must be refused: no `x-platform` block |
| `invalid/no-identity.json` | Must be refused: the block has no `identity_id` |
| `invalid/blank-identity.json` | Must be refused: `identity_id` is empty |
| `SHA256SUMS` | `sha256sum` lines for every other file here but `.gitattributes`, sorted by path |

The schema the cards are checked against is `contracts/agent-card.schema.json`;
a product copies it next to these files.

Copying: take the whole folder, `.gitattributes` included (it keeps git from
changing line endings on Windows, which would change the hashes). A product's
test should check its copy against `SHA256SUMS` and pin the sha256 of
`SHA256SUMS` itself.

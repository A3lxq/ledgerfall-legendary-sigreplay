# Ledgerfall Labs -- PointsBank

![banner](banner.jpeg)

**Difficulty: Legendary tier.** Seventh box of **Ledgerfall**, a new
8-tier blockchain/smart-contract security game -- a separate ladder
from [The Halcyon Protocol](https://github.com/A3lxq?tab=repositories&q=synnefo-)
series.

This box: a local Anvil (Foundry) devnet running `PointsBank.sol`. One
legitimate vendor payment has already been mined on-chain, authorized
by a signature with no nonce and no expiry. Pull that transaction's
calldata and resubmit it to `metaTransfer` as many times as the
payer's balance allows, then withdraw what you've accumulated. 10 real
flags, no decoys.

> "Every transaction that's ever been mined is public forever,
> including its full calldata." — see [`STORY.md`](STORY.md) for the
> full case file.

## Running it

This box is built and provisioned per-team by
[ctf-orchestrator](https://github.com/A3lxq/CTF-orchestrator) (Docker
backend) -- this repo holds the box's own source, which the
orchestrator pulls in as a git submodule under its own
`boxes-src/ledgerfall-legendary-sigreplay/`.

To build and run it standalone for testing (from this repo's root):
```bash
docker build -t ctf-boxes/ledgerfall-legendary-sigreplay:latest -f docker/Dockerfile .
docker run -d -e CTF_SECRET=<any-string> \
    -p 8545:8545 -p 8547:8547 -p 2222:22 \
    ctf-boxes/ledgerfall-legendary-sigreplay:latest
```

Then point any `web3.py`/Foundry client at `http://<host>:8545`, and
`curl http://<host>:8547/` for the banner (contract address, the
already-mined setup transaction's hash, ABI, source, and a set of
pre-funded dev accounts) and `curl http://<host>:8547/flags` for live
flag status.

## More

- [`STORY.md`](STORY.md) — the in-universe case file

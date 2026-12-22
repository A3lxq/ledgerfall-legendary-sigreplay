# Case File 7: PointsBank

Ledgerfall Labs built a meta-transaction relay so users without ETH for
gas could still move their points balance: sign the instruction
off-chain, hand the signature to anyone willing to pay the gas, and the
contract itself checks `ecrecover` agrees with whoever claims to be
paying. It's a reasonable design. The missing piece -- a nonce, binding
each signature to exactly one use -- is the kind of thing that only
matters the first time somebody keeps a copy of a transaction that
already succeeded.

Every transaction that's ever been mined is public forever, including
its full calldata. Wren Castellano doesn't need to steal anything to
get a working signature: Ledgerfall's own vendor-payment transaction,
already confirmed, already indexed, is sitting in the chain's own
history waiting to be resubmitted exactly as it was written the first
time -- with the same effect, every single time.

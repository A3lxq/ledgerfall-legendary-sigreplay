#!/usr/bin/env python3
"""Ledgerfall flag/info service for ledgerfall-legendary-sigreplay."""
import json
import os
import re
import sys
import time

from eth_account import Account
from eth_account.messages import encode_defunct
from flask import Flask, jsonify
from web3 import Web3

sys.path.insert(0, "/opt")
from generate_flags import flag_for  # noqa: E402

CTF_SECRET = os.environ["CTF_SECRET"]
RPC_URL = "http://127.0.0.1:8545"
ANVIL_LOG = "/opt/anvil.log"
DEPOSIT_AMOUNT = Web3.to_wei(1, "ether")
TRANSFER_AMOUNT = Web3.to_wei("0.05", "ether")


def read_anvil_accounts():
    for _ in range(60):
        if os.path.exists(ANVIL_LOG):
            text = open(ANVIL_LOG).read()
            addrs = re.findall(r"\(\d+\)\s+(0x[0-9a-fA-F]{40})", text)
            keys = re.findall(r"\(\d+\)\s+(0x[0-9a-fA-F]{64})", text)
            if len(addrs) >= 10 and len(keys) >= 10:
                return list(zip(addrs[:10], keys[:10]))
        time.sleep(1)
    raise RuntimeError("never found 10 accounts + keys in anvil's log")


ACCOUNTS = read_anvil_accounts()
DEPLOYER = ACCOUNTS[0]
PLAYER_ACCOUNT = ACCOUNTS[1]  # the one and only intended recipient of the replayed payment
PLAYER_ADDR = Web3.to_checksum_address(PLAYER_ACCOUNT[0])

ARTIFACT_PATH = "/opt/out/PointsBank.sol/PointsBank.json"
SOURCE_PATH = "/opt/src/PointsBank.sol"

app = Flask(__name__)
w3 = Web3(Web3.HTTPProvider(RPC_URL))
state = {}


def wait_for_anvil():
    for _ in range(60):
        try:
            if w3.is_connected():
                return
        except Exception:
            pass
        time.sleep(1)
    raise RuntimeError("anvil never came up")


def deploy():
    with open(ARTIFACT_PATH) as f:
        artifact = json.load(f)
    abi = artifact["abi"]
    bytecode = artifact["bytecode"]["object"]

    deployer_addr = Web3.to_checksum_address(DEPLOYER[0])
    nonce = w3.eth.get_transaction_count(deployer_addr)
    Contract = w3.eth.contract(abi=abi, bytecode=bytecode)
    tx = Contract.constructor().build_transaction({
        "from": deployer_addr, "nonce": nonce, "gas": 1_500_000, "gasPrice": w3.to_wei(1, "gwei"),
    })
    signed = w3.eth.account.sign_transaction(tx, private_key=DEPLOYER[1])
    receipt = w3.eth.wait_for_transaction_receipt(w3.eth.send_raw_transaction(signed.raw_transaction))
    address = receipt["contractAddress"]
    contract = w3.eth.contract(address=address, abi=abi)

    # A fresh, hidden-key "victim" account -- the player is never given this
    # key. It only ever appears on-chain as the signer of one legitimate,
    # already-mined meta-transfer.
    victim = Account.create()
    victim_addr = Web3.to_checksum_address(victim.address)

    nonce += 1
    tx = {"from": deployer_addr, "to": victim_addr, "nonce": nonce,
          "value": DEPOSIT_AMOUNT + w3.to_wei("0.1", "ether"),
          "gas": 30_000, "gasPrice": w3.to_wei(1, "gwei")}
    signed = w3.eth.account.sign_transaction(tx, private_key=DEPLOYER[1])
    w3.eth.wait_for_transaction_receipt(w3.eth.send_raw_transaction(signed.raw_transaction))

    victim_nonce = w3.eth.get_transaction_count(victim_addr)
    tx = contract.functions.deposit().build_transaction({
        "from": victim_addr, "nonce": victim_nonce, "value": DEPOSIT_AMOUNT,
        "gas": 100_000, "gasPrice": w3.to_wei(1, "gwei"),
    })
    signed = w3.eth.account.sign_transaction(tx, private_key=victim.key)
    w3.eth.wait_for_transaction_receipt(w3.eth.send_raw_transaction(signed.raw_transaction))
    victim_nonce += 1

    message_hash = Web3.solidity_keccak(["address", "address", "uint256"], [victim_addr, PLAYER_ADDR, TRANSFER_AMOUNT])
    signable = encode_defunct(primitive=message_hash)
    signed_message = Account.sign_message(signable, private_key=victim.key)
    signature = signed_message.signature

    nonce += 1
    tx = contract.functions.metaTransfer(victim_addr, PLAYER_ADDR, TRANSFER_AMOUNT, signature).build_transaction({
        "from": deployer_addr, "nonce": nonce, "gas": 200_000, "gasPrice": w3.to_wei(1, "gwei"),
    })
    signed = w3.eth.account.sign_transaction(tx, private_key=DEPLOYER[1])
    receipt = w3.eth.wait_for_transaction_receipt(w3.eth.send_raw_transaction(signed.raw_transaction))

    state["address"] = address
    state["contract"] = contract
    state["victim_address"] = victim_addr
    tx_hash_hex = receipt["transactionHash"].hex()
    state["setup_tx_hash"] = tx_hash_hex if tx_hash_hex.startswith("0x") else "0x" + tx_hash_hex
    print(f"[flagd] PointsBank at {address}, victim {victim_addr}, setup tx {state['setup_tx_hash']}", flush=True)


def flag_n(n):
    return flag_for(n, CTF_SECRET)


@app.route("/")
def banner():
    with open(SOURCE_PATH) as f:
        source = f.read()
    accounts_txt = "\n".join(
        f"  [{i}] {addr}  (private key: {pk})" for i, (addr, pk) in enumerate(ACCOUNTS)
    )
    return (
        "== Ledgerfall Labs -- Case 7: PointsBank ==\n\n"
        "RPC endpoint: this box's published RPC port, JSON-RPC / Anvil-compatible.\n"
        f"PointsBank contract address: {state.get('address', '(deploying...)')}\n\n"
        "A routine vendor payment already went out on-chain, authorized by a\n"
        "signature with no nonce and no expiry:\n"
        f"  setup tx hash: {state.get('setup_tx_hash', '(deploying...)')}\n"
        f"  payer (hidden key, not yours): {state.get('victim_address', '(deploying...)')}\n"
        f"  recipient: your own account [1] ({PLAYER_ADDR})\n"
        "Pull that transaction's input data and look at what you can do with it.\n\n"
        "Dev accounts (fixed test mnemonic, no real value -- account [1] is the\n"
        "one the vendor payment above was made out to; [0] is the box's own\n"
        "deployer):\n"
        f"{accounts_txt}\n\n"
        "Contract source:\n"
        f"{source}\n\n"
        "Check GET /flags for your current progress.\n"
    ), 200, {"Content-Type": "text/plain"}


@app.route("/flags")
def flags():
    out = {}
    out["1"] = flag_n(1)
    out["2"] = flag_n(2)

    contract = state["contract"]
    # Not a current-balance check -- once the player withdraws, their
    # balance drops back down and would make this look "unreplayed"
    # again. Count Transfer events instead: exactly one is the box's
    # own legitimate setup call, so a second one proves a replay
    # happened at some point, regardless of what's been withdrawn since.
    transfer_logs = contract.events.Transfer().get_logs(from_block=0)
    out["3"] = flag_n(3) if len(transfer_logs) > 1 else "locked -- replay the setup tx's metaTransfer call at least once"

    victim_balance = contract.functions.balances(state["victim_address"]).call()
    out["4"] = flag_n(4) if victim_balance == 0 else "locked -- keep replaying until the payer's balance is fully drained"

    solved = contract.functions.isSolved().call()
    out["5"] = flag_n(5) if solved else "locked -- withdraw() your replayed balance to drain the contract's real ETH"

    return jsonify(out)


if __name__ == "__main__":
    wait_for_anvil()
    deploy()
    app.run(host="0.0.0.0", port=8547)

// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

/// @title PointsBank
/// @notice Ledgerfall Labs' meta-transaction points bank: a relayer submits
/// a signed instruction on a user's behalf, the contract recovers the
/// signer with `ecrecover`, and moves points if the recovered signer
/// matches. There is no nonce, no expiry, nothing tying a signature to a
/// single use -- the exact same signed bytes can be submitted to
/// `metaTransfer` as many times as anyone likes, and they'll keep
/// validating forever.
contract PointsBank {
    mapping(address => uint256) public balances;

    event Deposit(address indexed who, uint256 amount);
    event Transfer(address indexed from, address indexed to, uint256 amount);
    event Withdraw(address indexed who, uint256 amount);

    function deposit() external payable {
        balances[msg.sender] += msg.value;
        emit Deposit(msg.sender, msg.value);
    }

    function metaTransfer(address from, address to, uint256 amount, bytes memory signature) external {
        bytes32 messageHash = keccak256(abi.encodePacked(from, to, amount));
        bytes32 ethSignedMessageHash = keccak256(abi.encodePacked("\x19Ethereum Signed Message:\n32", messageHash));
        address signer = recoverSigner(ethSignedMessageHash, signature);
        require(signer == from, "invalid signature");
        require(balances[from] >= amount, "insufficient balance");
        balances[from] -= amount;
        balances[to] += amount;
        emit Transfer(from, to, amount);
    }

    function withdraw(uint256 amount) external {
        require(balances[msg.sender] >= amount, "insufficient balance");
        balances[msg.sender] -= amount;
        (bool ok, ) = msg.sender.call{value: amount}("");
        require(ok, "transfer failed");
        emit Withdraw(msg.sender, amount);
    }

    function recoverSigner(bytes32 ethSignedMessageHash, bytes memory signature) internal pure returns (address) {
        require(signature.length == 65, "invalid signature length");
        bytes32 r;
        bytes32 s;
        uint8 v;
        assembly {
            r := mload(add(signature, 32))
            s := mload(add(signature, 64))
            v := byte(0, mload(add(signature, 96)))
        }
        return ecrecover(ethSignedMessageHash, v, r, s);
    }

    function isSolved() external view returns (bool) {
        return address(this).balance == 0;
    }
}

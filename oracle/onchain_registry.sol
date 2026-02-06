// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/**
 * @title PredictiveRouterOnchainRegistry
 * @notice Optional on-chain registry for miner health and routing eligibility.
 *
 * For the demo this contract is not deployed or called from Python,
 * but represents how an on-chain, auditable view of miner state could look.
 */
contract PredictiveRouterOnchainRegistry {
    struct MinerState {
        uint256 healthScore; // 0 - 100
        bool eligible;
        uint256 lastUpdated;
    }

    mapping(address => MinerState) public miners;
    address public owner;

    event MinerUpdated(
        address indexed miner,
        uint256 healthScore,
        bool eligible,
        uint256 timestamp
    );

    modifier onlyOwner() {
        require(msg.sender == owner, "not owner");
        _;
    }

    constructor() {
        owner = msg.sender;
    }

    function setMinerState(
        address miner,
        uint256 healthScore,
        bool eligible
    ) external onlyOwner {
        require(healthScore <= 100, "score too high");
        miners[miner] = MinerState({
            healthScore: healthScore,
            eligible: eligible,
            lastUpdated: block.timestamp
        });
        emit MinerUpdated(miner, healthScore, eligible, block.timestamp);
    }
}


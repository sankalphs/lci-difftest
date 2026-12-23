// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

library Math {
    /// Share of `amount` in basis points, rounded up.
    function feeUp(uint256 amount, uint256 bps) internal pure returns (uint256) {
        return (amount * bps + 9999) / 10000;
    }
}

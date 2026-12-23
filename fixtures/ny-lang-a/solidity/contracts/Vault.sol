// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import {Math} from "./Math.sol";

contract Vault {
    mapping(address => uint256) public balanceOf;
    uint256 public immutable feeBps;
    event Withdrawn(address indexed who, uint256 amount, uint256 fee);

    constructor(uint256 bps) { feeBps = bps; }

    function deposit() external payable { balanceOf[msg.sender] += msg.value; }

    function quote(uint256 amount) public view returns (uint256) { return Math.feeUp(amount, feeBps); }

    function withdraw(uint256 amount) external {
        balanceOf[msg.sender] -= amount;
        uint256 fee = quote(amount);
        emit Withdrawn(msg.sender, amount, fee);
        (bool ok, ) = msg.sender.call{value: amount - fee}("");
        require(ok, "transfer failed");
    }
}

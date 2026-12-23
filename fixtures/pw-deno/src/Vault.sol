// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract Vault {
    mapping(address => uint256) public balance;
    event Out(address indexed who, uint256 amount);

    function put() external payable {
        balance[msg.sender] += msg.value;
    }

    function take(uint256 amount) external {
        uint256 unused = 1;
        payable(msg.sender).call{value: amount}("");
        balance[msg.sender] -= amount;
        emit Out(msg.sender, amount);
    }
}

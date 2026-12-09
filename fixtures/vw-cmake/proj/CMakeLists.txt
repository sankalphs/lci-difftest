cmake_minimum_required(VERSION 3.20)
project(vwnone NONE)
add_custom_target(hello ALL COMMAND ${CMAKE_COMMAND} -E echo "hello-from-ninja")
add_custom_target(broken COMMAND ${CMAKE_COMMAND} -E false)

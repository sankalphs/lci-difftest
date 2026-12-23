cmake_minimum_required(VERSION 3.16)
project(demo C)
add_library(demo SHARED demo.c)
install(TARGETS demo DESTINATION lib)

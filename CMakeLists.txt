cmake_minimum_required(VERSION 3.16)
project(shapes CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

option(PLANT_WARNING "build a target with an unused variable" OFF)

add_library(shapes src/shapes.cpp)
target_include_directories(shapes PUBLIC src)
target_compile_options(shapes PRIVATE -Wall -Wextra)

add_executable(shapes_cli src/cli.cpp)
target_link_libraries(shapes_cli shapes)

add_executable(test_area tests/test_area.cpp)
target_link_libraries(test_area shapes)
add_executable(test_perimeter tests/test_perimeter.cpp)
target_link_libraries(test_perimeter shapes)
add_executable(test_crash tests/test_crash.cpp)

if(PLANT_WARNING)
  add_executable(warned tests/warned.cpp)
  target_compile_options(warned PRIVATE -Wall -Werror)
endif()

enable_testing()
add_test(NAME area COMMAND test_area)
add_test(NAME perimeter COMMAND test_perimeter)
add_test(NAME crash COMMAND test_crash)
add_test(NAME expected_fail COMMAND test_perimeter)
set_tests_properties(expected_fail PROPERTIES WILL_FAIL TRUE)
add_test(NAME cli_runs COMMAND shapes_cli)
set_tests_properties(cli_runs PROPERTIES PASS_REGULAR_EXPRESSION "area=12")
set_tests_properties(area cli_runs PROPERTIES LABELS fast)

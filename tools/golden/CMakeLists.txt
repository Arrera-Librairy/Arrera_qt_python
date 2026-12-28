cmake_minimum_required(VERSION 3.16)
project(arrera_qt_golden LANGUAGES CXX)

find_package(Qt6 REQUIRED COMPONENTS Core Gui Widgets)

# find_package(arrera_qt) échoue après installation (voir PORTING.md) : on intègre les sources.
add_subdirectory(../../upstream/cpp arrera_qt)

add_executable(golden main.cpp)
target_link_libraries(golden PRIVATE Arrera::Qt)

cmake_minimum_required(VERSION 3.16)
project(arrera_qt_golden LANGUAGES CXX)

find_package(Qt6 REQUIRED COMPONENTS Core Gui Widgets)

# find_package(arrera_qt) échoue après installation (voir PORTING.md) : on intègre les sources.
set(ARRERA_QT_CPP_DIR "${CMAKE_CURRENT_SOURCE_DIR}/../../../arrera_qt" CACHE PATH "Sources C++ d'arrera_qt")
add_subdirectory(${ARRERA_QT_CPP_DIR} arrera_qt)

add_executable(golden main.cpp)
target_link_libraries(golden PRIVATE Arrera::Qt)

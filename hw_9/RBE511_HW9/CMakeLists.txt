cmake_minimum_required(VERSION 3.8.0)
project(RBE511_HW9 C CXX)

# Compile in Release by default
if(CMAKE_BUILD_TYPE STREQUAL "")
  set(CMAKE_BUILD_TYPE "RelWithDebInfo" CACHE STRING "Choose the type of build, options are: None Debug Release RelWithDebInfo MinSizeRel ..." FORCE)
endif(CMAKE_BUILD_TYPE STREQUAL "")

# Use C99 for the algorithms and C++17 for the ARGoS/Buzz glue
set(CMAKE_C_STANDARD 99)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

# Find the ARGoS package
find_package(ARGoS REQUIRED)
include_directories(${CMAKE_SOURCE_DIR}/src ${ARGOS_INCLUDE_DIRS})
link_directories(${ARGOS_LIBRARY_DIR})
link_libraries(${ARGOS_LDFLAGS})

# Find Buzz
find_package(Buzz REQUIRED)
include_directories(${BUZZ_C_INCLUDE_DIR})

# One library with the algorithms (C), the controller and the loop functions
add_library(hw9 SHARED
  src/halfplane.h src/halfplane.c
  src/neighbor.h
  src/orca.h      src/orca.c
  src/cbf.h       src/cbf.c
  src/nav_sensing.h        src/nav_sensing.cpp
  src/nav_controller.h     src/nav_controller.cpp
  src/nav_loop_functions.h src/nav_loop_functions.cpp)
target_link_libraries(hw9
  ${BUZZ_LIBRARY}
  argos3core_simulator
  argos3plugin_simulator_dynamics2d
  argos3plugin_simulator_entities
  argos3plugin_simulator_footbot
  argos3plugin_simulator_genericrobot
  argos3plugin_simulator_media
  argos3plugin_simulator_qtopengl
  argos3plugin_simulator_buzz)

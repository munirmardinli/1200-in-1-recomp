cmake_minimum_required(VERSION 3.20)
project(In1200Recomp C CXX)

set(CMAKE_C_STANDARD 11)
set(CMAKE_CXX_STANDARD 17)

set(NESRECOMP_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/nesrecomp" CACHE PATH "NESRecomp engine checkout")
set(NESRECOMP_GAME_VERSION "0.1.3" CACHE STRING "Game release version")

# Mapper 227 is not in upstream NESRecomp. Apply the local board patch once.
set(_mapper_src "${NESRECOMP_ROOT}/runner/cyc/hw_mapper.c")
file(READ "${_mapper_src}" _mapper_text)
if(NOT _mapper_text MATCHES "multicart227_write")
  find_package(Git REQUIRED)
  # Apply from the NESRecomp tree. `git apply --directory` rejects the absolute
  # kit path used on the first start, including ~/Library/Application Support.
  execute_process(
    COMMAND "${GIT_EXECUTABLE}" apply
            "${CMAKE_CURRENT_SOURCE_DIR}/patches/mapper-227.patch"
    WORKING_DIRECTORY "${NESRECOMP_ROOT}"
    RESULT_VARIABLE _mapper_patch
    ERROR_VARIABLE _mapper_patch_err)
  if(NOT _mapper_patch EQUAL 0)
    message(FATAL_ERROR "Could not apply patches/mapper-227.patch:\n${_mapper_patch_err}")
  endif()
endif()

set(NESRECOMP_ROM "" CACHE FILEPATH "Original 1200-in-1 ROM, not distributed")
if(NOT NESRECOMP_ROM)
  file(GLOB _local_roms
    "${CMAKE_CURRENT_SOURCE_DIR}/game/*.nes"
    "${CMAKE_CURRENT_SOURCE_DIR}/game/*.NES"
    "${CMAKE_CURRENT_SOURCE_DIR}/game/*[[]*[]].nes")
  list(LENGTH _local_roms _local_rom_count)
  if(_local_rom_count GREATER 0)
    list(GET _local_roms 0 NESRECOMP_ROM)
  endif()
endif()
if(NOT EXISTS "${NESRECOMP_ROM}")
  message(FATAL_ERROR "Set NESRECOMP_ROM to your own 1200-in-1 .nes dump")
endif()

find_package(Python3 3.11 REQUIRED COMPONENTS Interpreter)
execute_process(
  COMMAND "${Python3_EXECUTABLE}" "${CMAKE_CURRENT_SOURCE_DIR}/tools/verify_rom.py"
          --rom "${NESRECOMP_ROM}"
  RESULT_VARIABLE _rom_result)
if(NOT _rom_result EQUAL 0)
  message(FATAL_ERROR "This build requires the 1200-in-1 mapper 227 dump")
endif()
set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS
  "${CMAKE_CURRENT_SOURCE_DIR}/tools/verify_rom.py" "${NESRECOMP_ROM}")

include("${NESRECOMP_ROOT}/runner/cyc/project.cmake")
nesrecomp_add_cycle_game(In1200Recomp
  ROM "${NESRECOMP_ROM}"
  GAME_CONFIG "${CMAKE_CURRENT_SOURCE_DIR}/game.toml"
  GAME_ID "1200-in-1"
  PLAYERS 2
  REGION NTSC
  HOST_EXTRAS "${CMAKE_CURRENT_SOURCE_DIR}/src/host_extras.c")

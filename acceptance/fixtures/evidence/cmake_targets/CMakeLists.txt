# NEXT turns on the second release: the public library starts to link an
# internal target and gets an option that changes the size of its enums.
cmake_minimum_required(VERSION 3.23)
project(lab C)
option(NEXT "build the next release" OFF)
add_library(helper STATIC src/helper.c)
set_target_properties(helper PROPERTIES POSITION_INDEPENDENT_CODE ON)
add_library(api SHARED src/api.c)
target_sources(api PUBLIC FILE_SET HEADERS BASE_DIRS include FILES include/api.h)
target_compile_options(api PRIVATE -g)
if(NEXT)
  target_link_libraries(api PRIVATE helper)
  target_compile_options(api PRIVATE -fshort-enums)
endif()

cmake_minimum_required(VERSION 3.20)
project(cogos VERSION 0.1.0 LANGUAGES C)

set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_C_EXTENSIONS OFF)

set(COGOS_SANITIZER "none" CACHE STRING "Sanitizer set: none, address-undefined, or thread")
set_property(CACHE COGOS_SANITIZER PROPERTY STRINGS none address-undefined thread)

if(CMAKE_C_COMPILER_ID MATCHES "GNU|Clang")
    add_compile_options(-Wall -Wextra -Wconversion -Wshadow -Werror)
elseif(MSVC)
    add_compile_options(/W4 /WX)
endif()

if(COGOS_SANITIZER STREQUAL "address-undefined")
    if(NOT CMAKE_C_COMPILER_ID MATCHES "GNU|Clang")
        message(FATAL_ERROR "Address/undefined sanitizers require GCC or Clang")
    endif()
    add_compile_options(-fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer)
    add_link_options(-fsanitize=address,undefined -fno-sanitize-recover=all)
elseif(COGOS_SANITIZER STREQUAL "thread")
    if(NOT CMAKE_C_COMPILER_ID MATCHES "GNU|Clang")
        message(FATAL_ERROR "ThreadSanitizer requires GCC or Clang")
    endif()
    add_compile_options(-fsanitize=thread -fno-omit-frame-pointer)
    add_link_options(-fsanitize=thread)
elseif(NOT COGOS_SANITIZER STREQUAL "none")
    message(FATAL_ERROR "Unsupported COGOS_SANITIZER: ${COGOS_SANITIZER}")
endif()

enable_testing()

add_library(cogos_core
    core/estimation/ewma.c
    core/estimation/rls.c
    core/num/safe_math.c
)
target_include_directories(cogos_core PUBLIC ${PROJECT_SOURCE_DIR})
if(UNIX)
    target_link_libraries(cogos_core PUBLIC m)
endif()

add_library(cogos_adapters
    adapters/linux/psi_observer.c
)
target_include_directories(cogos_adapters PUBLIC ${PROJECT_SOURCE_DIR})
target_link_libraries(cogos_adapters PUBLIC cogos_core)

add_executable(cogosd apps/cogosd.c)
target_include_directories(cogosd PRIVATE ${PROJECT_SOURCE_DIR})
target_link_libraries(cogosd PRIVATE cogos_core cogos_adapters)

add_executable(cg_safe_math_test tests/unit/safe_math_test.c)
target_include_directories(cg_safe_math_test PRIVATE ${PROJECT_SOURCE_DIR})
target_link_libraries(cg_safe_math_test PRIVATE cogos_core)
add_test(NAME safe_math COMMAND cg_safe_math_test)

add_executable(cg_ewma_test tests/unit/ewma_test.c)
target_include_directories(cg_ewma_test PRIVATE ${PROJECT_SOURCE_DIR})
target_link_libraries(cg_ewma_test PRIVATE cogos_core)
add_test(NAME ewma COMMAND cg_ewma_test)

add_executable(cg_rls_test tests/unit/rls_test.c)
target_include_directories(cg_rls_test PRIVATE ${PROJECT_SOURCE_DIR})
target_link_libraries(cg_rls_test PRIVATE cogos_core)
add_test(NAME rls COMMAND cg_rls_test)

add_executable(cg_psi_observer_test tests/unit/psi_observer_test.c)
target_include_directories(cg_psi_observer_test PRIVATE ${PROJECT_SOURCE_DIR})
target_link_libraries(cg_psi_observer_test PRIVATE cogos_adapters)
add_test(NAME psi_observer COMMAND cg_psi_observer_test)

foreach(test_target IN ITEMS cg_safe_math_test cg_ewma_test cg_rls_test cg_psi_observer_test)
    if(MSVC)
        target_compile_options(${test_target} PRIVATE /UNDEBUG)
    elseif(CMAKE_C_COMPILER_ID MATCHES "GNU|Clang")
        target_compile_options(${test_target} PRIVATE -UNDEBUG)
    endif()
endforeach()
add_test(
    NAME core_include_policy
    COMMAND ${CMAKE_COMMAND}
        -DCOGOS_SOURCE_DIR=${PROJECT_SOURCE_DIR}
        -P ${PROJECT_SOURCE_DIR}/cmake/check_core_includes.cmake
)

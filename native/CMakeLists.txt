cmake_minimum_required(VERSION 3.22)
project(kirschtal LANGUAGES C CXX)
# Strip the local checkout path from __FILE__ in the extension and its dependencies.
if(CMAKE_CXX_COMPILER_ID MATCHES "Clang|GNU")
    cmake_path(GET CMAKE_CURRENT_SOURCE_DIR PARENT_PATH checkout_dir)
    add_compile_options("-ffile-prefix-map=${checkout_dir}=.")
endif()
# 4.7 is the latest ABI bundled with 10.0.0 and works on 4.8.
set(GODOTCPP_API_VERSION "4.7" CACHE STRING "")
set(GODOTCPP_TARGET "template_release" CACHE STRING "")
set(GODOTCPP_BUILD_PROFILE "${CMAKE_CURRENT_SOURCE_DIR}/profile.json" CACHE PATH "")
add_subdirectory(../.tools/godot-cpp godot-cpp)
set(BUILD_SHARED_LIBS OFF)
set(CMAKE_POSITION_INDEPENDENT_CODE ON)
set(CMAKE_C_VISIBILITY_PRESET hidden)
set(SECP256K1_ENABLE_MODULE_MUSIG OFF)
set(SECP256K1_ENABLE_MODULE_ELLSWIFT OFF)
set(SECP256K1_ENABLE_MODULE_SILENTPAYMENTS OFF)
set(SECP256K1_ENABLE_API_VISIBILITY_ATTRIBUTES OFF)
add_subdirectory(../.tools/secp256k1 secp256k1 EXCLUDE_FROM_ALL)
set(monocypher "${CMAKE_CURRENT_SOURCE_DIR}/../.tools/Monocypher/src")
set(mbedtls "${CMAKE_CURRENT_SOURCE_DIR}/../.tools/mbedtls")
file(STRINGS mbedtls.sources pake_sources)
list(TRANSFORM pake_sources PREPEND "${mbedtls}/library/")
add_library(kirschtal SHARED register_types.cpp voxels.cpp routes.cpp nostr_crypto.cpp game_pake.cpp lan_interfaces.cpp
    "${monocypher}/monocypher.c" ${pake_sources})
target_compile_definitions(kirschtal PRIVATE MBEDTLS_CONFIG_FILE="pake_config.h")
target_include_directories(kirschtal PRIVATE "${monocypher}" "${mbedtls}/include" "${CMAKE_CURRENT_SOURCE_DIR}")
target_link_libraries(kirschtal PRIVATE godot-cpp secp256k1)
if(WIN32)
    target_link_libraries(kirschtal PRIVATE iphlpapi ws2_32)
endif()
target_compile_features(kirschtal PRIVATE cxx_std_17)
set(bin "${CMAKE_CURRENT_SOURCE_DIR}/../game/terrain/bin")
set_target_properties(kirschtal PROPERTIES
    PREFIX "lib"
    LIBRARY_OUTPUT_DIRECTORY "$<1:${bin}>"
    RUNTIME_OUTPUT_DIRECTORY "$<1:${bin}>"
    CXX_VISIBILITY_PRESET hidden
)

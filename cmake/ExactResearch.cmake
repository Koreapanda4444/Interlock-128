add_executable(research_oracle research/common/batch_oracle.c)
target_compile_definitions(research_oracle PRIVATE INTERLOCK_TESTING)
target_include_directories(research_oracle PRIVATE src)
target_link_libraries(research_oracle PRIVATE interlock_testcore)
set(INTERLOCK_EXACT_COMMAND ${Python3_EXECUTABLE} ${CMAKE_CURRENT_SOURCE_DIR}/research/experiments/reduced_round_suite.py
    --source ${CMAKE_CURRENT_SOURCE_DIR} --driver $<TARGET_FILE:research_oracle>)
add_custom_target(research-exact-smoke COMMAND ${INTERLOCK_EXACT_COMMAND} --profile smoke
    --work ${CMAKE_CURRENT_BINARY_DIR}/research-exact-smoke DEPENDS research_oracle VERBATIM)
add_custom_target(research-exact-full COMMAND ${INTERLOCK_EXACT_COMMAND} --profile full
    --work ${CMAKE_CURRENT_BINARY_DIR}/research-exact-full DEPENDS research_oracle VERBATIM)
if(MSVC)
  target_compile_options(research_oracle PRIVATE /W4)
else()
  target_compile_options(research_oracle PRIVATE -Wall -Wextra -Wpedantic -Wconversion)
endif()
if(BUILD_TESTING)
  add_test(NAME research_oracle COMMAND ${Python3_EXECUTABLE}
      ${CMAKE_CURRENT_SOURCE_DIR}/tests/research/test_oracle.py --driver $<TARGET_FILE:research_oracle>)
  set_tests_properties(research_oracle PROPERTIES TIMEOUT 120)
  add_test(NAME exact_frozen_baseline COMMAND ${Python3_EXECUTABLE}
      ${CMAKE_CURRENT_SOURCE_DIR}/research/evidence/verify_baseline.py --source ${CMAKE_CURRENT_SOURCE_DIR})
  add_test(NAME exact_foundation COMMAND ${Python3_EXECUTABLE}
      ${CMAKE_CURRENT_SOURCE_DIR}/tests/research/test_foundation.py --driver $<TARGET_FILE:research_oracle>)
  set_tests_properties(exact_foundation PROPERTIES TIMEOUT 60)
endif()
if(BUILD_TESTING)
  add_test(NAME exact_bitvectors COMMAND ${Python3_EXECUTABLE}
      ${CMAKE_CURRENT_SOURCE_DIR}/tests/research/test_model.py --driver $<TARGET_FILE:research_oracle>)
  set_tests_properties(exact_bitvectors PROPERTIES TIMEOUT 120)
  add_test(NAME exact_families COMMAND ${Python3_EXECUTABLE}
      ${CMAKE_CURRENT_SOURCE_DIR}/tests/research/test_families.py)
endif()

if(BUILD_TESTING)
  add_test(NAME exact_differential_events COMMAND ${Python3_EXECUTABLE} ${CMAKE_CURRENT_SOURCE_DIR}/tests/research/test_differential.py)
endif()
if(BUILD_TESTING)
  add_test(NAME exact_confirmation_controls COMMAND ${Python3_EXECUTABLE}
      ${CMAKE_CURRENT_SOURCE_DIR}/tests/research/test_confirmation.py)
endif()
if(BUILD_TESTING)
  add_test(NAME exact_linear_controls COMMAND ${Python3_EXECUTABLE}
      ${CMAKE_CURRENT_SOURCE_DIR}/tests/research/test_linear.py)
endif()
if(BUILD_TESTING)
  add_test(NAME exact_attacker_boundary COMMAND ${Python3_EXECUTABLE}
      ${CMAKE_CURRENT_SOURCE_DIR}/tests/research/test_attacks.py --driver $<TARGET_FILE:research_oracle>)
endif()
if(BUILD_TESTING)
  add_test(NAME exact_full_round_gates COMMAND ${Python3_EXECUTABLE}
      ${CMAKE_CURRENT_SOURCE_DIR}/tests/research/test_gates.py)
endif()
if(BUILD_TESTING)
  add_test(NAME exact_independent_predicates COMMAND ${Python3_EXECUTABLE}
      ${CMAKE_CURRENT_SOURCE_DIR}/tests/research/test_independent.py)
  add_test(NAME exact_evidence_integrity COMMAND ${Python3_EXECUTABLE}
      ${CMAKE_CURRENT_SOURCE_DIR}/tests/research/test_reporting.py)
endif()

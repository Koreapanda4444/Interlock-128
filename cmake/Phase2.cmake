add_executable(phase2_oracle research/phase2/batch_oracle.c)
target_compile_definitions(phase2_oracle PRIVATE INTERLOCK_TESTING)
target_include_directories(phase2_oracle PRIVATE src)
target_link_libraries(phase2_oracle PRIVATE interlock_testcore)
set(INTERLOCK_PHASE2_COMMAND ${Python3_EXECUTABLE} ${CMAKE_CURRENT_SOURCE_DIR}/research/phase2/run.py
    --source ${CMAKE_CURRENT_SOURCE_DIR} --driver $<TARGET_FILE:phase2_oracle>)
add_custom_target(phase2-smoke COMMAND ${INTERLOCK_PHASE2_COMMAND} --profile smoke
    --work ${CMAKE_CURRENT_BINARY_DIR}/phase2-smoke DEPENDS phase2_oracle VERBATIM)
add_custom_target(phase2-full COMMAND ${INTERLOCK_PHASE2_COMMAND} --profile full
    --work ${CMAKE_CURRENT_BINARY_DIR}/phase2-full DEPENDS phase2_oracle VERBATIM)
if(MSVC)
  target_compile_options(phase2_oracle PRIVATE /W4)
else()
  target_compile_options(phase2_oracle PRIVATE -Wall -Wextra -Wpedantic -Wconversion)
endif()
if(BUILD_TESTING)
  add_test(NAME phase2_oracle COMMAND ${Python3_EXECUTABLE}
      ${CMAKE_CURRENT_SOURCE_DIR}/research/phase2/test_oracle.py --driver $<TARGET_FILE:phase2_oracle>)
  set_tests_properties(phase2_oracle PROPERTIES TIMEOUT 120)
  add_test(NAME phase2_frozen_baseline COMMAND ${Python3_EXECUTABLE}
      ${CMAKE_CURRENT_SOURCE_DIR}/research/phase2/baseline.py --source ${CMAKE_CURRENT_SOURCE_DIR})
  add_test(NAME phase2_foundation COMMAND ${Python3_EXECUTABLE}
      ${CMAKE_CURRENT_SOURCE_DIR}/research/phase2/test_foundation.py --driver $<TARGET_FILE:phase2_oracle>)
  set_tests_properties(phase2_foundation PROPERTIES TIMEOUT 60)
endif()
if(BUILD_TESTING)
  add_test(NAME phase2_bitvectors COMMAND ${Python3_EXECUTABLE}
      ${CMAKE_CURRENT_SOURCE_DIR}/research/phase2/test_model.py --driver $<TARGET_FILE:phase2_oracle>)
  set_tests_properties(phase2_bitvectors PROPERTIES TIMEOUT 120)
  add_test(NAME phase2_families COMMAND ${Python3_EXECUTABLE}
      ${CMAKE_CURRENT_SOURCE_DIR}/research/phase2/test_families.py)
endif()

if(BUILD_TESTING)
  add_test(NAME phase2_differential_events COMMAND ${Python3_EXECUTABLE} ${CMAKE_CURRENT_SOURCE_DIR}/research/phase2/test_differential.py)
endif()
if(BUILD_TESTING)
  add_test(NAME phase2_confirmation_controls COMMAND ${Python3_EXECUTABLE}
      ${CMAKE_CURRENT_SOURCE_DIR}/research/phase2/test_confirmation.py)
endif()
if(BUILD_TESTING)
  add_test(NAME phase2_linear_controls COMMAND ${Python3_EXECUTABLE}
      ${CMAKE_CURRENT_SOURCE_DIR}/research/phase2/test_linear.py)
endif()
if(BUILD_TESTING)
  add_test(NAME phase2_attacker_boundary COMMAND ${Python3_EXECUTABLE}
      ${CMAKE_CURRENT_SOURCE_DIR}/research/phase2/test_attacks.py --driver $<TARGET_FILE:phase2_oracle>)
endif()
if(BUILD_TESTING)
  add_test(NAME phase2_full_round_gates COMMAND ${Python3_EXECUTABLE}
      ${CMAKE_CURRENT_SOURCE_DIR}/research/phase2/test_gates.py)
endif()
if(BUILD_TESTING)
  add_test(NAME phase2_independent_predicates COMMAND ${Python3_EXECUTABLE}
      ${CMAKE_CURRENT_SOURCE_DIR}/research/phase2/test_independent.py)
  add_test(NAME phase2_evidence_integrity COMMAND ${Python3_EXECUTABLE}
      ${CMAKE_CURRENT_SOURCE_DIR}/research/phase2/test_reporting.py)
endif()

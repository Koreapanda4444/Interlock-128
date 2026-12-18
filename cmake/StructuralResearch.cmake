if(NOT TARGET research_oracle)
  add_executable(research_oracle research/common/batch_oracle.c)
  target_compile_definitions(research_oracle PRIVATE INTERLOCK_TESTING)
  target_include_directories(research_oracle PRIVATE src)
  target_link_libraries(research_oracle PRIVATE interlock_testcore)
endif()
set(INTERLOCK_STRUCTURE_COMMAND ${Python3_EXECUTABLE} ${CMAKE_CURRENT_SOURCE_DIR}/research/experiments/structure_suite.py --driver $<TARGET_FILE:research_oracle>)
add_custom_target(research-structure-smoke COMMAND ${INTERLOCK_STRUCTURE_COMMAND} --profile smoke --work ${CMAKE_CURRENT_BINARY_DIR}/research-structure-smoke DEPENDS research_oracle VERBATIM)
add_custom_target(research-structure-full COMMAND ${INTERLOCK_STRUCTURE_COMMAND} --profile full --work ${CMAKE_CURRENT_BINARY_DIR}/research-structure-full DEPENDS research_oracle VERBATIM)
add_custom_target(research-structure-verify
  COMMAND ${Python3_EXECUTABLE} ${CMAKE_CURRENT_SOURCE_DIR}/research/evidence/verify_structure.py
  COMMAND ${Python3_EXECUTABLE} ${CMAKE_CURRENT_SOURCE_DIR}/research/evidence/verify_queries.py --work ${CMAKE_CURRENT_BINARY_DIR}/research-structure-smoke --if-present
  COMMAND ${Python3_EXECUTABLE} ${CMAKE_CURRENT_SOURCE_DIR}/research/evidence/verify_queries.py --work ${CMAKE_CURRENT_BINARY_DIR}/research-structure-full --if-present VERBATIM)
if(BUILD_TESTING)
  foreach(mode relations models integrity)
    add_test(NAME structural_${mode} COMMAND ${Python3_EXECUTABLE} ${CMAKE_CURRENT_SOURCE_DIR}/tests/research/test_structure_controls.py --mode ${mode})
    set_tests_properties(structural_${mode} PROPERTIES TIMEOUT 120)
  endforeach()
  if(NOT CRYPTO_ENABLE_SANITIZERS)
    # The supervised worker's virtual-address ceiling conflicts with ASan's
    # shadow reservation. C oracle sanitization is covered by the frozen tests.
    add_test(NAME structural_smoke_integrity COMMAND ${Python3_EXECUTABLE} ${CMAKE_CURRENT_SOURCE_DIR}/tests/research/test_structure_smoke.py --driver $<TARGET_FILE:research_oracle> --parent ${CMAKE_CURRENT_BINARY_DIR})
    set_tests_properties(structural_smoke_integrity PROPERTIES TIMEOUT 150)
  endif()
endif()

if(NOT TARGET phase2_oracle)
  add_executable(phase2_oracle research/phase2/batch_oracle.c)
  target_compile_definitions(phase2_oracle PRIVATE INTERLOCK_TESTING)
  target_include_directories(phase2_oracle PRIVATE src)
  target_link_libraries(phase2_oracle PRIVATE interlock_testcore)
endif()
set(P3_RUN ${Python3_EXECUTABLE} ${CMAKE_CURRENT_SOURCE_DIR}/research/phase3/run.py --driver $<TARGET_FILE:phase2_oracle>)
add_custom_target(phase3-smoke COMMAND ${P3_RUN} --profile smoke --work ${CMAKE_CURRENT_BINARY_DIR}/phase3-smoke DEPENDS phase2_oracle VERBATIM)
add_custom_target(phase3-full COMMAND ${P3_RUN} --profile full --work ${CMAKE_CURRENT_BINARY_DIR}/phase3-full DEPENDS phase2_oracle VERBATIM)
add_custom_target(phase3-verify
  COMMAND ${Python3_EXECUTABLE} ${CMAKE_CURRENT_SOURCE_DIR}/research/phase3/verify.py --records ${CMAKE_CURRENT_SOURCE_DIR}/research/phase3/results
  COMMAND ${Python3_EXECUTABLE} ${CMAKE_CURRENT_SOURCE_DIR}/research/phase3/verify_archives.py --work ${CMAKE_CURRENT_BINARY_DIR}/phase3-smoke --if-present
  COMMAND ${Python3_EXECUTABLE} ${CMAKE_CURRENT_SOURCE_DIR}/research/phase3/verify_archives.py --work ${CMAKE_CURRENT_BINARY_DIR}/phase3-full --if-present VERBATIM)
if(BUILD_TESTING)
  foreach(mode relations models integrity)
    add_test(NAME phase3_${mode} COMMAND ${Python3_EXECUTABLE} ${CMAKE_CURRENT_SOURCE_DIR}/research/phase3/test_controls.py --mode ${mode})
    set_tests_properties(phase3_${mode} PROPERTIES TIMEOUT 120)
  endforeach()
  if(NOT CRYPTO_ENABLE_SANITIZERS)
    # The supervised worker's virtual-address ceiling conflicts with ASan's
    # shadow reservation. C oracle sanitization is covered by the frozen tests.
    add_test(NAME phase3_smoke_integrity COMMAND ${Python3_EXECUTABLE} ${CMAKE_CURRENT_SOURCE_DIR}/research/phase3/test_smoke.py --driver $<TARGET_FILE:phase2_oracle> --parent ${CMAKE_CURRENT_BINARY_DIR})
    set_tests_properties(phase3_smoke_integrity PROPERTIES TIMEOUT 150)
  endif()
endif()

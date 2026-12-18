
# The umbrella header brings both dai::AprilTag and dai::node::AprilTag into scope.
set_source_files_properties(src/pipeline/node/AprilTagBindings.cpp PROPERTIES SKIP_PRECOMPILE_HEADERS ON)
target_precompile_headers(depthai PRIVATE <pybind11_common.hpp> <depthai/depthai.hpp>)
target_precompile_headers(depthai-core PRIVATE "$<$<COMPILE_LANGUAGE:CXX>:<depthai/depthai.hpp$<ANGLE-R>>")

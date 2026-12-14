from google.genai import types
from functions.get_files_info import schema_get_files_info, get_files_info
from functions.get_file_content import schema_get_file_content, get_file_content
from functions.run_python_file import schema_run_python_file, run_python_file
from functions.write_file import schema_write_file, write_file
from collections.abc import Callable

# Define the available tools as a types.Tool object,
# including the schemas for each function.
available_functions = types.Tool(
    function_declarations=[schema_get_files_info, schema_get_file_content, schema_run_python_file, schema_write_file],
)

# This function calls a specified function based on the provided FunctionCall object.
def call_function(function_call: types.FunctionCall, verbose: bool = False) -> types.Content:
    # Extract the function name from the FunctionCall object.
    function_name = function_call.name or ""
    # Extract arguments from the FunctionCall object and convert them to a dictionary.
    args = dict(function_call.args) if function_call.args else {}
    # Add the current working directory to the arguments.
    args["working_directory"] = "./calculator"

    # Print a message indicating which function is being called.
    if verbose:
        print(f"Calling function: {function_name}({args})")
    else:
        print(f" - Calling function: {function_name}")

    # Create a mapping of function names to their corresponding callable objects.
    function_map: dict[str, Callable[..., str]] = {
        "get_file_content": get_file_content,
        "get_files_info": get_files_info,
        "run_python_file": run_python_file,
        "write_file": write_file}
    
    # Check if the requested function name exists in the function_map.
    if function_name not in function_map.keys():
        # If the function is unknown, return an error response.
        return types.Content(
        role="tool",
        parts=[
            types.Part.from_function_response(
                name=function_name,
                response={"error": f"Unknown function: {function_name}"},
            )
        ],
    )

    # Call the function dynamically using the function_map and provided arguments.
    function_result = function_map[function_name](**args)

    # Return the function's result as a types.Content object.
    return types.Content(
        role="tool",
        parts=[
            types.Part.from_function_response(
                name=function_name,
                response={"result": function_result},
            )
        ],
    )
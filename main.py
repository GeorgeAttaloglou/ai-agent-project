import os
import argparse
from prompts import system_prompt
from call_function import available_functions, call_function
from dotenv import load_dotenv
from google import genai
from google.genai import types


def main():
    # Load environment variables from .env file.
    load_dotenv()
    # Retrieve the Gemini API key from environment variables.
    api_key = os.environ.get("GEMINI_API_KEY")
    # If the API key is not found, raise a RuntimeError.
    if api_key is None:
        raise RuntimeError("No API key")

    # Initialize the argument parser for command line arguments.
    parser = argparse.ArgumentParser(
        prog="uv run main.py",
        description="a simple command line chatbot in python",
    )
    # Add the 'user_prompt' argument, which is required.
    parser.add_argument("user_prompt", type=str, help="User prompt")
    # Add an optional '--verbose' argument to enable verbose output.
    parser.add_argument("--verbose", action="store_true", help="Enable verbose output")
    # Parse the command line arguments.
    args = parser.parse_args()

    # Set verbose flag based on parsed arguments.
    verbose = args.verbose
    # Initialize messages list with the user's prompt.
    messages = [types.Content(role="user", parts=[types.Part(text=args.user_prompt)])]

    # Initialize the Generative AI client with the API key.
    client = genai.Client(api_key=api_key)

    # Define a helper function to generate a response from the model.
    def generate_response():
        response = client.models.generate_content(
            model="gemini-2.5-flash", # Specify the model to use.
            contents=messages, # Provide the conversation history.
            config=types.GenerateContentConfig(
                tools=[available_functions], # Make available functions accessible to the model.
                system_instruction=system_prompt, # Provide a system instruction.
            ),
        )
        return response
    
    # Loop up to 20 times to handle multi-turn conversations or function calls.
    for _ in range(20):
        # Generate a response from the model.
        response = generate_response()
        candidates = response.candidates
        # If candidates exist, append the model's response to the messages.
        if candidates:
            for candidate in candidates:
                messages.append(candidate.content)

        # Print token usage information if verbose mode is enabled.
        if verbose:
            print(f"User prompt: {args.user_prompt}")
            print(f"Prompt tokens: {response.usage_metadata.prompt_token_count}")
            print(f"Response tokens: {response.usage_metadata.candidates_token_count}")

        # If there are no function calls, print the model's text response and break the loop.
        if not response.function_calls:
            print(response.text)
            break

        # Initialize a list to store results of function calls.
        function_results = []
        # Iterate through each function call requested by the model.
        for function_call in response.function_calls:
            # Call the function and store its result.
            function_call_result = call_function(function_call, verbose)

            # Validate the function call result.
            if not function_call_result.parts:
                raise Exception("Function Call Error (1): call_function should have a non-empty .parts list.")
            if not function_call_result.parts[0].function_response:
                raise Exception("Function Call Error (2): Empty function response list")
            if not function_call_result.parts[0].function_response.response:
                raise Exception("Function Call Error (3): Empty function response field")

            # Append the function response part to the results list.
            function_results.append(function_call_result.parts[0])

            # Print the function's output if verbose mode is enabled.
            if verbose:
                print(f"-> {function_call_result.parts[0].function_response.response}")
        # Add the function call results to the messages for the next turn.
        messages.append(types.Content(role="user", parts=function_results))
    # If the loop completes without a break (e.g., too many turns), exit with an error.
    else:
        exit(1)


if __name__ == "__main__":
    main()
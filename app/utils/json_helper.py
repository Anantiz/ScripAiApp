import json
import re
from typing import Any, Dict, List, Set, TypeVar, Type, cast

T = TypeVar('T')

# TODO TODO: If you fix this it will double performance of app
# What is misses is it cuts out only the first valid JSON object or array.
# So it kills half the content.
def json_extract_from_string(text: str) -> Any:
    """
    Extracts valid JSON content from a string containing mixed content.
    Attempts several strategies to find and parse JSON.

    Args:
        text (str): Input string potentially containing JSON and other text

    Returns:
        Any: Parsed JSON object (could be dict, list, string, number, bool, or None)

    Raises:
        json.JSONDecodeError: If no valid JSON can be extracted
    """
    if not isinstance(text, str):
        raise TypeError("Input must be a string")

    # First try to parse the entire string as JSON
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Try to extract JSON objects (starting with { and ending with })
    object_pattern = r'(\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\})'
    object_matches = re.findall(object_pattern, text, re.DOTALL)

    # Try to extract JSON arrays (starting with [ and ending with ])
    array_pattern = r'(\[[^\[\]]*(?:\[[^\[\]]*\][^\[\]]*)*\])'
    array_matches = re.findall(array_pattern, text, re.DOTALL)

    # Combine all potential JSON matches
    all_matches = object_matches + array_matches

    # Try each match in order of appearance
    for match in all_matches:
        try:
            # Try to fix common issues like trailing commas
            fixed_json = re.sub(r',\s*([}\]])', r'\1', match)
            return json.loads(fixed_json)
        except json.JSONDecodeError:
            continue

    # If no JSON object found, try to extract quoted strings
    string_pattern = r'"([^"\\]*(\\.[^"\\]*)*)"'
    string_matches = re.findall(string_pattern, text)
    if string_matches:
        try:
            # Try to parse the first quoted string
            return json.loads(f'"{string_matches[0][0]}"')
        except json.JSONDecodeError:
            pass

    # If all strategies fail, raise an error
    raise json.JSONDecodeError("No valid JSON found in the input string", text, 0)

def json_extract_dict(text: str) -> Dict:
    """
    Extract a dictionary (JSON object) from a string.

    Args:
        text (str): Input string potentially containing a JSON object

    Returns:
        Dict: Extracted dictionary

    Raises:
        TypeError: If extracted content is not a dictionary
    """
    result = json_extract_from_string(text)
    if not isinstance(result, dict):
        raise TypeError(f"Extracted JSON is not a dictionary. Found: {type(result).__name__}")
    return result

def json_extract_list(text: str) -> List:
    """
    Extract a list (JSON array) from a string.

    Args:
        text (str): Input string potentially containing a JSON array

    Returns:
        List: Extracted list

    Raises:
        TypeError: If extracted content is not a list
    """
    result = json_extract_from_string(text)
    if not isinstance(result, list):
        raise TypeError(f"Extracted JSON is not a list. Found: {type(result).__name__}")
    return result

def json_extract_string(text: str) -> str:
    """
    Extract a string from a JSON string.

    Args:
        text (str): Input string potentially containing a JSON string

    Returns:
        str: Extracted string

    Raises:
        TypeError: If extracted content is not a string
    """
    result = json_extract_from_string(text)
    if not isinstance(result, str):
        raise TypeError(f"Extracted JSON is not a string. Found: {type(result).__name__}")
    return result

def json_extract_set(text: str) -> Set:
    """
    Extract a list from a string and convert it to a set.

    Args:
        text (str): Input string potentially containing a JSON array

    Returns:
        Set: Extracted set

    Raises:
        TypeError: If extracted content cannot be converted to a set
    """
    result = json_extract_list(text)
    try:
        return set(result)
    except TypeError as e:
        raise TypeError(f"Cannot convert extracted list to set: {e}")

def json_extract_typed_list(text: str, item_type: Type[T]) -> List[T]:
    """
    Extract a list of items of a specific type.

    Args:
        text (str): Input string potentially containing a JSON array
        item_type (Type[T]): Expected type of items in the list

    Returns:
        List[T]: List of typed items

    Raises:
        TypeError: If list contains items not of the specified type
    """
    result = json_extract_list(text)
    for item in result:
        if not isinstance(item, item_type):
            raise TypeError(f"List contains item of type {type(item).__name__}, expected {item_type.__name__}")
    return cast(List[T], result)

def json_create_template(fields: List[str]) -> str:
    """Create a JSON template with given field names and null values."""
    return json.dumps({field: None for field in fields}, indent=4)
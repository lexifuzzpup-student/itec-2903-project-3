import os
from dotenv import load_dotenv
import requests
from langchain.tools import tool

# load the .env file so keys are availible
load_dotenv()
# base url for plant store api, from the enviroment
BASE_API_URL = os.environ["BASE_API_URL"]

# only these three care levels exist in database
VALID_CARE_LEVELS = ("easy", "medium", "difficult")

# how many seconds we wait before giving up
REQUEST_TIMEOUT_SECONDS = 10

# tool description, the llm reads this to decide
search_plants_by_care_level_tool_description = """
Searches the store's database for plants by how easy they are to take care of.
Take care_levels, a list with one or more of these exact values: "easy", "medium", "difficult".
Match the customer's words to a care level. For example, "low maintenance", "beginner", or "hard to kill" means "easy", and "hard", "expert", or "high maintenance" means "difficult".
To search more than one care level, put each one in a list, for example ["easy", "medium"].
Returns a list of plants that match any of the given care levels.
Each plant has an integer id, name, scientific name, description, price, and care instructions.
Care instructions contain how much light is needed, how often to water, what soil to plant it in, what temperature ranges it thrives in, a tip for taking care of it, and its care level.
Only recommend plants that are in the returned list.
If no plants match, the care level is invalid, or the API fails, a string explaining the problem is returned.
Each plant also has dimensions: max_height and max_width, in centimeters. When telling a customer a size, also give it in inches if requested (1 inch = 2.54 cm).
"""

# search plants by care level, one or many levels
@tool(description = search_plants_by_care_level_tool_description)
def search_plants_by_care_level(care_levels: list[str]) -> list[dict] | str:
    # cleaned up levels go in here, no dupes
    cleaned_levels = []

    # go thru every level the llm sent us
    for level in care_levels:
        # llm might send "easy;medium" as one item, so split it
        for part in str(level).replace(",", ";").split(";"):
            # turn " Easy " into "easy" so it matchs
            part = part.strip().lower()

            # skip blanks and duplicats so api isnt asked twice
            if part and part not in cleaned_levels:
                cleaned_levels.append(part)

    # nothing usable was given, tell the llm that
    if not cleaned_levels:
        return "No care level was given. Valid care levels are easy, medium, and difficult."

    # find any levels the api wont recognize at all
    invalid_levels = [ level for level in cleaned_levels if level not in VALID_CARE_LEVELS ]

    # api errors on bad levels, so catch it first
    if invalid_levels:
        return f"Invalid care level: {', '.join(invalid_levels)}. Valid care levels are easy, medium, and difficult."

    # the api wants multiple levels seperated by semicolons
    care_level_param = ";".join(cleaned_levels)

    # build the url same way other tools does
    url = f"{BASE_API_URL}/search/care"

    # try the request, network stuff fails alot
    try:
        # timeout so a dead api dont freeze chat
        response = requests.get(url, { "care_level": care_level_param }, timeout = REQUEST_TIMEOUT_SECONDS)
    # api took to long to answer us back
    except requests.Timeout:
        return "The plant care level search timed out. Please try again later."
    # any other connection problem, like no internet
    except requests.RequestException:
        return "Error connecting to the plant care level search API."

    # status code 300 or higher means somthing broke
    if response.status_code >= 300:
        return f"Error calling plant care level search API (status code {response.status_code})."

    # turn the json responce into a python list
    try:
        plants = response.json()
    # api sent back somthing that isnt valid json
    except ValueError:
        return "The plant care level search API returned data that couldn't be read."

    # empty list means store dont sell any matches
    if not plants:
        return f"No plants in our store have the care level: {', '.join(cleaned_levels)}."

    # everything worked so hand back the plant list
    return plants

# quick manual tests, run this from project folder
if __name__ == "__main__":
    # one good level, two levels, then a bad one
    test_inputs = [ ["easy"], ["easy", "medium"], ["hard"] ]

    # run each test case thru the tool
    for test_input in test_inputs:
        result = search_plants_by_care_level.invoke({ "care_levels": test_input })

        # full records are realy long, print names only
        if isinstance(result, list):
            print(test_input, len(result), "plants:", [ plant["name"] for plant in result ])
        # otherwise its a error string, print it as is
        else:
            print(test_input, result)
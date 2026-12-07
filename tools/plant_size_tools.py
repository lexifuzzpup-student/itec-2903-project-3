import math
import os
from dotenv import load_dotenv
import requests
from langchain.tools import tool

# load the .env file so the url is availible
load_dotenv()
# base url for plant store api, from the enviroment
BASE_API_URL = os.environ["BASE_API_URL"]

# how many centimeters are in each unit we accept
CENTIMETERS_PER_UNIT = {
    "cm": 1.0,
    "centimeter": 1.0,
    "centimeters": 1.0,
    "in": 2.54,
    "inch": 2.54,
    "inches": 2.54,
    "ft": 30.48,
    "foot": 30.48,
    "feet": 30.48,
}

# how many seconds we wait on the api
REQUEST_TIMEOUT_SECONDS = 10

# tool description, the llm reads this to decide
search_plants_by_size_tool_description = """
Searches the store's database for plants that fit a space, using each plant's full-grown height and width.
Use this when a customer describes a space, like a shelf, windowsill, corner, or tabletop, or asks for small, tall, or wide plants.
Takes any of these numbers, and at least one is required: max_height, max_width, min_height, min_width.
- max_height and max_width: the plant can be no taller or no wider than this, so it fits the space.
- min_height and min_width: the plant must be at least this tall or wide, so it fills the space.
Width means how far the plant spreads, so the depth of a windowsill or shelf limits the plant's width.
Takes unit, the unit the numbers are in: "cm", "in", or "ft". Pass the customer's numbers in the unit they used and let this tool convert them. Don't convert them yourself.
For example, a windowsill 8 inches deep is max_width=8, unit="in".
Returns a list of plants that fit. Each plant has an integer id, name, scientific name, description, price, care instructions, and dimensions.
Dimensions give the plant's full-grown max height and max width in both centimeters and inches. Use these labeled sizes when telling the customer how big a plant gets. Plants may be smaller than this when they're bought.
Only recommend plants that are in the returned list.
If no plants fit, the input is invalid, or the API fails, a string explaining the problem is returned.
"""

# turn the search limits into readable text, both units
def describe_limits(query: dict) -> str:
    # holds each limit as text, like "max width 20 cm"
    descriptions = []

    # go thru every limit we sent the api
    for name, centimeters in query.items():
        # "max_width" becomes "max width" so its readable
        label = name.replace("_", " ")

        # show inches to, since most customers use those
        inches = round(centimeters / 2.54, 1)
        descriptions.append(f"{label} {centimeters} cm ({inches} in)")

    # join them all with commas for the message
    return ", ".join(descriptions)

# search plants by how tall and wide they get
@tool(description = search_plants_by_size_tool_description)
def search_plants_by_size(
    max_height: float | None = None,
    max_width: float | None = None,
    min_height: float | None = None,
    min_width: float | None = None,
    unit: str = "cm"
) -> list[dict] | str:
    # lowercase the unit and trim off any spaces
    unit = str(unit).strip().lower()

    # unknown unit means we cant convert it, tell llm
    if unit not in CENTIMETERS_PER_UNIT:
        return f"Invalid unit: {unit}. Valid units are cm, in, and ft."

    # multiply by this to turn into centimeters
    to_centimeters = CENTIMETERS_PER_UNIT[unit]

    # put all four sizes in one dict, easyer to loop
    sizes = { "max_height": max_height, "max_width": max_width, "min_height": min_height, "min_width": min_width }

    # throw out the sizes the llm didnt send
    sizes = { name: value for name, value in sizes.items() if value is not None }

    # api errors if no size given, so check first
    if not sizes:
        return "No size was given. Give at least one of max_height, max_width, min_height, or min_width."

    # sizes gotta be positive, api rejects negitive numbers
    bad_sizes = [ name for name, value in sizes.items() if value <= 0 ]

    # tell the llm which sizes were bad so it fixes
    if bad_sizes:
        return f"Sizes must be greater than zero: {', '.join(bad_sizes)}."

    # api only takes whole centimeters, no decimals allowed
    query = {}

    # convert each size then round it the safe way
    for name, value in sizes.items():
        # round to 2 places so float math dont mess up
        centimeters = round(value * to_centimeters, 2)

        # round max down so plant definately still fits
        if name.startswith("max"):
            query[name] = math.floor(centimeters)
        # round min up so plant is still big enough
        else:
            query[name] = math.ceil(centimeters)

    # check height and width the same way, one at a time
    for dimension in ("height", "width"):
        max_name = f"max_{dimension}"
        min_name = f"min_{dimension}"

        # a max under 1 cm, no plant ever fits that
        if query.get(max_name, 1) < 1:
            return f"No plants in our store are small enough for a {max_name.replace('_', ' ')} that small."

        # min bigger than max cant ever match nothing
        if max_name in query and min_name in query and query[min_name] > query[max_name]:
            return f"The {min_name.replace('_', ' ')} is bigger than the {max_name.replace('_', ' ')}, so no plant can match."

    # build the url same way as the other tools
    url = f"{BASE_API_URL}/search/size"

    # try the request, network stuff can fail alot
    try:
        # timeout so a dead api dont freeze the chat
        response = requests.get(url, query, timeout = REQUEST_TIMEOUT_SECONDS)
    # api took to long to answer us back
    except requests.Timeout:
        return "The plant size search timed out. Please try again later."
    # any other connection problem, like the wifi dropping
    except requests.RequestException:
        return "Error connecting to the plant size search API."

    # status code 300 or higher means somthing broke
    if response.status_code >= 300:
        return f"Error calling plant size search API (status code {response.status_code})."

    # turn the json responce into a python list
    try:
        plants = response.json()
    # api sent back somthing thats not valid json
    except ValueError:
        return "The plant size search API returned data that couldn't be read."

    # empty list means nothing in the store fits
    if not plants:
        return f"No plants in our store fit these limits: {describe_limits(query)}."

    # add labeled units so llm cant mix them up
    for plant in plants:
        dimensions = plant.get("dimensions", {})
        height = dimensions.get("max_height")
        width = dimensions.get("max_width")

        # skip plants missing a size, leave them alone
        if height is None or width is None:
            continue

        # api numbers are centimeters, add inches next to them
        plant["dimensions"] = {
            "max_height_cm": height,
            "max_width_cm": width,
            "max_height_in": round(height / 2.54, 1),
            "max_width_in": round(width / 2.54, 1),
        }

    # everything worked so hand back the plant list
    return plants

# quick manual tests, run this from project folder
if __name__ == "__main__":
    # windowsill, small cm box, tall plants, then two bad ones
    test_inputs = [
        { "max_width": 8, "unit": "in" },
        { "max_height": 30, "max_width": 30 },
        { "min_height": 6, "unit": "ft" },
        { "max_width": 8, "unit": "yards" },
        {},
    ]

    # run every test case thru the tool
    for test_input in test_inputs:
        result = search_plants_by_size.invoke(test_input)

        # full records are realy long, print names and size
        if isinstance(result, list):
            print(test_input, len(result), "plants:", [ (plant["name"], plant["dimensions"]) for plant in result ])
        # otherwise its a error string, print as is
        else:
            print(test_input, result)
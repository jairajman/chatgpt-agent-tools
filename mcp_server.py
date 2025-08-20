from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
import requests
import os

app = FastAPI()

# === Load API Keys from environment ===
WEATHER_API_KEY = os.getenv("WEATHER_API_KEY")

# === Tool Functions ===
def get_weather(city: str) -> str:
    url = "http://api.openweathermap.org/data/2.5/weather"
    params = {
        "q": city,
        "appid": WEATHER_API_KEY,
        "units": "imperial"
    }
    try:
        response = requests.get(url, params=params)
        response.raise_for_status()
        data = response.json()
        temp = data["main"]["temp"]
        condition = data["weather"][0]["description"]
        return f"The weather in {city} is currently {temp}°F with {condition}."
    except Exception as e:
        return f"Error getting weather: {str(e)}"

def get_joke() -> str:
    try:
        response = requests.get("https://official-joke-api.appspot.com/random_joke")
        response.raise_for_status()
        joke = response.json()
        return f"{joke['setup']} ... {joke['punchline']}"
    except Exception as e:
        return f"Error getting joke: {str(e)}"

def get_quote() -> str:
    try:
        response = requests.get("https://api.quotable.io/random")
        response.raise_for_status()
        quote = response.json()
        return f"{quote['content']} — {quote['author']}"
    except Exception as e:
        return f"Error getting quote: {str(e)}"

# === JSON-RPC endpoint ===
@app.post("/rpc")
async def mcp_rpc(request: Request):
    body = await request.json()

    method = body.get("method")
    params = body.get("params", {})
    request_id = body.get("id", None)

    result = None
    if method == "get_weather":
        result = get_weather(params.get("city", ""))
    elif method == "get_joke":
        result = get_joke()
    elif method == "get_quote":
        result = get_quote()
    else:
        return JSONResponse(
            content={"jsonrpc": "2.0", "error": {"code": -32601, "message": "Method not found"}, "id": request_id},
            status_code=400
        )

    return {
        "jsonrpc": "2.0",
        "result": result,
        "id": request_id
    }

# === Schema endpoint (tool metadata) ===
@app.get("/schema")
def get_schema():
    return {
        "tools": [
            {
                "name": "get_weather",
                "description": "Get current weather for a city",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "city": {
                            "type": "string",
                            "description": "City name"
                        }
                    },
                    "required": ["city"]
                }
            },
            {
                "name": "get_joke",
                "description": "Get a random joke",
                "parameters": {
                    "type": "object",
                    "properties": {}
                }
            },
            {
                "name": "get_quote",
                "description": "Get a random inspirational quote",
                "parameters": {
                    "type": "object",
                    "properties": {}
                }
            }
        ]
    }

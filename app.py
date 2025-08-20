import openai
import requests
import json
import os
import streamlit as st

# === Load API Keys from Environment Variables ===
openai.api_key = os.getenv("OPENAI_API_KEY")
weather_api_key = os.getenv("WEATHER_API_KEY")

# === Tool Functions ===
def get_weather(city: str) -> str:
    url = "http://api.openweathermap.org/data/2.5/weather"
    params = {
        "q": city,
        "appid": weather_api_key,
        "units": "imperial"
    }
    try:
        response = requests.get(url, params=params)
        response.raise_for_status()
        data = response.json()
        temp = data["main"]["temp"]
        condition = data["weather"][0]["description"]
        return f"The weather in {city} is {temp}°F with {condition}."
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

# === Tool Schemas for Function Calling ===
tool_schemas = [
    {
        "name": "get_weather",
        "description": "Get the current weather for a city",
        "parameters": {
            "type": "object",
            "properties": {
                "city": {
                    "type": "string",
                    "description": "The name of the city to get weather for"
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

# === ChatGPT Agent Logic ===
def run_agent(user_input):
    messages = [
        {"role": "system", "content": "You are a helpful assistant that can fetch weather, jokes, or quotes using tools."},
        {"role": "user", "content": user_input}
    ]

    try:
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=messages,
            functions=tool_schemas,
            function_call="auto"
        )
        message = response["choices"][0]["message"]

        if message.get("function_call"):
            function_name = message["function_call"]["name"]
            arguments = json.loads(message["function_call"].get("arguments", "{}"))

            # Tool dispatch
            if function_name == "get_weather":
                result = get_weather(arguments.get("city", ""))
            elif function_name == "get_joke":
                result = get_joke()
            elif function_name == "get_quote":
                result = get_quote()
            else:
                result = "Unknown tool requested."

            messages.append(message)
            messages.append({
                "role": "function",
                "name": function_name,
                "content": result
            })

            final_response = openai.ChatCompletion.create(
                model="gpt-4",
                messages=messages
            )
            return final_response["choices"][0]["message"]["content"]
        else:
            return message["content"]

    except Exception as e:
        return f"Agent error: {str(e)}"

# === Streamlit Web UI ===
st.set_page_config(page_title="🤖 Smart Agent", page_icon="🌤")
st.title("🤖 ChatGPT Agent with Tools")
st.markdown("Ask me for the **weather**, a **joke**, or a **quote**!")

user_input = st.text_input("Ask your question:")

if st.button("Ask Agent") and user_input:
    with st.spinner("Thinking..."):
        response = run_agent(user_input)
    st.success("Response:")
    st.markdown(f"> {response}")

import requests
import streamlit as st
import json
import openai
import os

# === Config ===
openai.api_key = os.getenv("OPENAI_API_KEY")
MCP_RPC_URL = "http://localhost:8000/rpc"
MCP_SCHEMA_URL = "http://localhost:8000/schema"

# === Load schema dynamically from MCP ===
def load_tools():
    try:
        response = requests.get(MCP_SCHEMA_URL)
        response.raise_for_status()
        tools = response.json().get("tools", [])
        return tools
    except Exception as e:
        st.error(f"Failed to load tools from MCP: {str(e)}")
        return []

# === Agent Logic ===
def run_llm_agent(prompt, tools):
    try:
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "You are a smart assistant that can call tools via MCP server."},
                {"role": "user", "content": prompt}
            ],
            functions=tools,
            function_call="auto"
        )

        message = response["choices"][0]["message"]

        if message.get("function_call"):
            function_name = message["function_call"]["name"]
            arguments = json.loads(message["function_call"].get("arguments", "{}"))

            payload = {
                "jsonrpc": "2.0",
                "method": function_name,
                "params": arguments,
                "id": 1
            }
            rpc_response = requests.post(MCP_RPC_URL, json=payload).json()

            # Add function result to conversation and get final response
            messages = [
                {"role": "system", "content": "You are a smart assistant that can call tools via MCP server."},
                {"role": "user", "content": prompt},
                message,
                {"role": "function", "name": function_name, "content": rpc_response.get("result", "")}
            ]

            final_response = openai.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=messages
            )
            return final_response["choices"][0]["message"]["content"]
        else:
            return message["content"]

    except Exception as e:
        return f"Agent error: {str(e)}"

# === Streamlit UI ===
st.set_page_config(page_title="🤖 LLM Agent via MCP", page_icon="🤖")
st.title("🤖 ChatGPT Agent Calling MCP Server")

user_input = st.text_input("Ask me something (weather, joke, quote):")
if st.button("Run Agent") and user_input:
    tools = load_tools()
    with st.spinner("Thinking..."):
        result = run_llm_agent(user_input, tools)
    st.success("Response:")
    st.markdown(f"> {result}")

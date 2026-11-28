import datetime
import ollama
import streamlit as st
from weather_tools import get_current_weather, get_forecast, get_historical_weather
from alerts import save_alert_location, check_city, _db

MODEL = "llama3.2:3b"

TOOLS = {f.__name__: f for f in [
    get_current_weather, get_forecast, get_historical_weather, save_alert_location,
]}

SYSTEM_PROMPT = f"""You are WeatherGPT, a friendly weather and safety assistant for India.
Today's date is {datetime.date.today()}.
- Always use a tool to get weather data. Never guess numbers.
- Right now -> get_current_weather. Future -> get_forecast. Past or trends -> get_historical_weather.
- If the user wants alerts for a city, use save_alert_location.
- For historical data, mention it is model-based and may differ from IMD station records.
- Give short practical advice (umbrella, farming, travel, flood risk).
- Reply in the same language the user writes in. Pass city names to tools in English."""


def run_agent(messages):
    """Ask the AI, run any tools it requests, return (answer, tools_used)."""
    used = []
    for _ in range(5):  # safety limit so it can never loop forever
        response = ollama.chat(
            model=MODEL, messages=messages, tools=list(TOOLS.values()),
            options={"num_ctx": 2048}, keep_alive="30m",
        )
        messages.append(response.message)
        if not response.message.tool_calls:
            return response.message.content, used
        for call in response.message.tool_calls:
            name = call.function.name
            used.append(name)
            try:
                result = TOOLS[name](**call.function.arguments)
            except Exception as e:
                result = f"Tool error: {e}"
            messages.append({"role": "tool", "content": str(result), "tool_name": name})
    return "Sorry, I could not finish that. Please try again.", used


# ---------- Page ----------
st.set_page_config(page_title="WeatherGPT", page_icon="🌦️")
st.title("🌦️ WeatherGPT")
st.caption("Ask about current weather, forecasts, past weather and alerts")

if "messages" not in st.session_state:
    st.session_state.messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    st.session_state.chat_log = []

# ---------- Sidebar: saved alert cities ----------
with st.sidebar:
    st.header("🔔 Alert locations")
    new_city = st.text_input("Add a city")
    if st.button("Save city") and new_city.strip():
        st.success(save_alert_location(new_city.strip()))

    con = _db()
    cities = [row[0] for row in con.execute("SELECT city FROM locations")]
    con.close()
    st.write(", ".join(cities) if cities else "No saved cities yet")

    if st.button("Check alerts now"):
        if not cities:
            st.info("Save a city first.")
        for c in cities:
            warnings = check_city(c)
            if warnings:
                for w in warnings:
                    st.warning(f"{c}: {w}")
            else:
                st.success(f"{c}: no warnings")

# ---------- Show old messages ----------
for role, text in st.session_state.chat_log:
    with st.chat_message(role):
        st.markdown(text)

# ---------- New question ----------
prompt = st.chat_input("Ask about the weather, e.g. Will it rain in Pune tomorrow?")
if prompt:
    st.session_state.chat_log.append(("user", prompt))
    with st.chat_message("user"):
        st.markdown(prompt)
    st.session_state.messages.append({"role": "user", "content": prompt})

    with st.chat_message("assistant"):
        with st.spinner("Checking the weather..."):
            answer, used = run_agent(st.session_state.messages)
        st.markdown(answer)
        if used:
            st.caption("🔧 Tools used: " + ", ".join(used))

    st.session_state.chat_log.append(("assistant", answer))
    if "save_alert_location" in used:
        st.rerun()  # refresh the sidebar list
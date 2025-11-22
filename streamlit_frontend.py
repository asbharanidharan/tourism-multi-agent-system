import streamlit as st
import requests
from streamlit_folium import st_folium
import folium

st.set_page_config(page_title="Tourism Multi-Agent System", layout="wide")

st.title("🧭 Tourism Multi-Agent System")

place = st.text_input("Enter a place you want to visit:")

col1, col2 = st.columns(2)
with col1:
    need_weather = st.checkbox("Get Weather Info")
with col2:
    need_places = st.checkbox("Get Tourist Places")

if st.button("Plan My Trip"):
    if place.strip() == "":
        st.error("Please enter a valid place.")
    else:
        api_url = f"http://127.0.0.1:8000/tourism?place={place}"
        response = requests.get(api_url)

        if response.status_code != 200:
            st.error("Error connecting to backend API.")
        else:
            data = response.json()

            if "error" in data:
                st.error(data["error"])
            else:
                st.subheader(f"📍 {place.title()} Travel Information")

                # WEATHER
                if need_weather and data.get("weather"):
                    st.markdown("### 🌤 Weather Now")
                    st.write(f"**Temperature:** {data['weather']['temperature']}°C")
                    st.write(f"**Wind Speed:** {data['weather']['windspeed']} km/h")

                # PLACES
                if need_places and data.get("tourism_spots"):
                    st.markdown("### 🗺 Top Places to Visit")
                    for p in data["tourism_spots"]:
                        st.write(f"- {p}")

                # Map (if coordinates returned)
                if "coords" in data:
                    lat, lon = data["coords"]
                    st.markdown("### 📌 Location Map")
                    m = folium.Map(location=[lat, lon], zoom_start=12)
                    folium.Marker([lat, lon], tooltip=place).add_to(m)
                    st_folium(m, width=700, height=450)
# --------------------------
# CHATBOT SECTION
# --------------------------

st.markdown("---")
st.subheader("💬 Chat With Tourism AI Assistant")

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

show_chat = st.checkbox("Open Chatbot")

if show_chat:
    # Display chat history
    for role, message in st.session_state.chat_history:
        if role == "user":
            st.markdown(f"🧑 **You:** {message}")
        else:
            st.markdown(f"🤖 **Bot:** {message}")

    # Chat input
    user_msg = st.text_input("Write your question:", key="chat_input")

    if st.button("Send"):
        if user_msg.strip():
            st.session_state.chat_history.append(("user", user_msg))

            # Call chatbot FastAPI endpoint
            try:
                bot_response = requests.get(
                    "http://127.0.0.1:8001/chatbot",
                    params={"query": user_msg}
                ).json()

                reply = bot_response.get("answer", "Sorry, I didn't understand.")
            except:
                reply = "⚠️ Chatbot server is not running."

            st.session_state.chat_history.append(("bot", reply))
            st.rerun()
# Load external CSS
def load_css(file_path):
    with open(file_path) as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

load_css("style.css")

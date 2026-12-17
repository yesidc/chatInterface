import json
import os

import requests
import streamlit as st

base_url = os.getenv("LIBRECHAT_URL", "").strip()
api_key = os.getenv("LIBRECHAT_API_KEY", "").strip()
agent_id = os.getenv("LIBRECHAT_AGENT_ID", "").strip()
app_name = os.getenv("APP_NAME", "").strip() or "Reisekosten-Assistent"
# Max. number of most recent messages sent to the API (display is unaffected)
max_history = int(os.getenv("MAX_HISTORY_MESSAGES", "10"))

st.set_page_config(
    page_title=app_name, page_icon="💬", initial_sidebar_state="collapsed"
)
st.title(f"💬 {app_name}")

if not (base_url and api_key and agent_id):
    st.error(
        "Die Anwendung ist nicht konfiguriert "
        "(LIBRECHAT_URL, LIBRECHAT_API_KEY, LIBRECHAT_AGENT_ID)."
    )
    st.stop()

def clear_chat():
    st.session_state.messages = []


st.button("Chat leeren", on_click=clear_chat)


def recent_messages(messages):
    """Return only the last `max_history` messages, starting with a user message."""
    window = messages[-max_history:] if max_history > 0 else messages
    while window and window[0]["role"] != "user":
        window = window[1:]
    return window


def stream_agent(messages):
    """Yield (kind, text) tuples; kind is 'reasoning' or 'content'."""
    resp = requests.post(
        f"{base_url.rstrip('/')}/api/agents/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        json={"model": agent_id, "messages": messages, "stream": True},
        stream=True,
        timeout=300,
    )
    resp.raise_for_status()
    resp.encoding = "utf-8"
    for line in resp.iter_lines(decode_unicode=True):
        if not line or not line.startswith("data:"):
            continue
        data = line[5:].strip()
        if data == "[DONE]":
            break
        try:
            chunk = json.loads(data)
        except json.JSONDecodeError:
            continue
        for choice in chunk.get("choices") or []:
            delta = choice.get("delta", {})
            if delta.get("reasoning"):
                yield "reasoning", delta["reasoning"]
            if delta.get("content"):
                yield "content", delta["content"]


if "messages" not in st.session_state:
    st.session_state.messages = []

for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])

if prompt := st.chat_input("Ihre Frage ..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        status = st.status("Denke nach ...", expanded=False)
        reasoning_box = status.empty()
        answer_box = st.empty()
        reasoning, reply = "", ""
        try:
            for kind, text in stream_agent(recent_messages(st.session_state.messages)):
                if kind == "reasoning":
                    reasoning += text
                    reasoning_box.markdown(reasoning)
                else:
                    reply += text
                    answer_box.markdown(reply)
            status.update(label="Überlegungen", state="complete", expanded=False)
        except requests.RequestException as e:
            reply = "Die Anfrage ist fehlgeschlagen. Bitte versuchen Sie es später erneut."
            print(f"Request failed: {e}", flush=True)
            status.update(label="Fehler", state="error")
            st.error(reply)
    st.session_state.messages.append({"role": "assistant", "content": reply})

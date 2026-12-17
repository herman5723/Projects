
import sys
import time
import requests
import streamlit as st

from pathlib import Path

# Ensure the project root takes priority over dashboard/
BASE_DIR = Path(__file__).resolve().parents[1]

if str(BASE_DIR) in sys.path:
    sys.path.remove(str(BASE_DIR))

sys.path.insert(0, str(BASE_DIR))

from app.core.config import settings



# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

API_URL = "http://127.0.0.1:8000"

MODELS = [
    settings.PRIMARY_MODEL,
    settings.FALLBACK_MODEL,
    settings.SECONDARY_FALLBACK_MODEL,
]

st.set_page_config(
    page_title="LLM Gateway Playground",
    page_icon="💬",
    layout="wide"
)

st.title("💬 LLM Gateway Playground")
st.caption("Test local Ollama models through your own authenticated API gateway.")


# --------------------------------------------------
# API REQUEST
# --------------------------------------------------

def send_chat_request(model, messages, temperature, max_tokens):
    headers = {
        "Authorization": f"Bearer {settings.API_KEY}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }

    start_time = time.perf_counter()

    response = requests.post(
        f"{API_URL}/v1/chat/completions",
        headers=headers,
        json=payload,
        timeout=settings.REQUEST_TIMEOUT + 60,
    )

    elapsed_ms = (time.perf_counter() - start_time) * 1000

    response.raise_for_status()
    data = response.json()

    content = data["choices"][0]["message"]["content"]

    return {
        "content": content,
        "requested_model": model,
        "served_model": data.get("model", model),
        "fallback_used": data.get("routing", {}).get(
            "fallback_used", False
        ),
        "latency_ms": data.get("routing", {}).get(
            "latency_ms", round(elapsed_ms, 2)
        ),
        "prompt_tokens": data.get("usage", {}).get(
            "prompt_tokens", 0
        ),
        "completion_tokens": data.get("usage", {}).get(
            "completion_tokens", 0
        ),
        "total_tokens": data.get("usage", {}).get(
            "total_tokens", 0
        ),
    }


# --------------------------------------------------
# SIDEBAR SETTINGS
# --------------------------------------------------

st.sidebar.header("⚙️ Playground Settings")

selected_model = st.sidebar.text_input(
    "Select model",
    value=settings.PRIMARY_MODEL,
)

temperature = st.sidebar.slider(
    "Temperature",
    min_value=0.0,
    max_value=2.0,
    value=0.7,
    step=0.1,
)

max_tokens = st.sidebar.slider(
    "Maximum response tokens",
    min_value=50,
    max_value=1024,
    value=256,
    step=50,
)

st.sidebar.divider()

st.sidebar.caption("Gateway endpoint")
st.sidebar.code(
    f"{API_URL}/v1/chat/completions",
    language="text"
)

if st.sidebar.button("🗑️ Clear conversation"):
    st.session_state.messages = []
    st.session_state.last_metrics = None
    st.rerun()


# --------------------------------------------------
# SESSION STATE
# --------------------------------------------------

if "messages" not in st.session_state:
    st.session_state.messages = []

if "last_metrics" not in st.session_state:
    st.session_state.last_metrics = None


# --------------------------------------------------
# CHAT HISTORY
# --------------------------------------------------

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

        if message["role"] == "assistant" and "metrics" in message:
            metrics = message["metrics"]

            st.caption(
                f"Served by: {metrics['served_model']} | "
                f"Latency: {metrics['latency_ms']:.2f} ms | "
                f"Tokens: {metrics['total_tokens']} | "
                f"Fallback: {'Yes' if metrics['fallback_used'] else 'No'}"
            )


# --------------------------------------------------
# CHAT INPUT
# --------------------------------------------------

prompt = st.chat_input("Ask your local AI model anything...")

if prompt:

    st.session_state.messages.append({
        "role": "user",
        "content": prompt,
    })

    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):

        with st.spinner(f"Generating with {selected_model}..."):

            # Send the conversation history, including this prompt.
            api_messages = [
                {
                    "role": item["role"],
                    "content": item["content"],
                }
                for item in st.session_state.messages
            ]

            try:
                result = send_chat_request(
                    model=selected_model,
                    messages=api_messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )

                st.markdown(result["content"])

                if result["fallback_used"]:
                    st.warning(
                        f"Fallback used. Requested {selected_model}; "
                        f"response served by {result['served_model']}."
                    )
                else:
                    st.success(
                        f"Response served by {result['served_model']}"
                    )

                m1, m2, m3 = st.columns(3)

                m1.metric(
                    "Latency",
                    f"{result['latency_ms']:.2f} ms"
                )
                m2.metric(
                    "Total tokens",
                    result["total_tokens"]
                )
                m3.metric(
                    "Fallback",
                    "Yes" if result["fallback_used"] else "No"
                )

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": result["content"],
                    "metrics": result,
                })

                st.session_state.last_metrics = result

            except requests.exceptions.HTTPError as exc:
                status_code = (
                    exc.response.status_code
                    if exc.response is not None else "Unknown"
                )

                error_detail = (
                    exc.response.text
                    if exc.response is not None else str(exc)
                )

                st.error(
                    f"Gateway returned HTTP {status_code}: {error_detail}"
                )

                st.session_state.messages.pop()

            except requests.exceptions.RequestException as exc:
                st.error(f"Could not connect to the gateway: {exc}")
                st.session_state.messages.pop()

            except (KeyError, ValueError) as exc:
                st.error(f"Unexpected gateway response: {exc}")
                st.session_state.messages.pop()


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()
st.caption(
    "Powered by your local LLM Gateway | "
    "FastAPI + Ollama + Streamlit"
)

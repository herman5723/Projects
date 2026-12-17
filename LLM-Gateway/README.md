\# LLM Gateway — Multi-Model Routing with Automatic Fallback



A locally hosted LLM Gateway built with \*\*FastAPI and Ollama\*\* that provides unified access to multiple language models, automatic fallback routing, reliability controls, API-key authentication, rate limiting, and real-time monitoring.



The gateway helps applications communicate with multiple local LLMs through a single API instead of integrating each model separately.



\## Key Features



\- \*\*Multi-model support:\*\* Integrates local Ollama models, including Qwen3 and Llama 3.2.

\- \*\*Automatic fallback routing:\*\* Switches to another configured model when the requested model fails or returns an empty response.

\- \*\*Retry mechanism:\*\* Retries failed model requests before moving to the next candidate.

\- \*\*Circuit breaker:\*\* Tracks model failures and manages CLOSED, OPEN, and HALF\_OPEN states.

\- \*\*API key authentication:\*\* Protects API endpoints using Bearer token authentication.

\- \*\*Rate limiting:\*\* Limits chat requests to 10 requests per minute.

\- \*\*Analytics:\*\* Stores request history, model usage, latency, and fallback information in SQLite.

\- \*\*Monitoring dashboard:\*\* Provides visual analytics, model health, latency charts, and request history.

\- \*\*LLM Playground:\*\* Allows interactive testing of different models and fallback behavior.

\- \*\*Automated testing:\*\* Includes tests for fallback routing, authentication, rate limiting, and circuit breaker behavior.



\## Architecture



```text

&#x20;                 Client Application

&#x20;                        |

&#x20;                        v

&#x20;                 FastAPI Gateway

&#x20;                        |

&#x20;             API Authentication

&#x20;                        |

&#x20;                  Rate Limiter

&#x20;                        |

&#x20;                        v

&#x20;                  Chat Router

&#x20;                        |

&#x20;                        v

&#x20;                 Fallback Router

&#x20;                        |

&#x20;            +-----------+-----------+

&#x20;            |           |           |

&#x20;            v           v           v

&#x20;         Qwen3       Llama 3.2    Llama 3.2

&#x20;         1.7B          1B            3B

&#x20;            |           |           |

&#x20;            +-----------+-----------+

&#x20;                        |

&#x20;                        v

&#x20;                 Response Handler

&#x20;                        |

&#x20;             +----------+----------+

&#x20;             |                     |

&#x20;             v                     v

&#x20;        SQLite Analytics     API Response

&#x20;             |

&#x20;             v

&#x20;      Streamlit Dashboard

```



\## Technology Stack



| Component | Technology |

|---|---|

| Programming Language | Python 3.11 |

| API Framework | FastAPI |

| Local LLM Runtime | Ollama |

| Language Models | Qwen3 1.7B, Llama 3.2 1B, Llama 3.2 3B |

| Data Validation | Pydantic |

| HTTP Client | HTTPX |

| Authentication | HTTP Bearer API Key |

| Rate Limiting | SlowAPI |

| Database | SQLite |

| Dashboard | Streamlit |

| Visualization | Plotly |

| Data Processing | Pandas |

| Testing | Pytest, Pytest-Asyncio |



\## Project Structure



```text

LLM-Gateway/

│

├── app/

│   ├── core/

│   │   └── config.py

│   │

│   ├── providers/

│   │   └── ollama.py

│   │

│   ├── routers/

│   │   └── chat.py

│   │

│   ├── security/

│   │   ├── auth.py

│   │   └── rate\_limit.py

│   │

│   ├── services/

│   │   ├── analytics.py

│   │   ├── circuit\_breaker.py

│   │   └── fallback\_router.py

│   │

│   └── main.py

│

├── dashboard/

│   ├── app.py

│   ├── app\_backup.py

│   └── playground.py

│

├── tests/

│   ├── test\_auth.py

│   ├── test\_circuit\_breaker.py

│   └── test\_fallback\_router.py

│

├── .env.example

├── .gitignore

└── requirements.txt

```



\## Getting Started



\### 1. Prerequisites



Install the following:



\- Python 3.11

\- Ollama

\- Git

\- Visual Studio Code (recommended)



Download Ollama:



https://ollama.com/download



\### 2. Clone the repository



```bash

git clone https://github.com/herman5723/Projects.git

cd Projects/LLM-Gateway

```



\### 3. Create a virtual environment



Windows PowerShell:



```powershell

python -m venv .venv

.\\.venv\\Scripts\\Activate.ps1

```



\### 4. Install dependencies



```powershell

pip install -r requirements.txt

```



\### 5. Download local language models



Run these commands:



```powershell

ollama pull qwen3:1.7b

ollama pull llama3.2:1b

ollama pull llama3.2:3b

```



Make sure Ollama is running:



```powershell

ollama list

```



\### 6. Configure environment variables



Create your local `.env` file from the example:



```powershell

Copy-Item .env.example .env

```



Generate a secure API key:



```powershell

python -c "import secrets; print(secrets.token\_urlsafe(32))"

```



Open `.env` and replace the placeholder API key with your generated key.



Example configuration:



```env

APP\_NAME=LLM-Gateway

OLLAMA\_BASE\_URL=http://localhost:11434



PRIMARY\_MODEL=qwen3:1.7b

FALLBACK\_MODEL=llama3.2:1b

SECONDARY\_FALLBACK\_MODEL=llama3.2:3b



REQUEST\_TIMEOUT=30

MAX\_RETRIES=1



CIRCUIT\_FAILURE\_THRESHOLD=2

CIRCUIT\_RECOVERY\_TIMEOUT=30



API\_KEY=replace-with-your-own-secret-key

```



\*\*Security:\*\* Never commit your `.env` file or share your API key. Only `.env.example` belongs in Git.



\## Running the Application



Run each component in a separate PowerShell terminal.



\### Terminal 1 — Start the FastAPI Gateway



```powershell

.\\.venv\\Scripts\\Activate.ps1



python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

```



API base URL:



```text

http://127.0.0.1:8000

```



API documentation:



http://127.0.0.1:8000/docs



\### Terminal 2 — Start the Monitoring Dashboard



```powershell

.\\.venv\\Scripts\\Activate.ps1



python -m streamlit run dashboard/app.py

```



Dashboard:



http://localhost:8501



\### Terminal 3 — Start the LLM Playground



```powershell

.\\.venv\\Scripts\\Activate.ps1



python -m streamlit run dashboard/playground.py --server.port 8502

```



Playground:



http://localhost:8502



\## API Endpoints



| Method | Endpoint | Description |

|---|---|---|

| GET | `/` | Gateway root |

| GET | `/health` | Application health |

| POST | `/v1/chat/completions` | Generate an LLM response |

| GET | `/v1/models` | List configured models |

| GET | `/v1/models/health` | Check model health |

| GET | `/v1/analytics` | Retrieve request analytics |



The `/v1` monitoring and chat endpoints require API-key authentication.



\## API Usage



\### Chat Completion



Endpoint:



```text

POST /v1/chat/completions

```



Example PowerShell request:



```powershell

$headers = @{

&#x20;   Authorization = "Bearer YOUR\_API\_KEY"

&#x20;   "Content-Type" = "application/json"

}



$body = @{

&#x20;   model = "qwen3:1.7b"

&#x20;   messages = @(

&#x20;       @{

&#x20;           role = "user"

&#x20;           content = "Explain what an LLM Gateway is."

&#x20;       }

&#x20;   )

&#x20;   temperature = 0.7

&#x20;   max\_tokens = 512

} | ConvertTo-Json -Depth 5



Invoke-RestMethod `

&#x20;   -Uri "http://127.0.0.1:8000/v1/chat/completions" `

&#x20;   -Method POST `

&#x20;   -Headers $headers `

&#x20;   -Body $body

```



The gateway returns the generated content together with information about the model used, token usage, fallback status, and latency.



\### List Configured Models



```powershell

Invoke-RestMethod `

&#x20;   -Uri "http://127.0.0.1:8000/v1/models" `

&#x20;   -Headers $headers

```



\### Check Model Health



```powershell

Invoke-RestMethod `

&#x20;   -Uri "http://127.0.0.1:8000/v1/models/health" `

&#x20;   -Headers $headers

```



\### Retrieve Analytics



```powershell

Invoke-RestMethod `

&#x20;   -Uri "http://127.0.0.1:8000/v1/analytics" `

&#x20;   -Headers $headers

```



Replace `YOUR\_API\_KEY` with your local API key. Never put a real key into a public example.



\## Automatic Fallback Routing



The gateway attempts the requested model first.



If the model fails, times out, or returns an empty response, the router retries and moves through the configured fallback models.



Example:



```text

Requested model: nonexistent-model:1b

&#x20;                 |

&#x20;                 v

&#x20;            Model fails

&#x20;                 |

&#x20;                 v

&#x20;         Primary model: Qwen3

&#x20;                 |

&#x20;                 v

&#x20;            Response

&#x20;                 |

&#x20;                 v

&#x20;         Successful fallback

```



The response records which model actually served the request and whether fallback was used.



\## Circuit Breaker



The circuit breaker helps prevent repeated requests to unhealthy models.



| State | Description |

|---|---|

| CLOSED | Requests are allowed normally |

| OPEN | Requests are blocked after repeated failures |

| HALF\_OPEN | A recovery probe is allowed |



The configured failure threshold is 2, and the recovery timeout is 30 seconds.



\*\*Implementation note:\*\* Circuit-breaker state is currently maintained in memory and resets when the application restarts.



\## Security



The project implements:



\- Bearer token API authentication.

\- Secure API key comparison.

\- Rate limiting of 10 chat requests per minute per client IP.

\- Environment-based configuration.

\- Git exclusion of `.env`, databases, and virtual environments.



This is a local development project. Additional controls would be needed before exposing it to untrusted users or deploying it publicly.



\## Testing



Run the automated test suite:



```powershell

pytest -v

```



The tests cover:



\- Successful primary model responses.

\- Automatic fallback when a requested model fails.

\- Handling of all-model failures.

\- Missing and invalid API keys.

\- Rate limiting.

\- Circuit breaker state transitions.



The implemented test suite has passed \*\*8 tests\*\* in the development environment.



\## Current Limitations



\- Designed and tested for local Ollama inference.

\- Circuit-breaker state is in-memory.

\- Rate limiting currently uses client IP addresses.

\- SQLite is used for local analytics.

\- The dashboard and API are separate processes.

\- Production deployment, distributed state, and multi-user authorization require further work.



\## Future Improvements



\- Add cloud LLM providers.

\- Add configurable routing strategies.

\- Add request and response caching.

\- Add token-based usage quotas.

\- Add persistent circuit-breaker state.

\- Add Docker support.

\- Add structured observability and distributed tracing.

\- Add production deployment and load testing.



\## Author



\*\*Shashank Gadling\*\*



\- GitHub: https://github.com/herman5723

\- LinkedIn: https://www.linkedin.com/in/shashank-gadling-598909229



\## License



This project is currently published without an explicit open-source license. All rights reserved unless a license is added to the repository.


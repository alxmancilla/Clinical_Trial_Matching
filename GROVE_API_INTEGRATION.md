# API Integration Guide

This document explains how the Clinical Trial Matching Platform integrates with Grove AI (LLM) and MongoDB AI (embeddings) using **HTTP requests** instead of standard SDKs.

## Overview

### Grove AI (LLM Provider)
Grove AI provides an enterprise gateway for LLM access with custom authentication. Unlike standard OpenAI API which uses `Authorization: Bearer` headers, Grove AI uses a custom `api-key` header. We use **HTTP requests via `httpx`** for full control.

### MongoDB AI (Embedding Provider)
MongoDB AI provides Voyage embeddings through a unified endpoint. We use **direct HTTP requests** to the MongoDB AI endpoint instead of the Voyage SDK for enterprise compatibility.

## Configuration

### Environment Variables

```env
GROVE_API_KEY=your-grove-api-key-here
# Set to the BASE URL — do NOT include /chat/completions
# The app strips that suffix automatically if it's accidentally included.
GROVE_ENDPOINT=https://grove-gateway-prod.azure-api.net/grove-foundry-prod/openai/v1
OPENAI_MODEL=gpt-4o

VOYAGE_API_KEY=your-voyage-api-key-here
VOYAGE_ENDPOINT=https://ai.mongodb.com/v1/embeddings
```

### Key Differences from Standard OpenAI

| Aspect | Standard OpenAI | Grove AI |
|--------|----------------|----------|
| **Authentication Header** | `Authorization: Bearer {key}` | `api-key: {key}` |
| **Endpoint** | `https://api.openai.com/v1` | Custom Grove base URL |
| **Token Parameter** | `max_tokens` | `max_completion_tokens` |
| **API Key Format** | Starts with `sk-` | Custom format |
| **URL config** | Full completions path | Base URL only — app appends `/chat/completions` |

**Auto-normalization**: `app/config.py` includes a `@field_validator` that automatically strips `/chat/completions` from `GROVE_ENDPOINT` if it is accidentally set to the full path, so both formats work.

## Implementation Details

### 1. Direct HTTP Requests (Testing)

For testing and direct API calls, use `httpx` with custom headers:

```python
import httpx
import os

headers = {
    "Content-Type": "application/json",
    "api-key": os.getenv("GROVE_API_KEY")
}

payload = {
    "model": os.getenv("OPENAI_MODEL"),
    "messages": [
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": "Hello!"}
    ],
    "max_completion_tokens": 50
}

async with httpx.AsyncClient() as client:
    response = await client.post(
        os.getenv("GROVE_ENDPOINT"),
        headers=headers,
        json=payload,
        timeout=30.0
    )
    result = response.json()
```

### 2. LangChain Integration (Agents)

For LangChain agents, configure the `ChatOpenAI` client with a custom HTTP client:

```python
from langchain_openai import ChatOpenAI
import httpx
from app.config import settings

# Create HTTP client with custom headers
http_client = httpx.Client(
    headers={"api-key": settings.grove_api_key}
)

# Initialize LangChain LLM
llm = ChatOpenAI(
    model=settings.openai_model,
    temperature=settings.agent_temperature,
    api_key=settings.grove_api_key,
    base_url=settings.grove_endpoint,
    http_client=http_client
)
```

### 3. MongoDB AI Integration (Voyage Embeddings via HTTP)

For MongoDB AI embeddings using direct HTTP requests:

```python
import httpx
from app.config import settings

# Generate embeddings via HTTP request
headers = {
    "Content-Type": "application/json",
    "Authorization": f"Bearer {settings.voyage_api_key}"
}

payload = {
    "input": "Stage IV lung cancer with PD-L1 expression",
    "model": "voyage-large-2"
}

async with httpx.AsyncClient() as client:
    response = await client.post(
        settings.voyage_endpoint,
        headers=headers,
        json=payload,
        timeout=30.0
    )

    result = response.json()
    embedding = result["data"][0]["embedding"]  # 1024-dimensional vector
```

**Configuration in `app/services/vector_service.py`**:
```python
class VectorSearchService:
    def __init__(self):
        # HTTP-based approach instead of SDK
        self.voyage_endpoint = settings.voyage_endpoint
        self.voyage_api_key = settings.voyage_api_key
        self.model = "voyage-large-2"

    async def generate_embedding(self, text: str):
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.voyage_api_key}"
        }

        payload = {"input": text, "model": self.model}

        async with httpx.AsyncClient() as client:
            response = await client.post(
                self.voyage_endpoint,
                headers=headers,
                json=payload,
                timeout=30.0
            )

            result = response.json()
            return result["data"][0]["embedding"]
```

## Files Modified for Custom Endpoint Integration

### Core Configuration
- **`app/config.py`** - Added `grove_api_key`, `grove_endpoint`, `openai_model`, `voyage_endpoint` settings
- **`.env.example`** - Updated with Grove AI and Voyage AI endpoint templates

### Agent Files
All agent files now use custom HTTP client with `api-key` header:
- **`app/agents/event_agent.py`** - Event interpretation agent
- **`app/agents/eligibility_agent.py`** - Eligibility reasoning agent
- **`app/agents/explanation_agent.py`** - Explanation generation agent

### Vector Search Service
- **`app/services/vector_service.py`** - Updated to use custom `voyage_endpoint`

### Testing
- **`run_demo.py`** - Main demo script that tests all endpoints and functionality
- **`debug_vector_search.py`** - Debug utility for testing vector search functionality

### Documentation
- **`README.md`** - Updated prerequisites and configuration
- **`SETUP_GUIDE.md`** - Updated API key section and testing instructions
- **`PROJECT_SUMMARY.md`** - Updated technology stack
- **`ARCHITECTURE.md`** - Updated technology references

## Testing the Integration

### Quick Test

Run the verification script:

```bash
python quick_test.py
```

This will test:
- ✓ Environment variables are set
- ✓ Grove AI API connectivity
- ✓ Correct headers and payload format
- ✓ Model configuration

### Manual Test

```bash
python -c "
import httpx
import os
from dotenv import load_dotenv

load_dotenv()

headers = {
    'Content-Type': 'application/json',
    'api-key': os.getenv('GROVE_API_KEY')
}

payload = {
    'model': os.getenv('OPENAI_MODEL'),
    'messages': [
        {'role': 'system', 'content': 'You are a helpful assistant.'},
        {'role': 'user', 'content': 'Say Hello, Grove Gateway is working!'}
    ],
    'max_completion_tokens': 50
}

response = httpx.post(
    os.getenv('GROVE_ENDPOINT'),
    headers=headers,
    json=payload,
    timeout=30.0
)

print('Status:', response.status_code)
if response.status_code == 200:
    result = response.json()
    print('Response:', result['choices'][0]['message']['content'])
else:
    print('Error:', response.text)
"
```

## Troubleshooting

### Authentication Error

**Error**: `401 Unauthorized` or `403 Forbidden`

**Solutions**:
- Verify `GROVE_API_KEY` is correct
- Ensure you're using `api-key` header, not `Authorization`
- Check with your Grove AI administrator for access

### Connection Error

**Error**: `Connection timeout` or `Cannot connect`

**Solutions**:
- Verify `GROVE_ENDPOINT` URL is correct
- Check network connectivity
- Ensure no firewall blocking the endpoint

### Model Not Found

**Error**: `Model not found` or `Invalid model`

**Solutions**:
- Verify `OPENAI_MODEL` is supported by your Grove instance
- Common models: `gpt-4o`, `gpt-4-turbo`, `gpt-3.5-turbo`
- Check with your administrator for available models

## Best Practices

1. **Environment Variables**: Always use environment variables, never hardcode credentials
2. **Timeout Settings**: Set appropriate timeouts (30s recommended) for LLM calls
3. **Error Handling**: Implement fallback logic when Grove API is unavailable
4. **Logging**: Log API errors for debugging (without exposing credentials)
5. **Rate Limiting**: Respect rate limits set by your Grove AI instance

## Security Notes

- **Never commit** `.env` file to version control
- **Rotate keys** regularly as per your organization's policy
- **Use HTTPS** - Grove endpoints should always use HTTPS
- **Monitor usage** - Track API usage for cost management

## Support

For Grove AI specific issues:
- Contact your Grove AI administrator
- Check internal documentation for your Grove instance
- Verify endpoint URL and authentication method

For application issues:
- Check logs in the application
- Run `python quick_test.py` for diagnostics
- Review error messages in the console


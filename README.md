# Ollama Tools Bridge

A MITM proxy solution that bridges VS Code GitHub Copilot (or other OpenAI-compatible clients) to local Ollama models, enabling you to use local open-source LLMs as a drop-in replacement for Copilot.

## Overview

This project sets up a man-in-the-middle (MITM) proxy using `mitmproxy` to intercept Copilot API requests and redirect them to a local Ollama instance. This allows you to:

- Use local open-source models (Llama, Mistral, etc.) instead of cloud-based Copilot
- Keep your code and queries private and on-device
- Experiment with different models and configurations
- Reduce API costs by running models locally

## Architecture

```
VS Code Copilot
      ↓
  [mitmproxy] (Port 11434 - external)
      ↓
  [ollama_rewrite.py] (Traffic interceptor)
      ↓
  Ollama API (Port 11436 via host.docker.internal)
      ↓
  Local LLM Models
```

## Prerequisites

### Windows (With Docker)
- Docker Desktop installed and running
- PowerShell or Command Prompt

### Supported Models
- Llama 3.2 (3B, 7B, 8B versions)
- Mistral
- Other Ollama-compatible models

## Installation & Setup

### 1. Start Ollama and mitmproxy with Docker Compose

```bash
docker-compose up -d
```

This will start:
- **Ollama service** on port 11436 (accessible from host) and 11434 internally
- **mitmproxy service** on port 11434 (intercepts traffic) and 8081 (web UI)

### 2. Download a Model

Run the batch script to pull a model into the container:

```bash
install_docker_ollama_model.bat
```

This downloads `llama3.2:3b` by default. To use a different model, modify the script or run:

```bash
docker exec -it ollama_local ollama pull <model-name>
```

Available models: `llama3.2`, `mistral`, `neural-chat`, etc.

### 3. Configure VS Code Copilot

Update your Copilot settings to point to the local proxy:

1. Open VS Code settings or configuration file
2. Set the API endpoint to: `http://localhost:11434`
3. Set the API key to any value (it's ignored by the proxy)

Alternatively, use an OpenAI-compatible client (e.g., LiteLLM, Ollama client) configured to use `http://localhost:11434`

## Project Structure

```
ollama-tools-bridge/
├── docker-compose.yml          # Docker services definition
├── ollama_rewrite.py           # mitmproxy script for traffic interception
├── ollama_local_serve.ps1      # PowerShell script for local Ollama (Windows)
├── install_docker_ollama_model.bat  # Model download script
├── ollama_data/                # Ollama models and data (persisted)
├── mitm_data/                  # mitmproxy certificates and config
└── README.md                   # This file
```

## How It Works

### `ollama_rewrite.py`
This mitmproxy script intercepts all incoming requests and:
1. Captures the request from Copilot (typically OpenAI-compatible format)
2. Redirects it to the local Ollama API
3. Logs the full request/response for debugging, including JSON validation
4. Sets proper Content-Type headers and validates response format
5. Returns the Ollama response to Copilot

**Key Settings:**
- `OLLAMA_API_HOST`: Set to `host.docker.internal` (allows container to reach Windows host)
- `OLLAMA_API_PORT`: Port where Ollama listens (11436)

### `docker-compose.yml`
Defines two services:
- **Ollama**: Runs the local LLM backend
  - Internal port: 11434 (where Ollama listens)
  - External port: 11436 (accessible from Windows host)
  - Environment: `OLLAMA_HOST=0.0.0.0:11434`
- **mitmproxy**: Runs the proxy server
  - Port 11434: Proxy endpoint (receives traffic on 8080 internally)
  - Port 8081: Web UI for monitoring traffic
  - Runs with `mitmweb` and loads `ollama_rewrite.py` script
  - Web password: `Password`

**GPU Support:**
The Docker Compose file includes GPU configuration via NVIDIA Docker runtime. Uncomment the GPU section in the deploy resources if you have an NVIDIA GPU.

## Usage

### View mitmproxy Web UI
Open browser to: `http://localhost:8081`
- Password: `Password` (set in docker-compose.yml)
- Monitor all proxied requests in real-time

### Check Logs
```bash
docker logs -f mitmproxy_ollama
docker logs -f ollama_local
```

### Stop Services
```bash
docker-compose down
```

### Remove All Data (Reset)
```bash
docker-compose down -v
```

## Performance Tips

1. **Model Selection**: Smaller models (3B) run faster but with lower quality. Larger models (7B+) need more VRAM.
2. **Context Length**: Adjust `OLLAMA_CONTEXT_LENGTH` in scripts based on your GPU memory
3. **GPU Acceleration**: Ensure NVIDIA Docker runtime is configured for GPU support
4. **Caching**: Ollama caches models in `ollama_data/` - first run downloads the model, subsequent runs are instant

## Troubleshooting

### Models not downloading
- Check Docker container is running: `docker ps`
- Manual pull: `docker exec -it ollama_local ollama list`

### Proxy not intercepting traffic
- Verify mitmproxy is running: `http://localhost:8081`
- Check logs: `docker logs mitmproxy_ollama`
- Ensure VS Code Copilot points to `http://localhost:11434`

### Connection refused errors
- Verify all Docker services are running: `docker-compose ps`
- Check port availability (11434, 11436, 8081)

### Out of memory errors
- Reduce model size or context length
- Check GPU VRAM: `nvidia-smi`

## Configuration

### Custom Ollama Port
Edit `docker-compose.yml` and `ollama_rewrite.py`:
```yaml
# In docker-compose.yml
ports:
  - "XXXX:11434"  # Change left number

# In ollama_rewrite.py
OLLAMA_API_PORT = XXXX  # Match the internal port
```

### Change mitmproxy Password
Edit `docker-compose.yml`:
```yaml
command: >
  ...
  --set web_password='YourPassword'
```

### Add Custom Models
```bash
docker exec -it ollama_local ollama pull <model-name>
```

## Supported OpenAI-Compatible Endpoints

The proxy converts Copilot requests to the following Ollama endpoints:
- `/v1/chat/completions` → `/api/chat`
- `/v1/completions` → `/api/generate`
- `/v1/models` → `/api/tags`
- `/v1/embeddings` → `/api/embed`

## Limitations

- Works only with OpenAI-compatible API clients
- Local processing means slower response times vs cloud APIs
- Model quality depends on model size and available VRAM
- Currently configured for text completion (not multimodal)

## License

This project is provided as-is for local development and testing purposes.

## Resources

- [Ollama Documentation](https://ollama.ai)
- [mitmproxy Documentation](https://docs.mitmproxy.org)
- [OpenAI API Reference](https://platform.openai.com/docs/api-reference)

---

**Note**: For best results, use this setup with:
- VS Code Copilot Chat
- LiteLLM proxy
- Ollama CLI client
- Any OpenAI-compatible application

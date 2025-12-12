# ollama_rewrite.py

import sys
import json
from mitmproxy import http

# IP address and port of the Ollama service as seen from the Docker network
OLLAMA_API_HOST = "host.docker.internal"
OLLAMA_API_PORT = 11436

def log(message):
    """Print message with immediate flush for real-time logging."""
    print(message, file=sys.stderr, flush=True)

def request(flow: http.HTTPFlow):
    """
    Intercept the request and modify it to redirect to Ollama.
    Capture the request data to pass to Ollama.
    """
    # Capture Copilot request data
    request_body = flow.request.get_text()

    # Replace host:
    flow.request.host = OLLAMA_API_HOST
    flow.request.port = OLLAMA_API_PORT
    flow.request.scheme = "http" 
    
    # Log redirection
    log(f"--> [PROXY] Redirecting to http://{OLLAMA_API_HOST}:{OLLAMA_API_PORT}{flow.request.path}")
    log(f"--> [REQUEST] Body: {request_body}")


def response(flow: http.HTTPFlow):
    """
    Intercept response from Ollama. Log the full data exchange.
    Ensure correct Content-Type and valid JSON.
    """
    if "copilot_request" in flow.metadata:
        copilot_req = flow.metadata["copilot_request"]
        response_body = flow.response.get_text()
        
        log(f"\n{'='*60}")
        log(f"COPILOT REQUEST:")
        log(f"Path: {copilot_req['path']}")
        log(f"Body: {copilot_req['body'][:200]}...")  # First 200 chars
        log(f"\nOLLAMA RAW RESPONSE:")
        log(f"Status: {flow.response.status_code}")
        log(f"Headers: {dict(flow.response.headers)}")
        log(f"Body Length: {len(response_body)} bytes")
        log(f"Body (first 500 chars): {response_body[:500]}")
        
        # Ensure correct headers
        flow.response.headers["Content-Type"] = "application/json; charset=utf-8"
        
        # Validate JSON
        try:
            response_json = json.loads(response_body)
            log(f"\n✓ JSON VALID")
            log(f"Top-level keys: {list(response_json.keys())}")
            
            if "choices" in response_json:
                choices = response_json.get("choices", [])
                log(f"✓ 'choices' field exists with {len(choices)} items")
                if choices and isinstance(choices[0], dict):
                    log(f"  First choice keys: {list(choices[0].keys())}")
            else:
                log(f"✗ MISSING 'choices' field - this is the problem!")
                
        except json.JSONDecodeError as e:
            log(f"✗ INVALID JSON: {e}")
        
        log(f"{'='*60}\n")
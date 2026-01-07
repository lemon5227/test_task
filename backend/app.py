import os
import json
import requests
from flask import Flask, request, jsonify
from flask_cors import CORS
try:
    from zai import ZhipuAiClient
except Exception:
    ZhipuAiClient = None
try:
    from openai import OpenAI
except Exception:
    OpenAI = None
from utils import read_config, write_config

app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "*"}})

SETUP_TOKEN = os.environ.get('SETUP_TOKEN')
DATA_PATH = '/data/config.json'


def init_client(key: str):
    """Return a client object. Prefer ZhipuAiClient (zai-sdk), fallback to OpenAI-style client, else None."""
    if ZhipuAiClient is not None:
        try:
            return ZhipuAiClient(api_key=key)
        except Exception:
            pass
    if OpenAI is not None:
        try:
            return OpenAI(api_key=key, base_url="https://open.bigmodel.cn")
        except Exception:
            pass
    return None


def extract_content_from_response(resp):
    """Try multiple ways to extract message text from various SDK/HTTP responses."""
    # OpenAI-like object
    try:
        return resp.choices[0].message.content
    except Exception:
        pass
    # dict-like
    try:
        return resp['choices'][0]['message']['content']
    except Exception:
        pass
    # zai-sdk iterable/stream chunk
    try:
        for chunk in resp:
            try:
                return chunk.choices[0].delta.content
            except Exception:
                return str(chunk)
    except Exception:
        pass
    # fallback
    return str(resp)


def call_bigmodel_via_http(api_key: str, payload: dict, timeout: int = 15):
    """Call the BigModel HTTP API (open.bigmodel.cn paas v4 chat completions)."""
    url = "https://open.bigmodel.cn/api/paas/v4/chat/completions"
    headers = {
        'Authorization': f'Bearer {api_key}',
        'Content-Type': 'application/json'
    }
    r = requests.post(url, json=payload, headers=headers, timeout=timeout)
    r.raise_for_status()
    return r.json()


@app.route('/health')
def health():
    return jsonify({'status': 'ok'})


@app.route('/set_api_key', methods=['POST'])
def set_api_key():
    # No longer protected by SETUP_TOKEN; allow direct API key set

    data = request.get_json() or {}
    api_key = data.get('api_key')
    if not api_key:
        return jsonify({'error': 'api_key required'}), 400

    # prepare a lightweight validation payload using GLM-4.5-Flash and disabled thinking (faster)
    payload = {
        'model': 'glm-4.5-flash',
        'messages': [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "Say OK."}
        ],
        'temperature': 0.0,
        'stream': False,
        'thinking': {'type': 'disabled'}
    }

    # attempt SDK validation first, fallback to HTTP
    try:
        client = init_client(api_key)
        if client is not None:
            try:
                # zai-sdk and OpenAI-like SDKs both support chat.completions.create
                test_resp = client.chat.completions.create(**payload)
                txt = extract_content_from_response(test_resp)
                if not txt:
                    return jsonify({'error': 'validation failed'}), 502
            except requests.HTTPError as he:
                raise
            except Exception:
                # if SDK call fails, try HTTP fallback
                resp_json = call_bigmodel_via_http(api_key, payload)
                if not resp_json or not resp_json.get('choices'):
                    return jsonify({'error': 'validation failed (http)'}), 502
        else:
            resp_json = call_bigmodel_via_http(api_key, payload)
            if not resp_json or not resp_json.get('choices'):
                return jsonify({'error': 'validation failed (http)'}), 502
    except requests.HTTPError as he:
        # If provider returns 429 (rate limit), persist the key but warn the user
        status_code = None
        try:
            status_code = he.response.status_code
        except Exception:
            status_code = None
        if status_code == 429:
            write_config({'api_key': api_key})
            return jsonify({'status': 'saved', 'warning': 'validation rate limited (429), key saved anyway'}), 200
        return jsonify({'error': 'validation http error', 'detail': str(he)}), 502
    except Exception as e:
        return jsonify({'error': 'validation error', 'detail': str(e)}), 502

    # persist the validated key
    write_config({'api_key': api_key})
    return jsonify({'status': 'ok'})


@app.route('/translate', methods=['POST'])
def translate():
    payload = request.get_json() or {}
    text = payload.get('text')
    if not text:
        return jsonify({'error': 'text required'}), 400

    cfg = read_config()
    api_key = cfg.get('api_key')
    if not api_key:
        return jsonify({'error': 'api_key not configured'}), 500

    # Instruction: ask model to return JSON with translation and keywords
    system_prompt = (
        "You are a helpful assistant. Given user input in Chinese, "
        "return a JSON object with two fields: 'translation' (English translation) "
        "and 'keywords' (an array of up to 5 keywords). Output only valid JSON."
    )

    payload = {
        'model': 'glm-4.5-flash',
        'messages': [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": text}
        ],
        'temperature': 0.0,
        'stream': False,
        'thinking': {'type': 'disabled'},
        'response_format': {'type': 'text'}
    }

    try:
        client = init_client(api_key)
        if client is not None:
            try:
                resp = client.chat.completions.create(**payload)
                content = extract_content_from_response(resp)
            except Exception:
                resp_json = call_bigmodel_via_http(api_key, payload)
                try:
                    content = resp_json['choices'][0]['message']['content']
                except Exception:
                    content = json.dumps(resp_json)
        else:
            resp_json = call_bigmodel_via_http(api_key, payload)
            try:
                content = resp_json['choices'][0]['message']['content']
            except Exception:
                content = json.dumps(resp_json)

        # try parse JSON
        try:
            data = json.loads(content)
            translation = data.get('translation')
            keywords = data.get('keywords')
            return jsonify({'translation': translation, 'keywords': keywords})
        except Exception:
            return jsonify({'translation': content, 'keywords': []})
    except requests.HTTPError as he:
        return jsonify({'error': 'request http error', 'detail': str(he)}), 502
    except Exception as e:
        return jsonify({'error': 'request failed', 'detail': str(e)}), 502


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8000)
import os
import json
import requests
from flask import Flask, request, jsonify
try:
    from openai import OpenAI
except Exception:
    OpenAI = None
from utils import read_config, write_config

app = Flask(__name__)

SETUP_TOKEN = os.environ.get('SETUP_TOKEN')
DATA_PATH = '/data/config.json'

def init_client(key: str):
    if OpenAI is None:
        try:
            client = init_client(api_key)
            if client is not None:
                test_resp = client.chat.completions.create(**payload)
                txt = None
                try:
                    txt = test_resp.choices[0].message.content
                except Exception:
                    txt = str(test_resp)
                if not txt:
                    return jsonify({'error': 'validation failed'}), 502
            else:
                resp_json = call_bigmodel_via_http(api_key, payload)
                if not resp_json or not resp_json.get('choices'):
                    return jsonify({'error': 'validation failed (http)'}), 502
        except requests.HTTPError as he:
            # If provider returns 429 (rate limit), persist the key but warn the user
            status_code = None
            try:
                status_code = he.response.status_code
            except Exception:
                status_code = None
            if status_code == 429:
                write_config({'api_key': api_key})
                return jsonify({'status': 'saved', 'warning': 'validation rate limited (429), key saved anyway'}), 200
            return jsonify({'error': 'validation http error', 'detail': str(he)}), 502
        except Exception as e:
            return jsonify({'error': 'validation error', 'detail': str(e)}), 502

    data = request.get_json() or {}
    api_key = data.get('api_key')
    if not api_key:
        return jsonify({'error':'api_key required'}), 400

    # validate key with a small test call
    # try SDK first, fallback to direct HTTP
    # prepare payload for BigModel GLM endpoint (use glm-4.5-flash and disable thinking to speed up)
    payload = {
        'model': 'glm-4.5-flash',
        'messages': [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "Say OK."}
        ],
        'temperature': 0.0,
        'stream': False,
        'thinking': {'type': 'disabled'}
    }
    try:
        client = init_client(api_key)
        if client is not None:
            test_resp = client.chat.completions.create(**payload)
            try:
                txt = test_resp.choices[0].message.content
            except Exception:
                txt = str(test_resp)
            if not txt:
                return jsonify({'error': 'validation failed'}), 502
        else:
            # SDK unavailable or failed to init — use HTTP
            resp_json = call_bigmodel_via_http(api_key, payload)
            # basic success condition: response has choices with message
            if not resp_json or not resp_json.get('choices'):
                return jsonify({'error': 'validation failed (http)'}), 502
    except requests.HTTPError as he:
        return jsonify({'error': 'validation http error', 'detail': str(he)}), 502
    except Exception as e:
        return jsonify({'error': 'validation error', 'detail': str(e)}), 502

    # persist
    write_config({'api_key': api_key})
    return jsonify({'status':'ok'})

@app.route('/translate', methods=['POST'])
def translate():
    payload = request.get_json() or {}
    text = payload.get('text')
    if not text:
        return jsonify({'error':'text required'}), 400

    cfg = read_config()
    api_key = cfg.get('api_key')
    if not api_key:
        return jsonify({'error':'api_key not configured'}), 500

    client = init_client(api_key)
    # Instruct model to return JSON with translation and keywords
    system_prompt = (
        "You are a helpful assistant. Given user input in Chinese, "
        "return a JSON object with two fields: 'translation' (English translation) "
        "and 'keywords' (an array of up to 5 keywords). Output only valid JSON."
    )
    payload = {
        'model': 'glm-4.5-flash',
        'messages': [
            {"role":"system","content":system_prompt},
            {"role":"user","content": text}
        ],
        'temperature': 0.0,
        'stream': False,
        'thinking': {'type': 'disabled'},
        'response_format': {'type': 'text'}
    }
    try:
        client = init_client(api_key)
        if client is not None:
            try:
                resp = client.chat.completions.create(**payload)
                content = None
                try:
                    content = resp.choices[0].message.content
                except Exception:
                    content = str(resp)
            except Exception:
                # if SDK call fails, fallback to HTTP
                resp_json = call_bigmodel_via_http(api_key, payload)
                try:
                    content = resp_json['choices'][0]['message']['content']
                except Exception:
                    content = json.dumps(resp_json)
        else:
            resp_json = call_bigmodel_via_http(api_key, payload)
            try:
                content = resp_json['choices'][0]['message']['content']
            except Exception:
                content = json.dumps(resp_json)

        # try parse JSON
        try:
            data = json.loads(content)
            translation = data.get('translation')
            keywords = data.get('keywords')
            return jsonify({'translation': translation, 'keywords': keywords})
        except Exception:
            return jsonify({'translation': content, 'keywords': []})
    except requests.HTTPError as he:
        return jsonify({'error': 'request http error', 'detail': str(he)}), 502
    except Exception as e:
        return jsonify({'error':'request failed','detail':str(e)}), 502

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8000)

import json
import urllib.request
import urllib.error

def validate_groq_key(api_key):
    api_key = api_key.strip()

    if not api_key:
        return False, "API key cannot be empty."

    request = urllib.request.Request(
        "https://api.groq.com/openai/v1/models",
        headers={
            "Authorization": "Bearer " + api_key,
            "Content-Type": "application/json",
            "User-Agent": "Ghost141/7.0"
        },
        method="GET"
    )

    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            data = json.loads(response.read().decode("utf-8"))

            if response.status == 200 and isinstance(data.get("data"), list):
                return True, "API key verified successfully."

            return False, "Unexpected API response."

    except urllib.error.HTTPError as error:
        return False, f"Groq API returned HTTP {error.code}."

    except urllib.error.URLError:
        return False, "Unable to connect to Groq API."

    except Exception as error:
        return False, f"Validation failed: {type(error).__name__}."

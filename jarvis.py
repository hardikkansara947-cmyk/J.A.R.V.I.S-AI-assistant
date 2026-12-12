import requests

URL = "http://127.0.0.1:8080/v1/chat/completions"

messages = [
    {
        "role": "system",
        "content": (
            "You are JARVIS, a natural, intelligent personal AI assistant. "
            "Speak naturally and concisely. Do not claim to have abilities "
            "you have not been given through tools."
        )
    }
]

print("JARVIS online. Type 'exit' to quit.\n")

while True:
    user = input("You: ")

    if user.lower() == "exit":
        break

    messages.append({
        "role": "user",
        "content": user
    })

    try:
        response = requests.post(
            URL,
            json={
                "messages": messages,
                "temperature": 0.7,
                "max_tokens": 500
            },
            timeout=120
        )

        response.raise_for_status()
        data = response.json()

        answer = data["choices"][0]["message"]["content"]

        messages.append({
            "role": "assistant",
            "content": answer
        })

        print(f"JARVIS: {answer}\n")

    except Exception as e:
        print(f"JARVIS error: {e}\n")

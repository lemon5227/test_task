from zai import ZhipuAiClient

key = "b393b0d013fe41c5af7911f751478175.saQ4FrPWCtQgwOmo"
client = ZhipuAiClient(api_key=key)

resp = client.chat.completions.create(
    model="glm-4.5-flash",
    messages=[
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": "请简短介绍人工智能的发展历程"}
    ],
    thinking={"type": "disabled"},
    stream=False,
    max_tokens=512,
    temperature=0.2
)

# If streaming is False, resp should be an iterable or a response object depending on SDK.
try:
    # try iterable
    for chunk in resp:
        print(chunk)
except Exception:
    print(resp)

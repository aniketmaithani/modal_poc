import json

# 10 test prompts - split evenly across 3 models
data = {
    "prompts": [
        # Llama3.2 - 4 prompts
        {"prompt": "What is artificial intelligence?", "model": "llama3.2"},
        {"prompt": "Explain machine learning in simple terms", "model": "llama3.2"},
        {"prompt": "What is deep learning?", "model": "llama3.2"},
        {"prompt": "Describe neural networks", "model": "llama3.2"},
        # Phi3 - 3 prompts
        {"prompt": "What is cloud computing?", "model": "phi3"},
        {"prompt": "Explain blockchain technology", "model": "phi3"},
        {"prompt": "What is quantum computing?", "model": "phi3"},
        # Mistral - 3 prompts
        {"prompt": "Write a haiku about technology", "model": "mistral"},
        {"prompt": "Explain edge computing", "model": "mistral"},
        {"prompt": "What is IoT?", "model": "mistral"},
    ]
}

# Save
with open("sample_10.json", "w") as f:
    json.dump(data, f, indent=2)

print("✓ Created sample_10.json with 10 prompts")
print(f"  - llama3.2: 4 prompts")
print(f"  - phi3: 3 prompts")
print(f"  - mistral: 3 prompts")
print(f"\nCurl usage:")
print(
    f'  curl -X POST $API_URL/submit -H "Content-Type: application/json" -d @sample_10.json'
)

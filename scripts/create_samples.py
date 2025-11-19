#!/usr/bin/env python3
"""
Generate Sample Data
Create sample JSON files for testing the API
"""

import json
import os
from pathlib import Path

SAMPLES_DIR = Path(__file__).parent.parent / "data" / "samples"


def create_sample_10():
    """Create 10 prompts sample"""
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

    filename = SAMPLES_DIR / "sample_10.json"
    with open(filename, "w") as f:
        json.dump(data, f, indent=2)

    print(f"✓ Created {filename}")
    print(f"  - llama3.2: 4 prompts")
    print(f"  - phi3: 3 prompts")
    print(f"  - mistral: 3 prompts")


def create_sample_50():
    """Create 50 prompts sample"""
    topics = [
        "artificial intelligence",
        "machine learning",
        "deep learning",
        "neural networks",
        "natural language processing",
        "computer vision",
        "reinforcement learning",
        "transfer learning",
        "generative AI",
        "large language models",
        "transformers",
        "attention mechanisms",
        "gradient descent",
        "backpropagation",
        "convolutional neural networks",
        "recurrent neural networks",
        "GANs",
    ]

    models = ["llama3.2", "phi3", "mistral"]

    prompts = []
    for i, topic in enumerate(topics * 3):
        if len(prompts) >= 50:
            break
        prompts.append(
            {
                "prompt": f"Explain {topic} in detail",
                "model": models[i % len(models)],
            }
        )

    data = {"prompts": prompts[:50]}

    filename = SAMPLES_DIR / "sample_50.json"
    with open(filename, "w") as f:
        json.dump(data, f, indent=2)

    model_counts = {}
    for p in data["prompts"]:
        model_counts[p["model"]] = model_counts.get(p["model"], 0) + 1

    print(f"\n✓ Created {filename}")
    for model, count in model_counts.items():
        print(f"  - {model}: {count} prompts")


def create_sample_mixed():
    """Create mixed tasks sample"""
    data = {
        "prompts": [
            # Different types of tasks
            {"prompt": "Write a short poem about AI", "model": "llama3.2"},
            {"prompt": "Explain quantum entanglement", "model": "phi3"},
            {"prompt": "Create a haiku about coding", "model": "mistral"},
            {
                "prompt": "List 5 benefits of cloud computing",
                "model": "llama3.2",
            },
            {
                "prompt": "What are the ethical concerns of AI?",
                "model": "phi3",
            },
            {
                "prompt": "Describe the future of technology",
                "model": "mistral",
            },
            {
                "prompt": "Explain blockchain in one sentence",
                "model": "llama3.2",
            },
            {"prompt": "What is edge AI?", "model": "phi3"},
            {
                "prompt": "Write a creative story about robots",
                "model": "mistral",
            },
            {
                "prompt": "Compare supervised and unsupervised learning",
                "model": "llama3.2",
            },
        ]
    }

    filename = SAMPLES_DIR / "sample_mixed.json"
    with open(filename, "w") as f:
        json.dump(data, f, indent=2)

    print(f"\n✓ Created {filename}")
    print(f"  - Mixed task types across models")


def main():
    """Generate all sample files"""
    print("🎲 Generating sample data files...\n")

    # Create directory
    SAMPLES_DIR.mkdir(parents=True, exist_ok=True)

    # Generate samples
    create_sample_10()
    create_sample_50()
    create_sample_mixed()

    print("\n✅ All sample files created successfully!")
    print(f"\nLocation: {SAMPLES_DIR}")
    print("\nYou can use these files with:")
    print("  python scripts/test_api.py")


if __name__ == "__main__":
    main()

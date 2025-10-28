import os
from typing import List, Dict

# Folder where all knowledge base text files are stored
DOCS_DIR = os.path.join(os.path.dirname(__file__), "sample_docs")

def load_text_documents() -> List[Dict[str, str]]:
    """
    Loads all .txt or .md files from sample_docs and returns a list of dicts:
    [
        { "id": filename, "text": "file contents" },
        ...
    ]
    If no files are found, it automatically creates 3 clean topic documents.
    """
    docs = []

    # Ensure the docs folder exists
    if not os.path.exists(DOCS_DIR):
        os.makedirs(DOCS_DIR)

    # ✅ If directory is empty, create sample topic-based documents
    if len(os.listdir(DOCS_DIR)) == 0:
        sample_docs = {
            "ai.txt": (
                "Artificial Intelligence (AI) is the simulation of human intelligence by machines. "
                "It allows systems to learn from data, reason about situations, and make decisions. "
                "AI is used in many fields including healthcare, finance, robotics, and education. "
                "The main goal of AI is to create systems that can think, learn, and act like humans."
            ),
            "ml.txt": (
                "Machine Learning (ML) is a subset of AI that focuses on building systems "
                "that automatically improve from experience without being explicitly programmed. "
                "ML algorithms learn from data to make predictions or decisions. "
                "There are three main types: supervised learning, unsupervised learning, and reinforcement learning."
            ),
            "deep_learning.txt": (
                "Deep Learning (DL) is a specialized branch of Machine Learning "
                "that uses artificial neural networks with multiple layers. "
                "These layers automatically learn complex patterns and features from large datasets. "
                "Deep learning is widely used in image recognition, natural language processing, "
                "speech recognition, and autonomous driving applications."
            ),
        }

        for fname, text in sample_docs.items():
            fpath = os.path.join(DOCS_DIR, fname)
            with open(fpath, "w", encoding="utf-8") as f:
                f.write(text)
        print(f"✅ Created {len(sample_docs)} sample knowledge base files in {DOCS_DIR}")

    # ✅ Read all .txt and .md files
    for fname in os.listdir(DOCS_DIR):
        if fname.lower().endswith((".txt", ".md")):
            path = os.path.join(DOCS_DIR, fname)
            try:
                with open(path, "r", encoding="utf-8") as f:
                    text = f.read().strip()
                if text:  # Only add non-empty files
                    docs.append({"id": fname, "text": text})
            except Exception as e:
                print(f"⚠️ Error reading {fname}: {e}")

    # ✅ Return the list of documents
    return docs

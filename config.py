"""Configuration for PDF extraction evaluation."""

import os
from pathlib import Path

# Base paths
PROJECT_ROOT = Path(__file__).parent
OUTPUT_DIR = PROJECT_ROOT / "outputs"
SAMPLES_DIR = PROJECT_ROOT / "samples"

# Ensure directories exist
OUTPUT_DIR.mkdir(exist_ok=True)
SAMPLES_DIR.mkdir(exist_ok=True)

# OpenAI API settings
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = "gpt-4o"  # Using GPT-4o for best performance and quality

# Evaluation queries with expected answers
EVALUATION_QUERIES = [
    {
        "id": "Q1",
        "query": "Summarize the PDF",
        "expected_answer": "The paper 'Attention Is All You Need' introduces the Transformer model, which replaces recurrence and convolutions with self-attention mechanisms. It describes the architecture (encoder-decoder with multi-head attention, feed-forward layers, positional encoding), training setup, and results. The Transformer achieves state-of-the-art BLEU scores on English-German (28.4) and English-French (41.8) translation, with lower computational cost. It generalizes well to other tasks such as constituency parsing."
    },
    {
        "id": "Q2",
        "query": "Explain the content of Figure 1",
        "expected_answer": "Figure 1 shows the overall Transformer architecture: the encoder on the left, consisting of stacked layers with multi-head self-attention and feed-forward sublayers, and the decoder on the right, which includes masked self-attention, encoder-decoder attention, and feed-forward sublayers. Both use residual connections and layer normalization."
    },
    {
        "id": "Q3",
        "query": "Explain the content of Table 2",
        "expected_answer": "Table 2 compares BLEU scores and training costs of various sequence-to-sequence models on English-German (EN-DE) and English-French (EN-FR) translation tasks. It shows that the Transformer achieves higher BLEU scores with significantly lower FLOP-based training costs compared to RNN- and CNN-based models. For example, Transformer big achieves 28.4 BLEU on EN-DE and 41.8 BLEU on EN-FR with lower training cost than GNMT or ConvS2S."
    },
    {
        "id": "Q4",
        "query": "Referring to Table 2, what is BLEU score EN-DE and EN-FR for MoE? What are BLEU scores for Transformer (base model) and Transformer (big)?",
        "expected_answer": "For MoE: EN-DE BLEU = 26.03, EN-FR BLEU = 40.56. For Transformer base: EN-DE BLEU = 27.3, EN-FR BLEU = 38.1. For Transformer big: EN-DE BLEU = 28.4, EN-FR BLEU = 41.8."
    },
    {
        "id": "Q5",
        "query": "According to Table 4, what are WSJ 23 F1 and Training for the Vinyals & Kaiser et al. parser? How about Huang & Harper (2009)?",
        "expected_answer": "Vinyals & Kaiser et al. (2014), WSJ-only discriminative: F1 = 88.3. Huang & Harper (2009), semi-supervised: F1 = 91.3."
    },
    {
        "id": "Q6",
        "query": "In Table 1, which layer type has the shortest maximum path length, and how does its per-layer complexity compare to convolutional layers with kernel size k?",
        "expected_answer": "Self-Attention has the shortest maximum path length (O(1)). Its per-layer complexity is O(n²·d), whereas convolutional layers have complexity O(k·n·d²)."
    },
    {
        "id": "Q7",
        "query": "According to Table 2, which non-Transformer single model achieved the highest BLEU score for EN-FR, and what was its training cost in FLOPs?",
        "expected_answer": "The non-Transformer single model with the highest EN-FR BLEU was ConvS2S, with BLEU = 40.46 and training cost = 1.5·10²⁰ FLOPs."
    },
    {
        "id": "Q8",
        "query": "From Table 3, when reducing the attention key size (dk), what trend is observed in BLEU scores, and which configuration achieved the lowest BLEU among the variations?",
        "expected_answer": "Reducing dk results in lower BLEU scores, indicating that smaller key sizes hurt model quality. The lowest BLEU reported among the listed variations was 23.7 (N=2, d_model=512, d_ff=2048, h=6)."
    },
    {
        "id": "Q9",
        "query": "Table 3 row (E) replaces sinusoidal encodings with positional embeddings. What were the perplexity and BLEU scores, and how do they compare to the base model?",
        "expected_answer": "Row (E) achieved perplexity 4.92 and BLEU 25.7. The base model had perplexity 4.92 and BLEU 25.8. The results are nearly identical, showing little difference between sinusoidal and learned positional encodings."
    },
    {
        "id": "Q10",
        "query": "In Table 4, how does the Transformer's WSJ-only discriminative performance compare to Petrov et al. (2006), and what does this imply about small-data regimes?",
        "expected_answer": "The Transformer (WSJ-only) achieved F1 91.3, while Petrov et al. (2006) achieved F1 90.4. This implies that the Transformer outperforms earlier discriminative parsers even in small-data regimes, overcoming limitations where RNNs typically struggled."
    }
]
"""LLM as Judge - Use GPT-4 to evaluate extraction quality and generate visualizations."""

import os
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any
from openai import OpenAI
import matplotlib.pyplot as plt
import numpy as np

from config import EVALUATION_QUERIES, OPENAI_API_KEY, OPENAI_MODEL
from extractors.pypdf2_extractor import PyPDF2Extractor
from extractors.pdfplumber_extractor import PDFPlumberExtractor
from extractors.pymupdf_extractor import PyMuPDFExtractor
from extractors.pdfminer_extractor import PDFMinerExtractor
from extractors.tabula_extractor import TabulaExtractor
from extractors.camelot_extractor import CamelotExtractor

# Try importing UnstructuredExtractor
try:
    from extractors.unstructured_extractor import UnstructuredExtractor
    UNSTRUCTURED_AVAILABLE = True
except ImportError:
    UNSTRUCTURED_AVAILABLE = False


class LLMJudge:
    """LLM Judge system - GPT-4 evaluates extraction quality."""

    def __init__(self, pdf_path: str):
        self.pdf_path = Path(pdf_path)
        self.timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        if not OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY not set. This tool requires GPT-4 access.")

        self.client = OpenAI(api_key=OPENAI_API_KEY)
        self.model = OPENAI_MODEL  # Using GPT-4o for both responses and judging

        # Initialize extractors
        self.extractors = self._initialize_extractors()
        self.extracted_texts = {}
        self.qa_responses = {}
        self.judge_scores = {}

    def _initialize_extractors(self):
        """Initialize available extractors."""
        extractors = []

        extractor_classes = [
            (PyPDF2Extractor, "PyPDF2"),
            (PDFPlumberExtractor, "PDFPlumber"),
            (PyMuPDFExtractor, "PyMuPDF"),
            (PDFMinerExtractor, "PDFMiner"),
            (TabulaExtractor, "Tabula"),
            (CamelotExtractor, "Camelot")
        ]

        for ExtractorClass, name in extractor_classes:
            try:
                extractors.append(ExtractorClass())
                print(f"[✓] Loaded {name}")
            except:
                print(f"[✗] Skip {name}")

        if UNSTRUCTURED_AVAILABLE:
            try:
                extractors.append(UnstructuredExtractor())
                print(f"[✓] Loaded Unstructured")
            except:
                pass

        return extractors

    def extract_texts(self):
        """Extract text using all methods."""
        print("\n" + "="*60)
        print("PHASE 1: TEXT EXTRACTION")
        print("="*60)

        for extractor in self.extractors:
            try:
                print(f"\n{extractor.name}: ", end="")
                result = extractor.extract_with_timing(self.pdf_path)
                text = result.get("extracted_text", "")
                self.extracted_texts[extractor.name] = {
                    "text": text[:15000],  # Limit for API
                    "length": len(text),
                    "time": result.get("extraction_time", 0)
                }
                print(f"{len(text):,} chars in {result.get('extraction_time', 0):.2f}s")
            except Exception as e:
                print(f"Failed: {e}")
                self.extracted_texts[extractor.name] = {
                    "text": "",
                    "length": 0,
                    "time": 0
                }

    def get_qa_response(self, text: str, query: str) -> str:
        """Get GPT-4 response for a query."""
        if not text:
            return "No text available"

        prompt = f"""Answer this question based on the PDF text:

Question: {query}

PDF Text:
{text}

Provide a direct, comprehensive answer."""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "Answer based on the PDF text provided."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=300,
                temperature=0.1
            )
            return response.choices[0].message.content.strip()
        except:
            return "Error generating response"

    def judge_response(self, query: str, response: str, expected_answer: str = None) -> Dict:
        """GPT-4 judges the quality of a response."""
        if expected_answer:
            judge_prompt = f"""As an expert judge, evaluate this response to the query by comparing it with the expected answer.

Query: {query}

Expected Answer: {expected_answer}

Actual Response: {response}

Evaluate on these criteria (score 1-10 for each):
1. Accuracy: How correct is the information compared to the expected answer?
2. Completeness: Does it cover all key points from the expected answer?
3. Clarity: Is the response clear and well-structured?
4. Relevance: Does it stay focused on the query?

Provide scores in this exact format:
ACCURACY: [score]
COMPLETENESS: [score]
CLARITY: [score]
RELEVANCE: [score]
OVERALL: [average score]
BRIEF_FEEDBACK: [one sentence about how well it matches expected answer]"""
        else:
            judge_prompt = f"""As an expert judge, evaluate this response to the query.

Query: {query}

Response: {response}

Evaluate on these criteria (score 1-10 for each):
1. Accuracy: Is the information correct?
2. Completeness: Does it fully answer the question?
3. Clarity: Is the response clear and well-structured?
4. Relevance: Does it stay focused on the query?

Provide scores in this exact format:
ACCURACY: [score]
COMPLETENESS: [score]
CLARITY: [score]
RELEVANCE: [score]
OVERALL: [average score]
BRIEF_FEEDBACK: [one sentence feedback]"""

        try:
            judgment = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are an expert judge evaluating response quality."},
                    {"role": "user", "content": judge_prompt}
                ],
                max_tokens=200,
                temperature=0.1
            )

            result_text = judgment.choices[0].message.content

            # Parse scores
            scores = {}
            for line in result_text.split('\n'):
                if ':' in line:
                    key, value = line.split(':', 1)
                    key = key.strip().upper()
                    if key in ['ACCURACY', 'COMPLETENESS', 'CLARITY', 'RELEVANCE', 'OVERALL']:
                        try:
                            scores[key.lower()] = float(value.strip().split()[0])
                        except:
                            scores[key.lower()] = 5.0
                    elif key == 'BRIEF_FEEDBACK':
                        scores['feedback'] = value.strip()

            # Ensure all scores exist
            for criterion in ['accuracy', 'completeness', 'clarity', 'relevance']:
                if criterion not in scores:
                    scores[criterion] = 5.0

            if 'overall' not in scores:
                scores['overall'] = np.mean([scores['accuracy'], scores['completeness'],
                                            scores['clarity'], scores['relevance']])

            return scores

        except Exception as e:
            return {
                'accuracy': 5.0,
                'completeness': 5.0,
                'clarity': 5.0,
                'relevance': 5.0,
                'overall': 5.0,
                'feedback': 'Evaluation error'
            }

    def run_evaluation(self):
        """Run Q&A and judging for all methods."""
        print("\n" + "="*60)
        print("PHASE 2: Q&A AND JUDGING")
        print("="*60)

        for query_data in EVALUATION_QUERIES:
            q_id = query_data["id"]
            query = query_data["query"]
            expected = query_data.get("expected_answer", None)

            print(f"\n{q_id}: {query}")
            print("-"*50)

            self.qa_responses[q_id] = {}
            self.judge_scores[q_id] = {}

            for method_name, extraction_data in self.extracted_texts.items():
                if extraction_data["text"]:
                    # Get response
                    response = self.get_qa_response(extraction_data["text"], query)
                    self.qa_responses[q_id][method_name] = response

                    # Judge response with expected answer
                    scores = self.judge_response(query, response, expected)
                    self.judge_scores[q_id][method_name] = scores

                    print(f"  {method_name}: Score {scores['overall']:.1f}/10")
                else:
                    self.qa_responses[q_id][method_name] = "No text extracted"
                    self.judge_scores[q_id][method_name] = {
                        'accuracy': 0, 'completeness': 0, 'clarity': 0,
                        'relevance': 0, 'overall': 0, 'feedback': 'No text'
                    }
                    print(f"  {method_name}: No text available")

    def generate_visualizations(self):
        """Generate visualization based on judge scores."""
        print("\n" + "="*60)
        print("PHASE 3: GENERATING VISUALIZATIONS")
        print("="*60)

        # Prepare data
        methods = list(self.extracted_texts.keys())
        n_methods = len(methods)
        n_queries = len(EVALUATION_QUERIES)

        # Create figure with subplots
        fig = plt.figure(figsize=(18, 14))

        # 1. Overall scores heatmap
        ax1 = plt.subplot(2, 3, 1)
        scores_matrix = np.zeros((n_queries, n_methods))
        for i, q_id in enumerate([f"Q{j+1}" for j in range(n_queries)]):
            for j, method in enumerate(methods):
                if q_id in self.judge_scores and method in self.judge_scores[q_id]:
                    scores_matrix[i, j] = self.judge_scores[q_id][method]['overall']

        im = ax1.imshow(scores_matrix, cmap='RdYlGn', vmin=0, vmax=10, aspect='auto')
        ax1.set_xticks(range(n_methods))
        ax1.set_xticklabels(methods, rotation=45, ha='right')
        ax1.set_yticks(range(n_queries))
        ax1.set_yticklabels([f"Q{i+1}" for i in range(n_queries)])
        ax1.set_title('Judge Scores Heatmap (0-10)', fontweight='bold')

        # Add text annotations
        for i in range(n_queries):
            for j in range(n_methods):
                text = ax1.text(j, i, f'{scores_matrix[i, j]:.1f}',
                              ha="center", va="center", color="black", fontsize=8)

        plt.colorbar(im, ax=ax1)

        # 2. Average scores by method
        ax2 = plt.subplot(2, 3, 2)
        avg_scores = [np.mean(scores_matrix[:, i]) for i in range(n_methods)]
        colors = plt.cm.viridis(np.linspace(0.3, 0.9, n_methods))
        bars = ax2.bar(methods, avg_scores, color=colors)
        ax2.set_ylim(0, 10)
        ax2.set_ylabel('Average Score')
        ax2.set_title('Average Judge Scores by Method', fontweight='bold')
        ax2.tick_params(axis='x', rotation=45)

        # Add value labels
        for bar, score in zip(bars, avg_scores):
            ax2.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.1,
                    f'{score:.1f}', ha='center', va='bottom')

        # 3. Criteria breakdown for best method
        ax3 = plt.subplot(2, 3, 3)
        best_method_idx = np.argmax(avg_scores)
        best_method = methods[best_method_idx]

        criteria_scores = {'accuracy': [], 'completeness': [], 'clarity': [], 'relevance': []}
        for q_id in [f"Q{i+1}" for i in range(n_queries)]:
            if q_id in self.judge_scores and best_method in self.judge_scores[q_id]:
                for criterion in criteria_scores:
                    criteria_scores[criterion].append(self.judge_scores[q_id][best_method][criterion])

        criteria_avgs = [np.mean(criteria_scores[c]) for c in criteria_scores]
        criteria_names = list(criteria_scores.keys())

        bars = ax3.bar(criteria_names, criteria_avgs, color='skyblue')
        ax3.set_ylim(0, 10)
        ax3.set_title(f'Best Method ({best_method}) - Criteria Breakdown', fontweight='bold')
        ax3.set_ylabel('Score')

        for bar, score in zip(bars, criteria_avgs):
            ax3.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.1,
                    f'{score:.1f}', ha='center', va='bottom')

        # 4. Score distribution
        ax4 = plt.subplot(2, 3, 4)
        all_scores = scores_matrix.flatten()
        ax4.hist(all_scores[all_scores > 0], bins=20, color='teal', edgecolor='black', alpha=0.7)
        ax4.set_xlabel('Score')
        ax4.set_ylabel('Frequency')
        ax4.set_title('Distribution of Judge Scores', fontweight='bold')
        ax4.axvline(np.mean(all_scores[all_scores > 0]), color='red',
                   linestyle='--', label=f'Mean: {np.mean(all_scores[all_scores > 0]):.1f}')
        ax4.legend()

        # 5. Query difficulty (average score per query)
        ax5 = plt.subplot(2, 3, 5)
        query_avgs = [np.mean(scores_matrix[i, :]) for i in range(n_queries)]
        query_labels = [f"Q{i+1}" for i in range(n_queries)]
        bars = ax5.bar(query_labels, query_avgs, color='coral')
        ax5.set_ylim(0, 10)
        ax5.set_xlabel('Query')
        ax5.set_ylabel('Average Score')
        ax5.set_title('Query Difficulty (Lower = Harder)', fontweight='bold')

        for bar, score in zip(bars, query_avgs):
            ax5.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.1,
                    f'{score:.1f}', ha='center', va='bottom')

        # 6. Extraction time vs score
        ax6 = plt.subplot(2, 3, 6)
        times = [self.extracted_texts[m]['time'] for m in methods]
        ax6.scatter(times, avg_scores, s=100, c=colors, alpha=0.7)
        for i, method in enumerate(methods):
            ax6.annotate(method, (times[i], avg_scores[i]),
                        xytext=(5, 5), textcoords='offset points', fontsize=8)
        ax6.set_xlabel('Extraction Time (seconds)')
        ax6.set_ylabel('Average Judge Score')
        ax6.set_title('Extraction Time vs Quality', fontweight='bold')

        plt.suptitle('LLM Judge Evaluation Results', fontsize=16, fontweight='bold')
        plt.tight_layout()

        # Save visualization
        viz_dir = Path("outputs/visualizations")
        viz_dir.mkdir(parents=True, exist_ok=True)
        viz_path = viz_dir / f"llm_judge_{self.timestamp}.png"
        plt.savefig(viz_path, dpi=150, bbox_inches='tight')
        print(f"Visualization saved: {viz_path}")

        return viz_path

    def save_qa_responses(self):
        """Save detailed Q&A responses for each method."""
        output_dir = Path("outputs/qa_responses")
        output_dir.mkdir(parents=True, exist_ok=True)

        # Save detailed Q&A responses
        qa_file = output_dir / f"qa_detailed_{self.timestamp}.txt"
        with open(qa_file, 'w', encoding='utf-8') as f:
            f.write("="*80 + "\n")
            f.write("DETAILED Q&A RESPONSES\n")
            f.write(f"Model: {self.model}\n")
            f.write(f"Timestamp: {self.timestamp}\n")
            f.write("="*80 + "\n\n")

            for query_data in EVALUATION_QUERIES:
                q_id = query_data["id"]
                query = query_data["query"]
                expected = query_data.get("expected_answer", "")

                f.write(f"{q_id}: {query}\n")
                f.write("="*70 + "\n")

                if expected:
                    f.write("\nEXPECTED ANSWER:\n")
                    f.write("-"*40 + "\n")
                    f.write(f"{expected}\n\n")

                for method in self.extracted_texts.keys():
                    if q_id in self.qa_responses and method in self.qa_responses[q_id]:
                        f.write(f"[{method}]\n")
                        f.write("-"*40 + "\n")
                        f.write(f"{self.qa_responses[q_id][method]}\n\n")

                f.write("\n")

        print(f"Q&A responses saved: {qa_file}")
        return qa_file

    def save_raw_responses(self):
        """Save raw responses with timestamp."""
        output_dir = Path("outputs/raw_responses")
        output_dir.mkdir(parents=True, exist_ok=True)

        # Save raw responses
        raw_file = output_dir / f"raw_responses_{self.timestamp}.json"
        raw_data = {
            "timestamp": self.timestamp,
            "pdf": str(self.pdf_path),
            "model": self.model,
            "extraction_data": {
                method: {
                    "text_length": data["length"],
                    "extraction_time": data["time"]
                } for method, data in self.extracted_texts.items()
            },
            "qa_responses": self.qa_responses,
            "judge_scores": self.judge_scores
        }

        with open(raw_file, 'w', encoding='utf-8') as f:
            json.dump(raw_data, f, indent=2)

        print(f"Raw responses saved: {raw_file}")

        # Save readable report
        report_file = output_dir / f"judge_report_{self.timestamp}.txt"
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write("="*80 + "\n")
            f.write("LLM JUDGE EVALUATION REPORT\n")
            f.write(f"Timestamp: {self.timestamp}\n")
            f.write(f"Judge Model: {self.model}\n")
            f.write("="*80 + "\n\n")

            # Overall rankings
            method_totals = {}
            for method in self.extracted_texts.keys():
                total = 0
                count = 0
                for q_id in self.judge_scores:
                    if method in self.judge_scores[q_id]:
                        total += self.judge_scores[q_id][method]['overall']
                        count += 1
                method_totals[method] = total / count if count > 0 else 0

            sorted_methods = sorted(method_totals.items(), key=lambda x: x[1], reverse=True)

            f.write("OVERALL RANKINGS\n")
            f.write("-"*40 + "\n")
            for rank, (method, score) in enumerate(sorted_methods, 1):
                f.write(f"{rank}. {method}: {score:.2f}/10\n")

            f.write("\n" + "="*80 + "\n")
            f.write("DETAILED RESULTS BY QUERY\n")
            f.write("="*80 + "\n")

            for query_data in EVALUATION_QUERIES:
                f.write(f"\n{query_data['id']}: {query_data['query']}\n")
                f.write("-"*70 + "\n")

                if query_data.get('expected_answer'):
                    f.write("Expected: " + query_data['expected_answer'][:100] + "...\n\n")

                for method in self.extracted_texts.keys():
                    if query_data['id'] in self.judge_scores and method in self.judge_scores[query_data['id']]:
                        scores = self.judge_scores[query_data['id']][method]
                        f.write(f"\n[{method}] Score: {scores['overall']:.1f}/10\n")
                        f.write(f"  Accuracy: {scores['accuracy']:.1f}, ")
                        f.write(f"Completeness: {scores['completeness']:.1f}, ")
                        f.write(f"Clarity: {scores['clarity']:.1f}, ")
                        f.write(f"Relevance: {scores['relevance']:.1f}\n")
                        if 'feedback' in scores:
                            f.write(f"  Feedback: {scores['feedback']}\n")

        print(f"Judge report saved: {report_file}")

        return raw_file, report_file

    def run(self):
        """Run complete evaluation pipeline."""
        print("\n" + "="*80)
        print("LLM JUDGE EVALUATION SYSTEM")
        print(f"PDF: {self.pdf_path.name}")
        print(f"Judge Model: {self.model}")
        print("="*80)

        # Extract texts
        self.extract_texts()

        # Run Q&A and judging
        self.run_evaluation()

        # Generate visualizations
        viz_path = self.generate_visualizations()

        # Save all results
        qa_file = self.save_qa_responses()
        raw_file, report_file = self.save_raw_responses()

        print("\n" + "="*80)
        print("EVALUATION COMPLETE")
        print("="*80)
        print(f"Outputs:")
        print(f"  - Q&A responses: {qa_file}")
        print(f"  - Visualization: {viz_path}")
        print(f"  - Raw JSON data: {raw_file}")
        print(f"  - Judge report: {report_file}")

        return self.judge_scores


def main():
    """Main entry point."""
    if not OPENAI_API_KEY:
        print("\nError: OPENAI_API_KEY not set")
        print("Set your OpenAI API key:")
        print("  export OPENAI_API_KEY='your-key-here'")
        return

    pdf_path = "samples/attention_is_all_you_need.pdf"
    if not Path(pdf_path).exists():
        print(f"Error: PDF not found at {pdf_path}")
        return

    # Run LLM Judge evaluation
    judge = LLMJudge(pdf_path)
    judge.run()


if __name__ == "__main__":
    main()
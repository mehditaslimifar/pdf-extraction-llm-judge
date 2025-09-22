# PDF Extraction LLM Judge System

An advanced evaluation framework that uses GPT-4o as a judge to evaluate PDF extraction methods.

## Overview

This system extracts text from PDFs using 6 different methods, queries GPT-4o with evaluation questions, and then uses GPT-4o as a judge to score the quality of responses. Results are visualized with comprehensive charts showing performance metrics.

## Features

- **6 Extraction Methods**: PyPDF2, PDFPlumber, PyMuPDF, PDFMiner, Tabula, Camelot
- **GPT-4o as Judge**: Automated quality scoring on 4 criteria (Accuracy, Completeness, Clarity, Relevance)
- **10 Evaluation Queries**: From summaries to specific table/figure content extraction
- **Expected Answer Comparison**: Judge scores based on comparison with ground truth answers
- **Comprehensive Visualizations**: Heatmaps, bar charts, distribution plots, and correlation analysis
- **Timestamped Raw Responses**: All outputs saved with timestamps for tracking

## Installation

```bash
pip install -r requirements.txt
```

## Configuration

Set your OpenAI API key:
```bash
export OPENAI_API_KEY='your-key-here'
```

## Usage

### Run LLM Judge Evaluation

```bash
python llm_judge.py
```

This will:
1. Extract text using all 6 methods
2. Send queries to GPT-4o for each extracted text
3. Use GPT-4o as judge to score responses (1-10 scale)
4. Generate comprehensive visualizations
5. Save raw responses and reports with timestamps

### Output Files

All outputs are timestamped and saved in:
- `outputs/raw_responses/raw_responses_[timestamp].json` - Complete raw data
- `outputs/raw_responses/judge_report_[timestamp].txt` - Readable report
- `outputs/visualizations/llm_judge_[timestamp].png` - Visual analysis

## Evaluation Queries

1. **Q1**: Summarize the PDF
2. **Q2**: Explain the content of Figure 1
3. **Q3**: Explain the content of Table 2
4. **Q4**: Extract specific BLEU scores from Table 2
5. **Q5**: Extract parser metrics from Table 4
6. **Q6**: Compare layer types and complexity from Table 1
7. **Q7**: Identify best non-Transformer model from Table 2
8. **Q8**: Analyze attention key size impact from Table 3
9. **Q9**: Compare positional encoding methods from Table 3
10. **Q10**: Analyze Transformer parsing performance from Table 4

## Judge Scoring Criteria

GPT-4o evaluates each response by comparing with expected answers:
- **Accuracy** (1-10): How correct is the information compared to expected answer?
- **Completeness** (1-10): Does it cover all key points from expected answer?
- **Clarity** (1-10): Is the response clear and well-structured?
- **Relevance** (1-10): Does it stay focused on the query?
- **Overall** (1-10): Average of all criteria

The judge uses ground truth expected answers for objective comparison.

## Visualizations

The system generates 6 visualization panels:
1. **Scores Heatmap**: Query × Method scores matrix
2. **Average Scores**: Bar chart of method performance
3. **Criteria Breakdown**: Detailed scoring for best method
4. **Score Distribution**: Histogram of all scores
5. **Query Difficulty**: Average scores per query
6. **Time vs Quality**: Extraction time vs judge scores

## Project Structure

```
pdf_extraction_poc/
├── llm_judge.py           # Main LLM Judge system
├── config.py              # Configuration and queries
├── extractors/            # PDF extraction implementations
│   ├── base_extractor.py
│   ├── pypdf2_extractor.py
│   ├── pdfplumber_extractor.py
│   ├── pymupdf_extractor.py
│   ├── pdfminer_extractor.py
│   ├── tabula_extractor.py
│   └── camelot_extractor.py
├── samples/               # Sample PDFs
└── outputs/
    ├── raw_responses/     # Timestamped raw data and reports
    └── visualizations/    # Judge score visualizations
```

## Example Output

```
LLM JUDGE EVALUATION SYSTEM
PDF: attention_is_all_you_need.pdf
Judge Model: gpt-4o
================================================================================

PHASE 1: TEXT EXTRACTION
PyPDF2: 39,717 chars in 0.75s
PDFPlumber: 43,727 chars in 2.24s
...

PHASE 2: Q&A AND JUDGING
Q1: Summarize the PDF
  PyPDF2: Score 8.5/10
  PDFPlumber: Score 9.2/10
  ...

PHASE 3: GENERATING VISUALIZATIONS
Visualization saved: outputs/visualizations/llm_judge_20240119_143022.png
```

## Requirements

- Python 3.8+
- OpenAI API key (GPT-4o access required)
- matplotlib for visualizations
- Java (optional, for Tabula)

## License

MIT
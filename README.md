# Ed-Tech RAG Pipeline

This project implements an end-to-end RAG (Retrieval-Augmented Generation) pipeline for an Ed-Tech platform. It supports ingestion of various media types (Images, Audio/Video, PDFs), processes them into chunks with metadata, stores them in Pinecone, and generates study packs (Questions, Mind Maps, Research Suggestions) using OpenAI.

## Features

- **Ingestion**:
  - OCR for images (using `pytesseract`)
  - ASR for audio/video (using OpenAI Whisper API)
  - PDF text extraction (using `pdfminer.six`)
  - Metadata management (Lecture ID, Source Type, Timestamps, etc.)
- **Processing**:
  - Text cleaning and normalization
  - Hybrid Chunking (Semantic + Fixed-size window)
  - Embedding generation (OpenAI `text-embedding-3-large`)
- **Vector Store**:
  - Pinecone integration for storage and retrieval
  - Metadata filtering by Lecture ID
- **Generation**:
  - Structured prompt building
  - RAG-based generation of Questions, Mind Maps, and Research Suggestions
  - Hallucination checking (Rule-based)
  - JSON Post-processing and validation

## Prerequisites

- Python 3.10+
- Tesseract OCR installed (`brew install tesseract` on Mac)
- OpenAI API Key
- Pinecone API Key

## Setup

1.  **Clone the repository**
2.  **Install dependencies**:
    ```bash
    pip install -r requirements.txt
    ```
3.  **Configure Environment**:
    Create a `.env` file in the root directory:
    ```env
    OPENAI_API_KEY=your_openai_key
    PINECONE_API_KEY=your_pinecone_key
    PINECONE_ENV=us-east-1
    ```

## Usage

The project provides a CLI entry point `main.py`.

### Ingesting Content

To ingest files for a lecture:

```bash
python main.py ingest --lecture_id "lecture_101" --files "/path/to/slides.pdf" "/path/to/audio.mp3"
```

### Generating Study Pack

To generate a study pack for a lecture:

```bash
python main.py generate --lecture_id "lecture_101"
```

## Architecture

The codebase follows Clean Architecture principles:

- **`src/study_pack/api`**: Domain models and Service layer.
- **`src/study_pack/ingestion`**: Adapters for file ingestion.
- **`src/study_pack/processing`**: Core logic for text processing.
- **`src/study_pack/vectorstore`**: Interface to Pinecone.
- **`src/study_pack/retrieval`**: Logic for retrieving relevant context.
- **`src/study_pack/generation`**: Logic for prompting and LLM interaction.

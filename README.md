# AI Governance RAG Pipeline

## Project Status

**Status:** Version 1  

**Corpus:** ~50 governance documents (US, EU, Global)  

**Chunks indexed:** ~3150

## Overview

This project implements a governance-focused Retrieval Augmented Generation (RAG) pipeline designed to explore how AI governance frameworks can be retrieved and analyzed using vector search and metadata filtering.

The system indexes documents related to major AI governance frameworks such as:

- ISO/IEC 42001 – AI Management Systems

- NIST AI Risk Management Framework (AI RMF)

- EU AI Act

The goal is to demonstrate how a RAG architecture can support governance analysis by retrieving relevant framework content from multiple regulatory and standards sources.

## Purpose

This project explores how Retrieval Augmented Generation can be applied to AI governance research by enabling structured retrieval of framework and policy guidance across multiple regulatory and standards sources.

## Problem

Organizations implementing AI governance programs must navigate multiple standards and regulatory frameworks. Traditional keyword search tools struggle to identify relevant sections across different frameworks.

This project explores whether a RAG pipeline can improve governance analysis by:

- retrieving framework-specific guidance

- filtering results by jurisdiction

- identifying authoritative sources

## Architecture

The system follows a standard RAG architecture with governance-specific enhancements.

### Retrieval Pipeline:
```
Documents
↓
Ingestion
↓
Chunking
↓
Embedding Generation
↓
Chroma Vector Index
↓
Metadata Enrichment
↓
Query Retrieval
```
Documents are ingested and split into chunks, embedded using OpenAI embeddings, and indexed in a Chroma vector database. Queries are embedded and matched against the vector index. Metadata filters allow retrieval to focus on specific jurisdictions, frameworks, or source types.

## Key Features

Governance-focused corpus  

Includes standards, frameworks, and regulatory materials related to AI governance.

Metadata-aware retrieval  

Supports filtering by jurisdiction, authority level, and document type.

Cross-framework analysis  

Queries can surface relevant material across ISO, NIST, and EU governance sources.

Evaluation methodology  

Query tests were conducted to evaluate retrieval quality across different governance contexts.

## Example Queries

What lifecycle controls are required by ISO 42001?

What governance functions are defined in the NIST AI RMF?

What human oversight requirements are defined in the EU AI Act?

What responsibilities do leadership teams have in AI governance frameworks?

## Evaluation

Evaluation focused on retrieval relevance across several governance queries.

Findings include:

- Metadata filtering significantly improved framework targeting.

- U.S. governance frameworks produced stronger retrieval results due to structured documentation.

- EU regulatory documents were harder to retrieve precisely due to legal document structure.

- Query specificity influenced retrieval accuracy.

See `EVALUATION.md` for full details.

## Project Structure

src/
rag_index.py
rag_query.py

data/
processed documents
chroma vector index

docs/
evaluation notes
corpus sources

ARCHITECTURE.md
EVALUATION.md
LESSONS_LEARNED.md

## Running the Project

Index the corpus:
python src/rag_index.py

Run query:
python src/rag_query.py --query "What governance functions are defined in the NIST AI RMF?"

## Key Takeaways

Building governance RAG systems requires more than embeddings. Metadata, corpus composition, and document structure (frameworks vs legal/policy docs) significantly influence retrieval performance.

This project demonstrates how governance frameworks can be explored using a combination of semantic search and structured metadata filtering.

## Future Improvements

- Authority-based source ranking

- Structure-aware chunking for regulatory documents

- Expanded EU regulatory corpus

- Automated evaluation harness


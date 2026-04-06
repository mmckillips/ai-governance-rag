Purpose -

This document evaluates retrieval performance for the governance-focused

RAG pipeline built for AI management system research.



The goal of this evaluation is to determine whether the system retrieves

relevant and authoritative sources for questions related to major AI

governance frameworks, including ISO 42001, NIST AI RMF, and the EU AI Act.



Corpus Summary - 

Corpus Size

\-----------

Documents: \~50

Chunks: \~3150



Primary Frameworks

\------------------

ISO/IEC 42001

NIST AI RMF

EU AI Act



Source Types

\------------

Primary standards and regulations

Framework playbooks

Implementation guidance

Analytical commentary



Evaluation Method - 

Each query was executed using the CLI query tool with top\_k=5 retrieval.



Evaluation focused on three criteria:



Top-1 relevance

Whether the first result directly supports answering the query.



Top-3 relevance

Whether any of the first three results contain answer-supporting content.



Framework targeting

Whether retrieved sources belong to the correct governance framework.



Query Eval Summary - 

|Query|Top-1|Top-3|Framework Targeting|Notes|
|-|-|-|-|-|
|ISO Lifecycle Controls|Strong|Yes|Correct|Clear lifecycle stages retrieved|
|NIST RMF Governance Functions|Moderate|Yes|Correct|Correct framework but answer chunk not surfaced|
|EU AI Act Oversight|Partial|Partial|Correct|Legal structure reduced answer quality|
|Leadership Governance Responsibilities|Moderate|Partial|Mixed|Analytical sources surfaced|



Findings - 

Metadata filtering significantly improved framework targeting.



Jurisdiction filters successfully redirected EU queries toward EU

regulatory documents rather than ISO governance sources.



Framework documents such as the NIST AI RMF produce stronger

retrieval results than legal regulatory texts due to clearer

structure and section organization.



Chunk-level precision remains inconsistent when answer-relevant

language spans multiple regulatory paragraphs.



Limitations - 

Some analytical commentary ranks above primary standards due to

semantic similarity.



Legal regulatory documents often produce weaker chunks because

requirements span multiple paragraphs.



Metadata coverage initially limited jurisdiction filtering until

EU sources were added.



Alternate Tests -

Jurisdiction metadata filtering

Improved framework targeting for EU queries.



Query specificity

More precise queries improved retrieval of regulatory language.



Chunk preprocessing

Minor improvements but did not significantly affect ranking quality.



Potential Improvements - 

Authority-based source ranking bias

Structure-aware chunking for regulatory documents

Topic-based metadata filtering

Expanded EU regulatory corpus





System Architecture

\-------------------

The evaluation was conducted against a governance-focused Retrieval

Augmented Generation (RAG) pipeline designed to support AI management

system research.



Pipeline Stages

\---------------

1\. Document ingestion

&#x20;  Source documents are normalized and converted into structured JSON.



2\. Chunking

&#x20;  Documents are split into fixed token segments (500 tokens with 75

&#x20;  token overlap).



3\. Embedding

&#x20;  Chunks are embedded using the OpenAI embedding model

&#x20;  text-embedding-3-small.



4\. Vector indexing

&#x20;  Embeddings are stored in a Chroma vector database.



5\. Metadata enrichment

&#x20;  Each chunk is associated with metadata describing:

&#x20;  - authority level

&#x20;  - document type

&#x20;  - jurisdiction

&#x20;  - topic focus



6\. Retrieval

&#x20;  Queries generate embeddings and perform similarity search with

&#x20;  optional metadata filters.



Metadata Filtering

\------------------

Metadata filtering enables governance-aware retrieval, including

jurisdiction-specific queries (e.g., EU vs US frameworks) and

authority-level analysis.



Evaluation Goal

\---------------

The evaluation aims to determine whether this architecture reliably

retrieves relevant governance framework content across multiple

regulatory contexts.



Key Insights

\------------

1\. Metadata filtering significantly improves framework targeting.



2\. Framework documentation (e.g., NIST AI RMF) produces stronger

&#x20;  retrieval performance than legal regulatory texts.



3\. Query specificity strongly influences retrieval precision.



4\. Corpus composition and document structure are major determinants

&#x20;  of answer quality in governance-focused RAG systems.




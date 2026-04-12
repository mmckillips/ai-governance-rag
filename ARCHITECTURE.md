\# System Architecture



\## System Overview



This project implements a governance-focused Retrieval Augmented Generation (RAG) pipeline designed to support analysis of AI governance frameworks such as ISO/IEC 42001, the NIST AI Risk Management Framework (AI RMF), and the EU AI Act.



The system ingests governance documents, converts them into vector embeddings, and stores them in a vector database. Queries are embedded and matched against the indexed corpus, with optional metadata filters applied to improve framework targeting.



\## Pipeline Stages



The system follows a multi-stage pipeline:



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



Each stage transforms governance documents into a format that supports semantic retrieval.



\## Document Ingestion



Source documents are collected from governance frameworks, standards organizations, and regulatory publications.



Documents are normalized and converted into structured text during ingestion. This stage prepares documents for chunking and embedding.



\## Chunking Strategy



Documents are split into fixed-size text segments using token-based chunking.



Chunk configuration:



\- Chunk size: \~500 tokens

\- Overlap: \~75 tokens



Chunking enables large governance documents to be indexed and retrieved at a granular level.



\## Embedding Generation



Each chunk is converted into a vector embedding using the OpenAI embedding model:



text-embedding-3-small



Embeddings capture semantic meaning so that related content can be retrieved even when query wording differs from the source text.



\## Vector Database



Embeddings are stored in a Chroma vector database.



Chroma enables similarity search by comparing query embeddings against stored document embeddings.



Each indexed chunk includes:



\- document text

\- embedding vector

\- metadata attributes



\## Metadata Model



Metadata enriches each indexed document chunk and enables governance-aware retrieval.



Metadata fields include:



\- authority\_level  

&#x20; (primary, analytical, commentary)



\- doc\_type  

&#x20; (framework, regulation, implementation guide, analysis)



\- jurisdiction  

&#x20; (US, EU, global)



\- topic\_focus  

&#x20; (governance, lifecycle, risk, oversight)



Metadata filters allow queries to target specific governance frameworks or jurisdictions.



\## Retrieval Workflow



When a query is executed:



1\. The query text is converted into an embedding.

2\. The embedding is compared against the vector index.

3\. Metadata filters may restrict results to specific frameworks or jurisdictions.

4\. The top matching document chunks are returned.



This workflow enables cross-framework retrieval of governance guidance based on semantic similarity rather than keyword matching.



\## Design Considerations



Several design choices influence retrieval performance:



\- Corpus composition  

&#x20; Framework documents tend to produce stronger retrieval results than legal regulatory texts.



\- Metadata coverage  

&#x20; Jurisdiction and authority metadata significantly improve framework targeting.



\- Chunk structure  

&#x20; Chunk boundaries influence the ability to retrieve answer-dense sections from regulatory documents.



\## Future Improvements



Potential enhancements include:



\- authority-based source ranking

\- structure-aware chunking for regulatory texts

\- expanded governance corpus

\- automated retrieval evaluation


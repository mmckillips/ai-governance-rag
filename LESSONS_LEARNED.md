\# Lessons Learned



This project explored how a Retrieval Augmented Generation (RAG) architecture performs when applied to AI governance frameworks. Several key observations emerged during development and evaluation.



\## Metadata is critical for governance retrieval



Semantic similarity alone is not sufficient when retrieving governance framework content. Without metadata filters, queries often return semantically similar but framework-incorrect sources. Adding metadata fields such as jurisdiction, authority level, and document type significantly improved framework targeting.



\## Regulatory documents behave differently from frameworks



Framework documents such as the NIST AI Risk Management Framework are structured around clearly defined concepts and functions. This structure makes them easier to retrieve accurately using semantic search.



Regulatory documents such as the EU AI Act are longer and written in legal language. Requirements often span multiple paragraphs or articles, which can reduce retrieval precision at the chunk level.



\## Chunk structure influences answer precision



Token-based chunking works well for most documents, but regulatory texts sometimes split important requirements across multiple chunks. This can cause the retriever to surface context rather than the most answer-dense section.



Structure-aware chunking may improve retrieval quality for legal or regulatory documents.



\## Corpus composition determines retrieval success



The composition of the document corpus strongly influences retrieval performance. Queries perform best when the corpus contains well-structured framework documentation or analytical summaries that bridge between standards and regulatory language.



Balanced representation across frameworks and jurisdictions improves retrieval reliability.



\## Query specificity affects retrieval accuracy



More specific queries consistently produced better retrieval results. Broad governance questions often returned contextual discussions, while more precise queries surfaced sections containing concrete framework guidance.



This highlights the importance of query design when analyzing governance frameworks using RAG systems.




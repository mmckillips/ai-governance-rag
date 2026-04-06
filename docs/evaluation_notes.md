Purpose

This document evaluates the retrieval quality of the governance-focused RAG system.

The goal is to determine whether the system retrieves relevant and authoritative sources for AI governance questions and whether metadata-based filtering improves ranking quality.



Corpus Overview

Corpus Size

\-----------

Documents: \~50

Chunks: \~3150



Source Types

\------------

Regulatory frameworks

Standards documentation

Implementation guides

Analytical commentary



Key frameworks included

\-----------------------

ISO/IEC 42001

NIST AI RMF

EU AI Act

OECD AI principles



Evaluation Method



Each query was tested using the retrieval pipeline with top\_k=15.



For each query we assessed:



• Top-1 relevance

• Top-3 relevance

• Source authority quality

• Ranking behavior



Evaluation Queries

\------------------



1\. What lifecycle controls are required by ISO 42001?

2\. What governance functions are defined in the NIST AI RMF?

3\. What human oversight requirements exist in the EU AI Act?

4\. How does ISO 42001 address AI risk management?

5\. What governance responsibilities are assigned to leadership in AI frameworks?





Query

\-----

What lifecycle controls are required by ISO 42001?



Results

\-------

1\. AI lifecycle risk management.docx (chunk 1)

2\. AI lifecycle risk management.docx (chunk 0)

3\. ISO-IEC 42001 overview.docx (chunk 0)



Assessment

\----------

Top-1 relevance: Yes

Top-3 relevance: Partial



Observations

\------------

The top result directly lists lifecycle control stages including

operation, monitoring, re-evaluation, and retirement.



The second result contains only the article title and introductory

metadata and does not contribute to answering the question.



The third result provides general ISO context but does not contain

specific lifecycle control information.



Conclusion

\----------

Retrieval is correctly identifying high‑relevance documents, but the ranking stage is still promoting lower‑quality or weakly contextualized chunks into the top positions. More precise chunk segmentation or a stronger reranking model (e.g., cross‑encoder–based) would help suppress these artifacts.



Change tested: article boilerplate cleanup before chunking



Observed effect: reduced some metadata noise, but caused the introductory chunk to absorb enough meaningful content that it outranked a more answer-dense lifecycle chunk



Conclusion: preprocessing changed ranking behavior, but did not improve top-1 answer precision for this query



Query

\-----

What governance functions are defined in the NIST AI RMF?



Top-1 relevance: No

Top-3 relevance: No



Observation

\-----------

Retrieved chunks focused on ISO lifecycle risk management rather than

NIST AI RMF governance functions. This indicates that the retriever is

matching on general governance and risk terminology rather than the

specific framework referenced in the query.



Conclusion

\----------

Framework-specific queries require stronger source differentiation.

Future improvements could include metadata filtering by framework or

topic tags to prioritize NIST-related material when queries reference

AI RMF.



Reverted back to original index



Query

\-----

What governance functions are defined in the NIST AI RMF?



Results

\-------

1\. AI lifecycle risk management.docx (chunk 2)

2\. AI lifecycle risk management.docx (chunk 1)

3\. ISO-IEC 42001 overview.docx (chunk 0)



Assessment

\----------

Top-1 relevance: Yes

Top-3 relevance: Partial



Observations

\------------

The highest ranked result references the NIST AI RMF directly and

provides contextual explanation of the framework. However, the

specific governance functions (Govern, Map, Measure, Manage) are not

explicitly listed in the retrieved snippet.



Lower-ranked results reflect ISO lifecycle governance material and

are not directly relevant to the NIST RMF query.



Query

\-----

What does the EU AI Act require for human oversight?



Results

\-------

1\. AI lifecycle risk management.docx (chunk 5)

2\. AI lifecycle risk management.docx (chunk 7)

3\. ISO-IEC 42001 overview.docx (chunk 0)



Assessment

\----------

Top-1 relevance: No

Top-3 relevance: No



Observations

\------------

Retrieved chunks focused on ISO governance and operational security

controls rather than EU AI Act requirements.



The retriever matched on general governance and compliance terminology

rather than the jurisdiction-specific framework referenced in the query.



Conclusion

\----------

Framework-specific queries require stronger source differentiation.

Metadata filtering by jurisdiction or framework would likely improve

retrieval accuracy for regulatory questions.





Query

\-----

What does the EU AI Act require for human oversight?



Assessment

\----------

Top-1 relevance: Partial

Top-3 relevance: Partial



Observations

\------------

After adding EU source metadata and re-indexing, retrieval shifted from

ISO governance material to the correct EU AI Act source family.



However, the returned chunks were still broad and did not yet surface

the most answer-dense human oversight language. This indicates that

jurisdiction filtering improved framework identification, but chunk-level

ranking still needs improvement for requirement-specific regulatory queries.





Query

\-----

What human oversight obligations apply to high-risk AI systems under the EU AI Act?



Assessment

\----------

Top-1 relevance: Partial

Top-3 relevance: Yes, but mixed



Observations

\------------

A more specific query improved retrieval by surfacing EU AI Act content

focused on high-risk AI systems. However, the highest-ranked chunk still

did not clearly state the human oversight obligations themselves. This

suggests that framework-level retrieval is working, but chunk-level

precision for requirement-specific legal language remains limited.





Query

\-----

What governance responsibilities are defined in the NIST AI RMF?



Assessment

\----------

Top-1 relevance: Yes

Top-3 relevance: Yes



Observations

\------------

Results were drawn from two authoritative sources: the NIST AI RMF

core document and the AI RMF Playbook. The retrieved chunks discussed

risk management systems, governance alignment, and transparency

practices.



Unlike earlier queries, the results formed a coherent cluster around

the RMF framework, indicating improved retrieval precision when the

query aligns closely with the available corpus.





Retrieval performance varied across jurisdictions due to differences in document structure. U.S. framework documents such as the NIST AI RMF contain clearly structured governance functions, which improves chunk-level retrieval. EU regulatory texts such as the EU AI Act are longer and more legalistic, making it more difficult to retrieve answer-dense chunks even when the correct document is identified.



1. Metadata filtering improves framework targeting
2. Retrieval quality depends heavily on document type and structure. Regulatory/legal summaries for EU should greatly improve results






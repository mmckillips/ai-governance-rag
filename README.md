What -

This project implements a governance-focused Retrieval Augmented

Generation (RAG) pipeline designed to explore how AI management

system frameworks such as ISO 42001, NIST AI RMF, and the EU AI Act

can be retrieved and analyzed using vector search.



Why -

Organizations implementing AI governance frameworks often need to

navigate multiple standards and regulatory sources. Traditional

document search struggles with cross-framework analysis.



This project explores how a RAG architecture can support governance

analysis by retrieving relevant framework content based on semantic

queries and metadata filtering.



What it shows -

RAG architecture design

governance-aware metadata filtering

evaluation methodology

regulatory corpus analysis



How -

python src/rag\_index.py

python src/rag\_query.py --query "What governance functions are defined in the NIST AI RMF?"


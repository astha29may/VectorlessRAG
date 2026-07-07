# Problem Statement — Vectorless RAG POC

> Fact-only draft for a self-learning proof of concept. The goal is to understand what Vectorless RAG is, why it is used, and which document-centric use case it fits best.

## 1. Overview
Build a small proof of concept that demonstrates retrieval-augmented generation over long documents without using vector embeddings, chunking, or a vector database.

The concept commonly described as Vectorless RAG uses document structure and LLM reasoning to retrieve relevant information from long documents. PageIndex describes this as a reasoning-based RAG flow that first builds a tree structure for the document and then performs tree-search-style retrieval.

## 2. Background & Context
Traditional vector-based RAG systems rely on semantic similarity search over embedded chunks. The sources reviewed for this POC describe a different approach: retrieve by reasoning over a structured document tree instead of by vector similarity.

This POC is intended for self-learning, not for a production deployment.

## 3. Current State
- Problem statement draft exists and references Vectorless RAG sources.
- A synthetic sample dataset exists in this repository for initial testing.
- A local long-document corpus has been identified for POC use: Hitachi folder with 18 PDF files under category-style subfolders (for example, FAQ, Operator Manuals, Product).
- Candidate public benchmark corpus identified for later comparison: FinanceBench PDF set.

## 4. Problem / Pain Points
- Traditional retrieval can miss information that is relevant but not semantically similar to the query.
- Chunking can split context across artificial boundaries.
- Vector databases add indexing, embedding generation, and retrieval complexity.
- Retrieval based on similarity can be opaque, making it harder to explain why a section was selected.

## 5. Stakeholders
- Primary: a learner evaluating whether Vectorless RAG is a useful alternative to standard RAG.
- Secondary: future engineers or architects who may compare retrieval patterns for document analysis workloads.

## 6. Constraints
- POC scope only.
- The concept should be understood without depending on vector embeddings or a vector database.
- The POC should stay focused on document QA over long-form content.
- Production hardening, hosting, and enterprise integration are out of scope.

## 7. In-Scope
- Explain the Vectorless RAG concept in simple terms.
- Demonstrate retrieval over a long document using a hierarchical tree structure.
- Compare the experience against conventional chunk-and-embed RAG at a conceptual level.
- Use a long document type that benefits from structure-aware navigation.
- Include a POC data-processing step that reads raw source files and derives document-level metadata/tags needed for tree construction and evaluation.
- Use case selected for this POC: multi-PDF technical document question answering over the local Hitachi corpus (manuals, FAQs, brochures, drawings) with evidence grounded to retrieved document nodes.
- Define and run minimal POC acceptance checks for retrieval relevance and answer grounding.

## 8. Out-of-Scope
- Multi-tenant production architecture.
- Azure deployment design.
- Fine-tuning or model training.
- Full benchmark suite or scientific evaluation.
- Arbitrary web search or open-domain question answering.

## 9. Inputs & Data Available
- A long PDF or similar document format.
- Document sections and hierarchy that can be turned into a tree.
- A question asked by the user.
- Raw multi-file document folders (for example, multiple PDFs under category subfolders) that require metadata extraction and tagging before retrieval/evaluation.
- Local corpus for POC execution: Hitachi PDF folder (18 PDFs discovered during workspace analysis).
- Synthetic starter assets in repo: `.github/SampleData/vectorless-rag-poc/documents.jsonl` and `.github/SampleData/vectorless-rag-poc/qa_pairs.jsonl`.
- Public comparison option for later phases: FinanceBench PDF corpus.

The PageIndex docs show a two-step flow for Vectorless RAG: build a tree structure index, then perform reasoning-based tree search to identify relevant nodes.

For this POC, raw document processing and tagging are treated as part of the problem scope (not a post-processing optional task).

## 10. POC Success Criteria
- Retrieval grounding: for evaluation questions, returned evidence should reference the expected document and relevant section(s) when available.
- Traceability: each answer should include which document node(s) were used to produce the response.
- Coverage: the pipeline should operate over a multi-PDF corpus (not only a single document), including category-level tagging from raw files.
- Comparison outcome: document the qualitative differences versus chunk-and-embed RAG for at least a small set of representative questions.

## 11. Sources / References
- [VectifyAI/PageIndex GitHub repository](https://github.com/VectifyAI/PageIndex)
- [PageIndex cookbook: Simple Vectorless RAG with PageIndex](https://docs.pageindex.ai/cookbook/vectorless-rag-pageindex)
- [Vectorless RAG product page](https://vectorlessrag.com/)

# Architecture

> Documentation governance template. Replace each `TODO: Add details` with concrete,
> codebase-grounded information. Do not remove section headings.

## Overview
This POC explains Vectorless RAG as a document-retrieval pattern that does not depend on embeddings,
chunking, or a vector database.

Instead of splitting a document into arbitrary chunks and searching by semantic similarity, the
document is organized into a hierarchical tree. An LLM then reasons over that tree to find the
sections most likely to answer the question.

## High-Level Architecture
The flow has four parts:

1. A long document is uploaded.
2. A tree builder turns the document into a structured outline of sections.
3. A reasoning step uses the question plus the tree to choose relevant nodes.
4. The selected nodes are expanded into answer context and passed to the LLM for final response.

![Vectorless RAG POC flow](diagrams/vectorless-rag-poc.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
flowchart LR
  User[User question] --> Doc[Long document]
  Doc --> Tree[Build hierarchical tree index]
  Tree --> Search[LLM tree search]
  User --> Search
  Search --> Nodes[Relevant nodes / sections]
  Nodes --> Context[Extract supporting context]
  Context --> Answer[Generate answer]
  Answer --> User
```

</details>

## Component / Agent Interaction Model
The interaction is sequential and traceable:

- The ingestion step receives a PDF or similar long document.
- The tree-indexing step creates a structure that preserves document hierarchy.
- The retrieval step asks the LLM to reason over the tree and return relevant node IDs.
- The answer step extracts the full text from those nodes and generates the final response.

The key difference from standard RAG is that retrieval is based on reasoning over structure, not
top-k similarity over embeddings.

## End-to-End Workflow
1. Upload a long document.
2. Build a hierarchical tree of headings, sections, and summaries.
3. Ask a question.
4. Let the LLM inspect the tree and pick the sections that matter.
5. Pull the full text from those sections.
6. Generate the answer from the retrieved context.

This makes the retrieval path explainable because the selected nodes can be inspected directly.

## Azure Deployment Architecture
Not specified in provided context. This repository currently documents the POC concept rather than a
deployed Azure runtime.

## Codebase Structure
| Path | Responsibility |
| --- | --- |
| `.github/` | Copilot instructions, agents, and skills |
| `docs/` | System-level documentation |
| `src/` | Application source code |
| `tests/` | Automated tests |
| `infra/` | Infrastructure as Code |
| `scripts/` | Operational and helper scripts |

## Failure Modes & Recovery
- The tree may miss a relevant section if the document structure is poor or the section title is too
  vague.
- The LLM may choose a nearby but incomplete node if the question is ambiguous.
- Very long or poorly formatted PDFs may reduce tree quality.

Recovery guidance:

1. Improve the source document structure.
2. Add clearer section summaries before retrieval.
3. Re-run retrieval with a narrower question.
4. Fall back to a conventional RAG baseline if tree search is not precise enough.

## Related Documents
- [deployment.md](deployment.md)
- [local-setup.md](local-setup.md)
- [testing.md](testing.md)
- [observability.md](observability.md)
- [evaluation.md](evaluation.md)

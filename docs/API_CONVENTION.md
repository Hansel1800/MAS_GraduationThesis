

# API Endpoint Convention for Multi-Agent System

This document outlines the standard naming conventions for the API endpoints, specifically focusing on the chat/agent interaction routes. Following these conventions ensures a clean, predictable, and manageable API surface for the frontend integration.

## Base Prefix Strategy
All agent-related APIs should be mounted under a consistent prefix: `/api/v1/agents/{agent_name}`.

| Agent Name | Router Prefix |
| :--- | :--- |
| Research Agent | `/agents/research` |
| Regulation Agent | `/agents/regulation` |
| IT Study Agent | `/agents/it-study` |
| Major/Advisor Agent| `/agents/major-advisor`|
| Job Assistant Agent | `/agents/job` |
| Plagiarism Agent | `/agents/plagiarism` |

## Chat / Streaming Endpoints Convention

To standardize how the frontend communicates with various agents (especially via Server-Sent Events - SSE), the primary chat endpoints MUST follow this naming convention:

*   **Endpoint Method:** `POST`
*   **Path:** `/chat/stream`
*   **Purpose:** Receives user query (and optional chat history / files), streams back the agent's response token-by-token or event-by-event.

### Examples of Standardized Endpoints:

1.  **IT Study Agent:** `POST /agents/it-study/chat/stream`
2.  **Regulation Agent:** `POST /agents/regulation/chat/stream`
3.  **Major Advisor Agent:** `POST /agents/major-advisor/chat/stream`
4.  **Plagiarism Agent:** `POST /agents/plagiarism/chat/stream` *(Refactored from `/check` to align with the convention)*

By using `POST /agents/{agent_name}/chat/stream`, the generic frontend chat interface (`MainChat` component) can dynamically construct the endpoint URL by just changing the `agent_name` variable, heavily reducing duplicate code.

## Other Common Endpoints
*   **Information/Status:** `GET /agents/{agent_name}/info`
*   **Document Ingestion:** `POST /agents/{agent_name}/documents/ingest`

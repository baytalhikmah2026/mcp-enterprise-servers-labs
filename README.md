# 👋 Welcome to the MCP Mastery: 100 Labs for Secure Enterprise AI Servers!

This is the companion code for the Udemy course **[MCP Mastery: 100 Labs for Secure Enterprise AI Servers](https://www.udemy.com/course/mcp-mastery/)** by Bayt Al Hikmah. Over 100 hands-on labs you'll build a secure data room where AI analysts reach company data only through your own MCP servers, one small step at a time. 🛠️

Every lab has its own snapshot, so if you ever get stuck or just want to peek ahead, the finished code for that lab is one click away. 🙂

## 🧰 What you'll use

Python 3.14, the MCP Python SDK 2.4, Ollama, Keycloak, OPA, Vault, Postgres, Milvus, Kafka, Docker and Kubernetes

## 🚀 How to use the snapshots

- **Just want to look?** Click any lab below. It opens the code as it is at the end of that lab.
- **Want to start a lab from the previous one?** Clone the repository and jump to that lab's snapshot (the tags run from `lab-01` to `lab-100`). For example, to start Lab 13 from the end of Lab 12:

```bash
git clone https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs.git
cd mcp-enterprise-servers-labs
git checkout lab-12
```

## 📄 Cheat sheets, one per module

One picture you can walk around in 3D, with every command, the key words, common errors and interview questions. Open the interactive page, or print the PDF and pin it above your desk. 📌

| Module | Interactive page | PDF |
|---|---|---|
| Module 1: Foundations & Local Sovereign Setup | [Open](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-01.html) | [PDF](cheatsheets/Module%201%20Cheat%20Sheet.pdf) |
| Module 2: Advanced Server Logic & Schema Design | [Open](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-02.html) | [PDF](cheatsheets/Module%202%20Cheat%20Sheet.pdf) |
| Module 3: Transport & Authentication | [Open](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-03.html) | [PDF](cheatsheets/Module%203%20Cheat%20Sheet.pdf) |
| Module 4: Enterprise Data Integration | [Open](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-04.html) | [PDF](cheatsheets/Module%204%20Cheat%20Sheet.pdf) |
| Module 5: Authorization & Compliance | [Open](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-05.html) | [PDF](cheatsheets/Module%205%20Cheat%20Sheet.pdf) |
| Module 6: Cloud-Native Infrastructure & Deployment | [Open](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-06.html) | [PDF](cheatsheets/Module%206%20Cheat%20Sheet.pdf) |
| Module 7: Advanced Orchestration & Multi-Agent Patterns | [Open](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-07.html) | [PDF](cheatsheets/Module%207%20Cheat%20Sheet.pdf) |
| Module 8: Hardware-Rooted Security & Performance | [Open](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-08.html) | [PDF](cheatsheets/Module%208%20Cheat%20Sheet.pdf) |
| Module 9: Specialized Industry Implementations | [Open](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-09.html) | [PDF](cheatsheets/Module%209%20Cheat%20Sheet.pdf) |
| Module 10: Sovereign Deployment & The Capstone | [Open](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-10.html) | [PDF](cheatsheets/Module%2010%20Cheat%20Sheet.pdf) |

## Module 1: Foundations & Local Sovereign Setup

- [Lab 1: The MCP Architecture Paradigm: Unboxing the Enterprise Standard](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-01)
- [Lab 2: Environment Bootstrapping — The Dependency Matrix & Toolchains](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-02)
- [Lab 3: Designing the Zero-Trust Developer Workspace](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-03)
- [Lab 4: Bootstrapping a Local LLM for Air-Gapped Testing](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-04)
- [Lab 5: Instantiating the First MCP Server: "Hello Context"](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-05)
- [Lab 6: Client-Server Handshake: Validating the Connection Protocol](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-06)
- [Lab 7: Resource Exposure: Mapping Local Files to the Context Window](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-07)
- [Lab 8: Implementing Basic Tools: Read, Write, Execute](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-08)
- [Lab 9: The First Autonomous Loop: Prompting the MCP Client](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-09)
- [Lab 10: Foundational Milestone: End-to-End Local Discovery & Execution](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-10)

## Module 2: Advanced Server Logic & Schema Design

- [Lab 11: Structuring Enterprise Prompts as MCP Primitives](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-11)
- [Lab 12: Dynamic Resource Templates: URI Routing for AI](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-12)
- [Lab 13: Pydantic-Driven Data Validation: The Zero-Trust Schema Guard](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-13)
- [Lab 14: Handling Asynchronous Tool Execution States](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-14)
- [Lab 15: Event Emission: Server-to-Client State Updates](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-15)
- [Lab 16: Pagination Strategies for Large Context Retrieval](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-16)
- [Lab 17: Graceful Degradation: Handling Malformed Client Requests](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-17)
- [Lab 18: Versioning MCP Endpoints for Backwards Compatibility](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-18)
- [Lab 19: Middleware Injection for Request Logging](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-19)
- [Lab 20: Unit Testing the MCP Server Logic](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-20)

## Module 3: Security Layer 1 - Transport & Authentication

- [Lab 21: The Shift to Production: Replacing StdIO with Streamable HTTP](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-21)
- [Lab 22: Implementing Mutual TLS (mTLS) for MCP Endpoints](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-22)
- [Lab 23: Generating and Managing Internal CA Certificates](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-23)
- [Lab 24: JWT-Based Authentication for Client Handshakes](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-24)
- [Lab 25: The Valet Key: Implementing OAuth2 Flows for Third-Party Tool Access](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-25)
- [Lab 26: Rate Limiting and Token Bucket Architectures](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-26)
- [Lab 27: The Fortress Gate – Defending Against Prompt-Injection Tool Hijacking](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-27)
- [Lab 28: The Cryptographic Fortress: Implementing Dual-Layer Encryption](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-28)
- [Lab 29: Establishing a WAF (Web Application Firewall) for AI Traffic](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-29)
- [Lab 30: Pen-Testing the Transport Layer: An Automated Red Team Lab](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-30)

## Module 4: Enterprise Data Integration

- [Lab 31: The SQL MCP Server: Bridging Relational Data](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-31)
- [Lab 32: The Cryptographic Handshake: Secure Credential Injection](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-32)
- [Lab 33: Implementing Row-Level Security in Tool Execution](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-33)
- [Lab 34: The Vector Database MCP — Pinecone & Milvus Integration](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-34)
- [Lab 35: Connecting S3 Buckets: Handling Unstructured Blob Data](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-35)
- [Lab 36: Graph Database Integration: Neo4j and Knowledge Graphs](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-36)
- [Lab 37: Real-Time Data Streaming: Kafka to MCP WebSockets](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-37)
- [Lab 38: GraphQL as an MCP Resource Aggregator](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-38)
- [Lab 39: Caching Strategies: Redis for High-Frequency Context](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-39)
- [Lab 40: Milestone: The Multi-Modal Enterprise Data Lake Server](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-40)

## Module 5: Security Layer 2 - Authorization & Compliance

- [Lab 41: Zero Trust AI: Verifying the Caller Context](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-41)
- [Lab 42: Role-Based Access Control (RBAC) in MCP](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-42)
- [Lab 43: Attribute-Based Access Control (ABAC) for Granular Policy](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-43)
- [Lab 44: Integrating Open Policy Agent (OPA) with MCP](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-44)
- [Lab 45: Audit Logging for DORA Compliance](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-45)
- [Lab 46: Data Redaction and PII Masking in Transit](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-46)
- [Lab 47: The EU AI Act Governance Dashboard](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-47)
- [Lab 48: Implementing GDPR "Right to be Forgotten" via Resource Revocation](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-48)
- [Lab 49: Sovereign Boundaries: Geo-Fencing AI Server Access](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-49)
- [Lab 50: The Compliance Engine — Automated Reporting for Global Sovereignty](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-50)

## Module 6: Cloud-Native Infrastructure & Deployment

- [Lab 51: Containerizing the MCP Server: Docker Best Practices](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-51)
- [Lab 52: Sovereign Shielding: Distroless Architectures](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-52)
- [Lab 53: Terraform State Setup for AI Infrastructure](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-53)
- [Lab 54: Orchestrating the AI Brain: Deploying MCP Servers to Kubernetes](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-54)
- [Lab 55: Configuring Istio Service Mesh for MCP Routing](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-55)
- [Lab 56: Horizontal Pod Autoscaling based on Context Throughput](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-56)
- [Lab 57: Secrets Management — HashiCorp Vault Integration](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-57)
- [Lab 58: CI/CD Pipelines: GitHub Actions for AI Servers](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-58)
- [Lab 59: The Great Switch: Orchestrating Blue/Green Deployments](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-59)
- [Lab 60: Observability — Prometheus and Grafana for MCP Metrics](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-60)

## Module 7: Advanced Orchestration & Multi-Agent Patterns

- [Lab 61: The Multi-Server Client—Aggregating Disparate Contexts](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-61)
- [Lab 62: Tool Chaining — Orchestrating Multi-Server Handshakes](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-62)
- [Lab 63: Semantic Routing: Directing Prompts to Specialized Servers](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-63)
- [Lab 64: Agentic Memory: Persistent State Management via MCP](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-64)
- [Lab 65: Conflict Resolution in Overlapping Tool Namespaces](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-65)
- [Lab 66: The Gatekeeper’s Protocol: Implementing Human-in-the-Loop](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-66)
- [Lab 67: Sub-Agent Delegation: Hierarchical MCP Topologies](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-67)
- [Lab 68: The Architect’s Blueprint – Implementing the "Plan-and-Solve" Paradigm](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-68)
- [Lab 69: The Asynchronous Anchor: Implementing Webhooks for Long-Running Tasks](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-69)
- [Lab 70: Milestone: Building a Fully Autonomous Supply Chain Analyst](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-70)

## Module 8: Hardware-Rooted Security & Performance

- [Lab 71: The Silicon Fortress: Introduction to NVIDIA Confidential Computing](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-71)
- [Lab 72: Securing AI Workloads with Trusted Execution Environments (TEEs)](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-72)
- [Lab 73: Shielding the Nerve Center: Deploying MCP within an Enclave](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-73)
- [Lab 74: GPU Direct Storage (GDS) for Massive Context Retrieval](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-74)
- [Lab 75: Optimizing Context Serialization: MessagePack vs. JSON](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-75)
- [Lab 76: Connection Pooling for High-Throughput AI Clients](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-76)
- [Lab 77: Hardware Load Balancing for SSE Connections](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-77)
- [Lab 78: Memory Profiling the Server Binaries – Eliminating Leaks in the Core](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-78)
- [Lab 79: Latency Benchmarking: Minimizing Time-to-First-Token (TTFT) Overheads](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-79)
- [Lab 80: The Stress Test Crucible: Orchestrating 10k Concurrent Agents](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-80)

## Module 9: Specialized Industry Implementations

- [Lab 81: The Quantitative Gateway — Secure Financial Terminal Integration](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-81)
- [Lab 82: Healthcare: FHIR/HL7 Standard Integration via MCP](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-82)
- [Lab 83: Legal: Secure Document Parsing and Discovery](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-83)
- [Lab 84: Cyber: Integrating SIEM Logs for Autonomous SOC Analysts](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-84)
- [Lab 85: Retail: Real-Time Inventory and Supply Chain Tooling](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-85)
- [Lab 86: Manufacturing: IIoT/SCADA Telemetry via Modbus-to-MCP](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-86)
- [Lab 87: Telecom: 5G Edge Deployment of MCP Servers](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-87)
- [Lab 88: The Fortress Protocol: Engineering Air-Gapped MCP Clusters](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-88)
- [Lab 89: Research: Bridging Scientific Journals and Proprietary Lab Data](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-89)
- [Lab 90: Custom Resource Templates for Industry-Specific URIs](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-90)

## Module 10: Sovereign Deployment & The Capstone

- [Lab 91: Designing the Multi-Region Sovereign Architecture](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-91)
- [Lab 92: Cross-Region Context Replication and Fallback](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-92)
- [Lab 93: Disaster Recovery: RTO/RPO Metrics for AI Servers](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-93)
- [Lab 94: Final Security Audit: The Automated Red Team Exercise](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-94)
- [Lab 95: Capstone Prep: Environment Sanitization and Baseline](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-95)
- [Lab 96: Capstone Phase 1: The Secure Data Plane](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-96)
- [Lab 97: Capstone Phase 2: The Orchestration Plane](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-97)
- [Lab 98: Capstone Phase 3: The Governance and Compliance Plane](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-98)
- [Lab 99: The Stress Test Crucible – Performance and Load Validation at Scale](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-99)
- [Lab 100: Decentralized Sovereign AI Simulation](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-100)

## 🎓 The full course

The videos and the full step-by-step guide for every lab are in the Udemy course [MCP Mastery: 100 Labs for Secure Enterprise AI Servers](https://www.udemy.com/course/mcp-mastery/) by Bayt Al Hikmah.

---

Stuck on a lab? Ask in the course Q&A, we read every question. 💬 Enjoy the build! 🎉

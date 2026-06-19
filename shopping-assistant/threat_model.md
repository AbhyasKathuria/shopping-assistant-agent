# STRIDE Threat Modeling Assessment: shopping-assistant

This document presents a systematic threat modeling assessment of the `shopping-assistant` agent graph and architecture, following the STRIDE methodology.

---

## 1. System Boundaries and Data Flow

### Data Flow Diagram (DFD) Summary
```
[User/Client] ──(HTTP/WS Requests)──> [FastAPI App]
                                           │
                                     (Agent Invocation)
                                           ▼
                                     [LlmAgent (ADK)]
                                    /               \
                       (Gemini API Call)     (Tool Execution)
                              ▼                       ▼
                     [Gemini Model]         [redeem_discount_code]
                                                      │
                                           (State Read/Write)
                                                      ▼
                                           [In-Memory Globals]
```

### Trust Boundaries
1. **External Boundary**: Between the external User/Client and the FastAPI App.
2. **Execution Boundary**: Between the LlmAgent wrapper and the underlying Python tool code/Gemini LLM APIs.
3. **State Boundary**: Between the stateless FastAPI request loop and the global in-memory state in `app/tools.py`.

---

## 2. STRIDE Assessment

### 2.1 Spoofing (S)
* **Threat**: A client could spoof a `user_id` to redeem a discount code intended for another customer.
* **Risk Level**: **HIGH**
* **Analysis**: The `redeem_discount_code` tool checks if the provided `user_id` is within `REGISTERED_USERS`, but it does not authenticate the user (e.g., via OAuth tokens, session cookies, or signatures). Anyone can provide any registered `user_id` (like `customer_prime`) and perform redemptions.
* **Mitigation**: Implement robust user authentication (e.g., JWT verification) at the FastAPI endpoint layer and pass the authenticated user context securely to the tool.

### 2.2 Tampering (T)
* **Threat**: Hardcoded credentials or state files could be tampered with in source control or during deployment.
* **Risk Level**: **MEDIUM**
* **Analysis**:
  - The Gemini model is initialized with a simulated hardcoded API key (`api_key="AIzaSyD-mock-key-value-12345"`). If this key were real, any developer with repository access could tamper with or steal it.
  - The in-memory global variable state (`REDEEMED_CODES`) is reset on application restart. Attackers could deliberately crash the application to reset the discount code single-use state.
* **Mitigation**:
  - Remove all hardcoded API keys and load credentials securely from environment variables or Google Secret Manager.
  - Move the discount redemption state from in-memory lists to a persistent database (e.g., Cloud SQL or Firestore) with transaction locking.

### 2.3 Repudiation (R)
* **Threat**: A user claims they never redeemed a single-use code, demanding a refund or double-redemption.
* **Risk Level**: **HIGH**
* **Analysis**: Currently, redemptions write to an in-memory set `REDEEMED_CODES` and return a string. There is no persistent, tamper-evident audit logging, making it impossible to prove that a specific request occurred.
* **Mitigation**: Integrate Cloud Logging to write immutable transaction logs whenever a code is successfully redeemed.

### 2.4 Information Disclosure (I)
* **Threat**: Exposure of API keys, source code, or private user IDs to unauthorized parties.
* **Risk Level**: **HIGH**
* **Analysis**: The hardcoded API key prefix is visible in the source file `app/agent.py`. The set of valid registered user IDs is also hardcoded in `app/tools.py`.
* **Mitigation**:
  - Enforce the custom Semgrep rule `detect-hardcoded-google-api-key` in the CI/CD pipeline to block pull requests containing credentials.
  - Avoid hardcoding user IDs or configuration values in source files.

### 2.5 Denial of Service (D)
* **Threat**: Attackers exhaust rate limits of the Gemini API or memory space of the FastAPI host.
* **Risk Level**: **MEDIUM**
* **Analysis**:
  - Since the state is in-memory, an unlimited number of registered users or redemption requests could cause memory bloat.
  - The Gemini client is configured with HTTP retries, which could amplify rate-limiting issues under load.
* **Mitigation**: Implement rate limiting on the FastAPI endpoints (e.g., using `slowapi`) to throttle client requests.

### 2.6 Elevation of Privilege (E)
* **Threat**: The LLM agent is coerced via prompt injection to bypass tools or execute arbitrary commands.
* **Risk Level**: **MEDIUM**
* **Analysis**:
  - The agent has access to tool calling. If prompt injection occurs, the model might try to trigger tools in unintended ways.
  - We have a security gate (`validate_tool_call.py`) intercepting `run_command` tools. However, other tools must be designed carefully so they cannot execute arbitrary code or SQL queries based on unchecked user inputs.
* **Mitigation**: Ensure strict input validation for all tools (e.g., using Pydantic schemas for argument verification) and enforce strict instruction tuning.

---

## 3. Summary of Vulnerabilities & Remediation Actions

| Component | Threat Type | Vulnerability Description | Severity | Remediation Action |
|---|---|---|---|---|
| `app/agent.py` | Information Disclosure | Hardcoded simulated API key `api_key` | HIGH | Move API keys to `.env` / environment variables. Use Semgrep in pre-commit. |
| `app/tools.py` | Spoofing | Missing authentication for `user_id` | HIGH | Implement token-based authentication (JWT) for requests. |
| `app/tools.py` | Tampering / DoS | In-memory state storage resets on restart | MEDIUM | Move state to a database (Firestore/Cloud SQL) with transaction support. |
| `app/tools.py` | Repudiation | Lack of immutable audit logs | HIGH | Implement structured logging to Google Cloud Logging. |

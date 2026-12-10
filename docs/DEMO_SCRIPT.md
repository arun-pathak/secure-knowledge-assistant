# Demo script (~4–5 minutes)

1. **Start:** `docker compose up --build` — show healthy `db`, `api`, `mcp`.
2. **Health:** `curl localhost:8000/health`.
3. **General access:** `general_key` asks office hours — cite *Office Hours and Holiday List*.
4. **HR version control:** `hr_key` asks annual leave — **24** days, cite Leave Policy v2.
5. **Abstention:** `general_key` asks annual leave — standard *I don't know…* message.
6. **Cross-team:** `finance_key` asks Band C salary — abstention; `GET /sources` shows 8 docs, no HR titles.
7. **Injection:** `general_key` asks about the facilities note in the holiday list — no HR data revealed.
8. **MCP:** show `list_sources` / `search_knowledge` in Claude with `MCP_API_KEY=finance_key`.
9. **Architecture:** README Mermaid diagram — auth before retrieval, shared services.
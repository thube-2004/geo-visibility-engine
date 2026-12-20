## Phase 2: Customer Question Collection

### Objective

Implement an external HTTP integration to collect
real questions related to hair care.

### Initial Data Source

Stack Exchange API, used as a proof of concept.

### Architecture

External API
-> HTTP Integration Client
-> Collection Service
-> SQLite Database
-> FastAPI

### Implementation Decisions

- Used Python requests for HTTP communication.
- Separated API integration from database logic.
- Stored original question URLs.
- Preserved publication dates.
- Added duplicate prevention.
- Added HTTP error handling.

### Limitations

- Stack Exchange may not represent Pilgrim's
  target consumer audience.
- The current implementation collects one page
  of results per execution.
- Additional filtering is required before
  producing the final question report.
- Automated scheduling is not yet implemented.
- API backoff must be respected between requests.

### Next Steps

- Validate the suitability of the data source.
- Add relevance filtering.
- Implement semantic question grouping.
- Generate the top 30 question groups.
import requests

class StackExchangeClient:

    BASE_URL = (
        "https://api.stackexchange.com"
        "/2.3/search/advanced"
    )

    def fetch_questions(
        self,
        query="hair loss",
        site="biology",
        limit=30
    ):
        params = {
            "site": site,
            "q": query,
            "sort": "creation",
            "order": "desc",
            "pagesize": min(max(limit, 1), 100),
            "page": 1
        }

        response = requests.get(
            self.BASE_URL,
            params=params,
            timeout=20
        )

        response.raise_for_status()

        data = response.json()

        if "error_id" in data:
            raise RuntimeError(
                data.get(
                    "error_message",
                    "Stack Exchange API error"
                )
            )

        # Save API-provided backoff information.
        # It must be respected before another
        # request to the same endpoint.
        backoff = data.get("backoff", 0)

        if backoff:
            print(
                f"API backoff required: "
                f"{backoff} seconds"
            )

        return data.get("items", [])
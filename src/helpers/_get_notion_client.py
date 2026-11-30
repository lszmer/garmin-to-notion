import os
from dataclasses import dataclass

import time

from notion_client import Client
from notion_client.errors import APIResponseError, APIErrorCode


class RetryingClient(Client):
    """Notion client that retries rate-limited (429) and transient 5xx requests with backoff."""

    MAX_RETRIES = 8

    def request(self, *args, **kwargs):
        delay = 1.0
        for attempt in range(self.MAX_RETRIES + 1):
            try:
                return super().request(*args, **kwargs)
            except APIResponseError as e:
                retryable = e.code in (APIErrorCode.RateLimited, APIErrorCode.InternalServerError,
                                       APIErrorCode.ServiceUnavailable)
                if not retryable or attempt == self.MAX_RETRIES:
                    raise
                retry_after = None
                try:
                    retry_after = float(e.headers.get("retry-after"))
                except (TypeError, ValueError, AttributeError):
                    pass
                wait = retry_after if retry_after is not None else delay
                print(f"Notion {e.code}, retrying in {wait:.1f}s (attempt {attempt + 1}/{self.MAX_RETRIES})")
                time.sleep(wait)
                delay = min(delay * 2, 30)

@dataclass(frozen=True)
class NotionDatabases:
    activities: str
    personal_records: str
    sleep: str
    daily_steps: str


def get_notion_client() -> tuple[Client, NotionDatabases]:
    print("Initializing Notion client...")

    notion_databases = NotionDatabases(
        activities=os.getenv("NOTION_DB_ID"),
        personal_records=os.getenv("NOTION_PR_DB_ID"),
        sleep=os.getenv("NOTION_SLEEP_DB_ID"),
        daily_steps=os.getenv("NOTION_STEPS_DB_ID"),
    )

    notion_token = os.getenv("NOTION_TOKEN")
    notion_client = RetryingClient(auth=notion_token)

    print("Notion client initialized.")

    return notion_client, notion_databases
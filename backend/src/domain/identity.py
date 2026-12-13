import os
import uuid
from typing import Final

DEFAULT_HOUSEHOLD_ID: Final[uuid.UUID] = uuid.UUID(
    os.getenv("DEFAULT_HOUSEHOLD_ID", "00000000-0000-0000-0000-000000000001")
)


class DefaultHouseholdProvider:
    """Provides the default household UUID for Phase 1.

    Decoupled from future JWT/session adapters. Always returns the same
    constant UUID until real multi-tenancy is introduced.
    """

    def get_household_id(self) -> uuid.UUID:
        return DEFAULT_HOUSEHOLD_ID

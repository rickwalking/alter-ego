"""The changed members of one studio, as rows.

The ORM is imported lazily: the facade loads while the ORM registry is initialising.
"""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.ext.asyncio import AsyncSession

from rag_backend.domain.models.team_notes import StudioRole
from rag_backend.modules.studio_team.domain.models import StudioAgent

_POSTGRESQL = "postgresql"


@dataclass(frozen=True)
class SqlChangedAgents:
    """Reads and writes the rows of ``company_key`` only."""

    session: AsyncSession
    company_key: str

    async def all(self) -> list[StudioAgent]:
        """Every changed member of this studio."""
        from rag_backend.infrastructure.database.models import StudioAgentModel

        rows = await self.session.scalars(
            select(StudioAgentModel).where(
                StudioAgentModel.company_key == self.company_key
            )
        )
        return [
            StudioAgent(
                role=StudioRole(row.role),
                name=row.name,
                way_of_working=row.way_of_working,
            )
            for row in rows
        ]

    async def put(self, agent: StudioAgent) -> None:
        """Store the member; the last save wins when two arrive together."""
        from rag_backend.infrastructure.database.models import StudioAgentModel

        postgres = self.session.get_bind().dialect.name == _POSTGRESQL
        insert = pg_insert if postgres else sqlite_insert
        values = {"name": agent.name, "way_of_working": agent.way_of_working}
        await self.session.execute(
            insert(StudioAgentModel)
            .values(company_key=self.company_key, role=agent.role.value, **values)
            .on_conflict_do_update(
                index_elements=[StudioAgentModel.company_key, StudioAgentModel.role],
                set_={**values, "updated_at": func.now()},
            )
        )

    async def remove(self, role: StudioRole) -> None:
        """Delete the row, if there is one."""
        from rag_backend.infrastructure.database.models import StudioAgentModel

        await self.session.execute(
            delete(StudioAgentModel).where(
                StudioAgentModel.company_key == self.company_key,
                StudioAgentModel.role == role.value,
            )
        )


__all__ = ["SqlChangedAgents"]

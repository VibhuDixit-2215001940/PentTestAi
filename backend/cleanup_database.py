"""Legacy Mongo consolidation script — no longer used after Postgres migration."""


async def cleanup():
    print("MongoDB cleanup is removed. PentestAI now uses Postgres/SQLAlchemy.")
    return


if __name__ == "__main__":
    import asyncio

    asyncio.run(cleanup())

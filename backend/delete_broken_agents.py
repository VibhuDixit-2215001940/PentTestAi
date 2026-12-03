"""Legacy Mongo cleanup script — disabled after Supabase migration."""

async def main():
    print("delete_broken_agents.py is disabled. MongoDB was replaced by Supabase Postgres.")


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())

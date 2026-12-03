"""Legacy Mongo audit script — disabled after Supabase migration."""

async def main():
    print("raw_agent_audit.py is disabled. MongoDB was replaced by Supabase Postgres.")


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())

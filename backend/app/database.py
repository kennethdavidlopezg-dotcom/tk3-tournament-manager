import os

import httpx
from dotenv import load_dotenv
from supabase import Client, ClientOptions, create_client

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    raise ValueError("SUPABASE_URL and SUPABASE_KEY must be set in environment variables")

# Shared HTTP/1.1 client: supabase-py defaults to one HTTP/2 connection, which breaks when
# FastAPI's worker threads use it at the same time (online players, polling)
supabase: Client = create_client(
    SUPABASE_URL, SUPABASE_KEY, options=ClientOptions(httpx_client=httpx.Client(timeout=30))
)

def get_supabase():
    """Dependency injection for Supabase client"""
    return supabase


def cliente_auth() -> Client:
    """Fresh client for sign-in calls, so the shared client never switches to a user session"""
    return create_client(
        SUPABASE_URL, SUPABASE_KEY, options=ClientOptions(persist_session=False, auto_refresh_token=False)
    )

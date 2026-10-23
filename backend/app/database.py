import os

from dotenv import load_dotenv
from supabase import Client, ClientOptions, create_client

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    raise ValueError("SUPABASE_URL and SUPABASE_KEY must be set in environment variables")

# Initialize Supabase client
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

def get_supabase():
    """Dependency injection for Supabase client"""
    return supabase


def cliente_auth() -> Client:
    """Fresh client for sign-in calls, so the shared client never switches to a user session"""
    return create_client(
        SUPABASE_URL, SUPABASE_KEY, options=ClientOptions(persist_session=False, auto_refresh_token=False)
    )

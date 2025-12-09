#!/usr/bin/env python3
"""Debug Matrix registration flow."""

import asyncio
import aiohttp
import ssl
import certifi
import json
import uuid


async def debug_registration():
    """Debug the Matrix registration flow."""

    homeserver = "https://matrix.themultiverse.school"
    token = "multiversemultiswarm"
    username = f"ba_agent_{uuid.uuid4().hex[:8]}"
    password = f"pass_{uuid.uuid4().hex[:16]}"

    print(f"Homeserver: {homeserver}")
    print(f"Username: {username}")
    print(f"Token: {token}")
    print()

    ssl_context = ssl.create_default_context(cafile=certifi.where())
    connector = aiohttp.TCPConnector(ssl=ssl_context)

    async with aiohttp.ClientSession(connector=connector) as session:
        # Step 1: Check server capabilities
        print("1. Checking server capabilities...")
        async with session.get(f"{homeserver}/_matrix/client/versions") as resp:
            print(f"   Status: {resp.status}")
            data = await resp.json()
            print(f"   Versions: {data.get('versions', [])[:3]}...")

        # Step 2: Get registration flows
        print("\n2. Getting registration flows...")
        async with session.post(
            f"{homeserver}/_matrix/client/v3/register",
            json={},
            headers={"Content-Type": "application/json"}
        ) as resp:
            print(f"   Status: {resp.status}")
            data = await resp.json()
            print(f"   Response: {json.dumps(data, indent=2)}")
            session_id = data.get("session")
            flows = data.get("flows", [])
            print(f"   Session: {session_id}")
            print(f"   Flows: {flows}")

        if not session_id:
            print("\n   ERROR: No session ID received")
            return

        # Step 3: Try registration with token
        print("\n3. Attempting registration with token...")
        reg_data = {
            "username": username,
            "password": password,
            "auth": {
                "type": "m.login.registration_token",
                "token": token,
                "session": session_id
            },
            "initial_device_display_name": "BA Agent Test"
        }
        print(f"   Request: {json.dumps(reg_data, indent=2)}")

        async with session.post(
            f"{homeserver}/_matrix/client/v3/register",
            json=reg_data,
            headers={"Content-Type": "application/json"}
        ) as resp:
            print(f"   Status: {resp.status}")
            data = await resp.json()
            print(f"   Response: {json.dumps(data, indent=2)}")

            if resp.status == 200:
                print("\n   SUCCESS! Registration complete.")
                print(f"   User ID: {data.get('user_id')}")
                print(f"   Access Token: {data.get('access_token', '')[:20]}...")
                return
            elif resp.status == 401:
                print("\n   Need more auth steps...")
                completed = data.get("completed", [])
                print(f"   Completed: {completed}")

        # Step 4: Complete with dummy auth
        print("\n4. Completing with dummy auth...")
        reg_data = {
            "username": username,
            "password": password,
            "auth": {
                "type": "m.login.dummy",
                "session": session_id
            },
            "initial_device_display_name": "BA Agent Test"
        }

        async with session.post(
            f"{homeserver}/_matrix/client/v3/register",
            json=reg_data,
            headers={"Content-Type": "application/json"}
        ) as resp:
            print(f"   Status: {resp.status}")
            data = await resp.json()
            print(f"   Response: {json.dumps(data, indent=2)}")

            if resp.status == 200:
                print("\n   SUCCESS! Registration complete.")
                print(f"   User ID: {data.get('user_id')}")
                access_token = data.get('access_token', '')
                print(f"   Access Token: {access_token[:30]}..." if access_token else "   No token")
            else:
                print(f"\n   FAILED: {data.get('error', 'Unknown error')}")


if __name__ == "__main__":
    asyncio.run(debug_registration())

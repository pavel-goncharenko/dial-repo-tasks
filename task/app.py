import asyncio
import aiohttp
import requests

from task.clients.client import DialClient
from task.clients.custom_client import CustomDialClient
from task.constants import DEFAULT_SYSTEM_PROMPT
from task.models.conversation import Conversation
from task.models.message import Message
from task.models.role import Role


async def start(stream: bool) -> None:
    # 1.1. Create DialClient and 1.2. Create CustomDialClient (using gpt-4o as deployment_name)
    print("Choose client type:")
    print("1. DialClient (using aidial-client library)")
    print("2. CustomDialClient (using custom HTTP requests)")
    client_choice = input("Enter choice (1 or 2): ").strip()
    
    if client_choice == "2":
        client = CustomDialClient("gpt-4o")
        print("Using CustomDialClient")
    else:
        client = DialClient("gpt-4o")
        print("Using DialClient")
    
    # 2. Create Conversation object
    conversation = Conversation()
    
    # 3. Get System prompt from console or use default
    print("\nProvide System prompt or press 'enter' to continue.")
    system_prompt = input("> ").strip()
    if not system_prompt:
        system_prompt = DEFAULT_SYSTEM_PROMPT
    
    # Add system message to conversation
    system_message = Message(role=Role.SYSTEM, content=system_prompt)
    conversation.add_message(system_message)
    
    print("\nType your question or 'exit' to quit.")
    
    # 4. Use infinite cycle
    while True:
        # Get user message from console
        user_input = input("> ").strip()
        
        # 5. If user message is 'exit' then stop the loop
        if user_input.lower() == 'exit':
            print("Exiting the chat. Goodbye!")
            break
        
        # 6. Add user message to conversation history
        user_message = Message(role=Role.USER, content=user_input)
        conversation.add_message(user_message)
        
        # 7. Call appropriate completion method based on stream parameter
        try:
            if stream:
                ai_message = await client.stream_completion(conversation.get_messages())
            else:
                ai_message = client.get_completion(conversation.get_messages())
            
            # 8. Add generated message to history
            conversation.add_message(ai_message)
            
        except (ValueError, requests.HTTPError, aiohttp.ClientResponseError, requests.RequestException) as e:
            print(f"Error: {e}")
            # Remove the user message if there was an error to keep conversation consistent
            conversation.messages.pop()
        except KeyboardInterrupt:
            print("\nExiting the chat. Goodbye!")
            break
        except Exception as e:
            print(f"Unexpected error: {e}")
            conversation.messages.pop()


if __name__ == "__main__":
    import sys
    
    # Check if user wants streaming mode
    stream_mode = True
    if len(sys.argv) > 1 and sys.argv[1] == "--no-stream":
        stream_mode = False
    
    print(f"Starting chat application in {'streaming' if stream_mode else 'regular'} mode...")
    print("Use --no-stream flag to disable streaming")
    
    asyncio.run(start(stream_mode))
